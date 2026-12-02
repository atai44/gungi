"""Playbook learning from games against fixed engines (arm 2, second design).

The first playbook experiment learned from self-play, where both sides share the same blind
spots. Here every generation plays the alpha-beta ladder, and the same games serve twice: they
rate the current playbook, and the model then studies them to write the next one. The ladder
punishes concrete mistakes (a hanging piece, an open line to the Marshal after the draft), so
the games carry the evidence the self-play games lacked.

    python -m gungi_lab.llm.ladderlearn --run runs/learn_opus_adv --player opus:medium \
        --reflect opus:high --rungs ab:2,ab:3,ab:4 --games-per-rung 4 --gens 4 \
        --seed-from runs/adv_ladder_opus_medium
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import re
import shutil
import threading
import time
from concurrent.futures import ThreadPoolExecutor

import gungi_engine as ge

from .. import arena, elo
from . import prompts
from .client import Ledger
from .selfplay import LLMPlayer, make_client, play_game

OPPONENT_NOTES = {
    "ab:1": "a computer that looks one move ahead (greedy)",
    "ab:2": "a computer that searches 2 moves ahead (its move and your reply)",
    "ab:3": "a computer that searches 3 moves ahead",
    "ab:4": "a computer that searches 4 moves ahead",
}

REFLECT_SYSTEM = """\
You are improving your own play at the board game Gungi (full rules, with the draft) by studying
games you just played against computer opponents. You keep a PLAYBOOK: notes that will be shown
to you, and nothing else from these games, before every future move, in games against the same
opponents. Write the playbook so that it changes your decisions at the board.

{rules}
This game's variant ({mode}): {mode_note}

About the opponents: they are alpha-beta searchers using a material evaluation. Within their
search depth they never miss a capture or a mate, and they punish any undefended piece or open
line to your Marshal at once. Beyond their depth they are blind. They draft by putting their
Marshal on the back rank and then placing pieces almost at random, and they stop placing at a
random point after about 15 pieces.

Guidelines for the playbook
- At most {max_words} words. Dense, concrete, actionable. Cover the draft (what a safe setup
  looks like, when to say done), how games were actually lost, how they were won, and a short
  checklist to run before every move.
- Prefer rules tied to what the position looks like over vague advice.
- Keep what proved useful in the previous playbook, fix what proved wrong, drop what did not
  matter. Your record against each opponent is given; use it to judge which advice worked.
- Coordinates are always from your own point of view: your pieces are UPPERCASE and move up the
  board towards rank 9, as in every position you are shown during play.
"""

REFLECT_USER = """\
CURRENT PLAYBOOK (generation {gen}):
{playbook}

RESULTS WITH THIS PLAYBOOK: {record}

THE GAMES (each shown from your side; you are UPPERCASE and move up)
{games}

First write a short analysis: what decided each lost game (and when it was decided), what won
the won games, which playbook advice helped or hurt. Then output the complete revised playbook
between the lines <playbook> and </playbook>.
"""


def pov_summary(rec: dict, me: str, snapshot_every: int = 20, tail: int = 12) -> str:
    """A game from `me`'s side: board rotated and moves translated when `me` is Black."""
    opp = rec["black"] if me == "white" else rec["white"]
    game = ge.Game(rec["mode"], rec["max_plies"])
    you_first = me == "white"
    lines = [f"Opponent: {opp} ({OPPONENT_NOTES.get(opp, opp)}). You moved {'first' if you_first else 'second'}."]
    moves = rec["moves"]
    n = len(moves)
    draft_done_logged = False
    draft_you: list[str] = []
    draft_them: list[str] = []
    play_index = 0
    for i, e in enumerate(moves):
        if game.phase == "play" and not draft_done_logged:
            lines.append("Your draft placements: " + (" ".join(draft_you) or "(none)"))
            lines.append("Opponent's draft placements: " + (" ".join(draft_them) or "(none)"))
            lines.append("Position when play began:")
            lines.append(prompts.render_board(prompts.view_towers(game, me)))
            lines.append(f"Your hand: {prompts.describe_hand(game.hand(me))} | "
                         f"Opponent's hand: {prompts.describe_hand(game.hand('black' if me == 'white' else 'white'))}")
            draft_done_logged = True
        mv = prompts.to_view(e["move"], me)
        who = "You" if e["color"] == me else "Opp"
        if game.phase == "draft":
            (draft_you if e["color"] == me else draft_them).append(mv)
        else:
            play_index += 1
            if play_index > 1 and play_index % snapshot_every == 1 and i < n - tail:
                lines.append(f"Position before play move {play_index}:")
                lines.append(prompts.render_board(prompts.view_towers(game, me)))
            if e["color"] == me or i >= n - tail:
                plan = f"  -- {e['plan']}" if e.get("plan") and e["color"] == me else ""
                lines.append(f"{play_index}. {who} {mv}{plan}")
            else:
                lines.append(f"{play_index}. {who} {mv}")
        game.play(e["move"])
    lines.append("Final position:")
    lines.append(prompts.render_board(prompts.view_towers(game, me)))
    if rec["winner"] is None:
        lines.append(f"RESULT: draw ({rec['reason']}) after {play_index} play moves.")
    else:
        won = rec["winner"] == me
        lines.append(f"RESULT: you {'WON' if won else 'LOST'} ({rec['reason']}) after {play_index} play moves.")
    return "\n".join(lines)


def gen_dir(run: str, gen: int) -> str:
    return os.path.join(run, "games", f"gen_{gen:03d}")


def load_gen_records(run: str, gen: int) -> list[dict]:
    out = []
    for p in sorted(glob.glob(os.path.join(gen_dir(run, gen), "*.json"))):
        if not p.endswith(".partial.json"):
            with open(p) as f:
                out.append(json.load(f))
    return out


def score_of(rec: dict, player: str) -> float:
    me = "white" if rec["white"] == player else "black"
    return 0.5 if rec["winner"] is None else float(rec["winner"] == me)


def record_text(records: list[dict], player: str) -> str:
    by: dict[str, list[float]] = {}
    for r in records:
        opp = r["black"] if r["white"] == player else r["white"]
        by.setdefault(opp, []).append(score_of(r, player))
    return "; ".join(f"vs {o}: {sum(v)}/{len(v)}" for o, v in sorted(by.items()))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    ap.add_argument("--player", default="opus:medium")
    ap.add_argument("--reflect", default="opus:high")
    ap.add_argument("--rungs", default="ab:2,ab:3,ab:4")
    ap.add_argument("--games-per-rung", type=int, default=4)
    ap.add_argument("--gens", type=int, default=4, help="generations to add in this invocation")
    ap.add_argument("--mode", default="advanced")
    ap.add_argument("--max-plies", type=int, default=200)
    ap.add_argument("--max-words", type=int, default=800)
    ap.add_argument("--concurrency", type=int, default=12)
    ap.add_argument("--seed-from", default="", help="a vsladder run whose games become generation 0")
    args = ap.parse_args()

    os.makedirs(os.path.join(args.run, "playbooks"), exist_ok=True)
    ledger = Ledger(os.path.join(args.run, "ledger.jsonl"))
    cfg_path = os.path.join(args.run, "config.json")
    if not os.path.exists(cfg_path):
        with open(cfg_path, "w") as f:
            json.dump(vars(args), f, indent=1)
    if not os.path.exists(os.path.join(args.run, "playbooks", "gen_000.md")):
        with open(os.path.join(args.run, "playbooks", "gen_000.md"), "w") as f:
            f.write("")
    rungs = args.rungs.split(",")
    if args.seed_from and not os.path.isdir(gen_dir(args.run, 0)):
        os.makedirs(gen_dir(args.run, 0))
        for opp in rungs:
            for p in sorted(glob.glob(os.path.join(args.seed_from, "games", f"{opp.replace(':', '_')}_*.json"))):
                if not p.endswith(".partial.json"):
                    shutil.copy(p, gen_dir(args.run, 0))
    ladder = arena.load_ladder(args.mode, args.max_plies)
    model, effort = args.player.split(":")
    rmodel, reffort = args.reflect.split(":")
    reflect_client = make_client(rmodel, reffort)

    def latest_playbook() -> int:
        files = sorted(glob.glob(os.path.join(args.run, "playbooks", "gen_[0-9][0-9][0-9].md")))
        return int(os.path.basename(files[-1])[4:7])

    start = latest_playbook()
    for gen in range(start, start + args.gens + 1):
        with open(os.path.join(args.run, "playbooks", f"gen_{gen:03d}.md")) as f:
            playbook = f.read()
        # 1. Play this generation's games (skipped if they exist, e.g. seeded generation 0).
        os.makedirs(gen_dir(args.run, gen), exist_ok=True)
        player = LLMPlayer(make_client(model, effort), ledger, args.mode, playbook)
        stop = threading.Event()
        jobs = []
        existing = load_gen_records(args.run, gen)
        if not existing or any(p.endswith(".partial.json") for p in os.listdir(gen_dir(args.run, gen))):
            for opp in rungs:
                for i in range(args.games_per_rung):
                    tag = f"{opp.replace(':', '_')}_{i:02d}"
                    if not os.path.exists(os.path.join(gen_dir(args.run, gen), tag + ".json")):
                        jobs.append((opp, i, tag))

        def one(job):
            opp, i, tag = job
            if stop.is_set():
                return
            llm_white = i % 2 == 0
            try:
                rec = play_game(player if llm_white else opp, opp if llm_white else player, args.mode,
                                args.max_plies, seed=50_000 + 1000 * gen + 101 * i + 7 * rungs.index(opp),
                                label=f"gen {gen} vs {opp} #{i}",
                                partial_path=os.path.join(gen_dir(args.run, gen), tag + ".partial.json"),
                                should_stop=stop.is_set)
            except Exception as exc:  # noqa: BLE001 - saved; resumes on rerun
                stop.set()
                print(f"gen {gen} {opp} #{i} interrupted: {type(exc).__name__}: {str(exc)[:300]}", flush=True)
                return
            rec["white"] = args.player if llm_white else opp
            rec["black"] = opp if llm_white else args.player
            with open(os.path.join(gen_dir(args.run, gen), tag + ".json"), "w") as f:
                json.dump(rec, f, indent=1)
            print(f"gen {gen} vs {opp} #{i}: {score_of(rec, args.player)} ({rec['reason']}, "
                  f"{rec['play_plies']} play moves, ${rec['cost']:.2f})", flush=True)

        if jobs:
            with ThreadPoolExecutor(max_workers=args.concurrency) as ex:
                list(ex.map(one, jobs))
        if stop.is_set():
            print("stopped: rerun the same command to resume", flush=True)
            return
        records = load_gen_records(args.run, gen)
        results = []
        for r in records:
            opp = r["black"] if r["white"] == args.player else r["white"]
            results.append((opp, score_of(r, args.player)))
        rating, se = elo.rate_one(results, ladder)
        row = {"gen": gen, "elo": rating, "se": se, "games": len(results), "record": record_text(records, args.player),
               "score": sum(s for _, s in results), "playbook_words": len(playbook.split()),
               "quick_losses": sum(1 for r in records if score_of(r, args.player) == 0 and r["play_plies"] <= 20),
               "total_cost": round(ledger.cost, 2), "t": round(time.time())}
        log_path = os.path.join(args.run, "learn_log.jsonl")
        prior = []
        if os.path.exists(log_path):
            with open(log_path) as f:
                prior = [json.loads(line)["gen"] for line in f if line.strip()]
        if gen not in prior:
            with open(log_path, "a") as f:
                f.write(json.dumps(row) + "\n")
        print(f"generation {gen}: Elo {rating:.0f} +- {se:.0f}  {row['record']}  quick losses {row['quick_losses']}  "
              f"total ${ledger.cost:.2f}", flush=True)
        if gen == start + args.gens:
            break
        # 2. Reflect: write the next playbook from this generation's games.
        nxt = os.path.join(args.run, "playbooks", f"gen_{gen + 1:03d}.md")
        if os.path.exists(nxt):
            continue
        summaries = []
        for r in records:
            me = "white" if r["white"] == args.player else "black"
            summaries.append(f"=== Game {len(summaries) + 1} ===\n" + pov_summary(r, me))
        system = REFLECT_SYSTEM.format(rules=prompts.RULES, mode=args.mode, mode_note=prompts.MODE_NOTES[args.mode],
                                       max_words=args.max_words)
        user = REFLECT_USER.format(gen=gen, playbook=playbook.strip() or "(empty - no notes yet)",
                                   record=record_text(records, args.player), games="\n\n".join(summaries))
        try:
            reply = reflect_client.ask(system, user)
        except Exception as exc:  # noqa: BLE001
            print(f"reflection failed: {exc}; rerun to resume", flush=True)
            return
        ledger.add("reflect", reply)
        m = re.search(r"<playbook>(.*?)</playbook>", reply.text, re.DOTALL)
        if not m:
            print("reflection returned no playbook; rerun to retry", flush=True)
            with open(os.path.join(args.run, "playbooks", f"gen_{gen + 1:03d}_failed.md"), "w") as f:
                f.write(reply.text)
            return
        new = m.group(1).strip()
        with open(nxt, "w") as f:
            f.write(new + "\n")
        with open(os.path.join(args.run, "playbooks", f"gen_{gen + 1:03d}_analysis.md"), "w") as f:
            f.write(reply.text + "\n")
        print(f"playbook generation {gen + 1}: {len(new.split())} words (reflection ${reply.cost_usd:.2f}, "
              f"{reply.input_tokens} tokens in)", flush=True)


if __name__ == "__main__":
    main()
