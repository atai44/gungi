"""LLM self-play with an evolving playbook (arm 2).

One "generation" = a batch of self-play games in which both sides are the same model reading the
same playbook, followed by a reflection call in which the model studies those games and rewrites
the playbook. Generation 0 is the empty playbook (first principles only).

    # self-play: grow the playbook
    python -m gungi_lab.llm.selfplay learn --run runs/llm_beginner --model sonnet --gens 5 --games-per-gen 4

    # rating: play a playbook generation against the reference ladder
    python -m gungi_lab.llm.selfplay rate --run runs/llm_beginner --gen 0 --games 4 --rungs ab:2:0.5,ab:2
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import random
import re
import time
from concurrent.futures import ThreadPoolExecutor

import gungi_engine as ge

from .. import arena, elo
from . import prompts
from .client import ClaudeCLI, Ledger, MockClient

PLAN_LINE = re.compile(r"PLAN:\s*(.+)", re.IGNORECASE)


class LLMPlayer:
    def __init__(self, client, ledger: Ledger, mode: str, playbook: str):
        self.client = client
        self.ledger = ledger
        self.system = prompts.system_prompt(mode, playbook)

    def choose(self, game, history: list[tuple[str, str]], rng: random.Random) -> dict:
        """Returns {"move": real move, "plan": str, "fault": bool, ...} for the side to move."""
        color = game.turn
        legal_real = game.legal_moves()
        legal_view = [prompts.to_view(m, color) for m in legal_real]
        hist_view = [("you" if c == color else "enemy", prompts.to_view(m, color)) for c, m in history]
        user = prompts.state_text(game, hist_view)
        cost = seconds = 0.0
        text = ""
        for attempt in range(2):
            ask = user if attempt == 0 else (
                user + "\n\nYour previous answer did not end with a legal move. "
                "Reply again and end with `MOVE: <move>` copied exactly from the legal move list."
            )
            reply = self.client.ask(self.system, ask)
            self.ledger.add("move", reply)
            cost += reply.cost_usd
            seconds += reply.seconds
            text = reply.text
            mv = prompts.parse_reply(text, legal_view)
            if mv is not None:
                plan = PLAN_LINE.findall(text)
                return {
                    "move": prompts.from_view(mv, color), "plan": (plan[-1].strip() if plan else "")[:240],
                    "fault": False, "cost": cost, "seconds": seconds, "retries": attempt, "served": reply.model,
                }
        # Two failures: fall back to a random legal move and record the fault.
        return {"move": rng.choice(legal_real), "plan": "(invalid answer; random move played)", "fault": True,
                "cost": cost, "seconds": seconds, "retries": 2, "raw": text[-300:]}


def play_game(white, black, mode: str, max_plies: int, seed: int, label: str = "", verbose: bool = False,
              partial_path: str | None = None, should_stop=None) -> dict:
    """Plays one game. Each side is an `LLMPlayer` or a built-in agent spec string.

    With `partial_path`, the move log is saved after every move and an interrupted game resumes
    from it (long games against slow models would otherwise be lost on a crash).
    """
    rng = random.Random(seed)
    game = ge.Game(mode, max_plies)
    history: list[tuple[str, str]] = []
    log = []
    if partial_path and os.path.exists(partial_path):
        with open(partial_path) as f:
            log = json.load(f)
        for e in log:
            game.play(e["move"])
            history.append((e["color"], e["move"]))
    t0 = time.time()
    while not game.is_over():
        if should_stop is not None and should_stop():
            raise RuntimeError("stopped: another game could not reach its model")
        color = game.turn
        side = white if color == "white" else black
        if isinstance(side, str):
            mv = game.agent_move(side, rng.getrandbits(48))
            entry = {"color": color, "move": mv}
        else:
            entry = {"color": color, **side.choose(game, history, rng)}
            mv = entry["move"]
        entry["phase"] = game.phase
        game.play(mv)
        history.append((color, mv))
        log.append(entry)
        if partial_path:
            with open(partial_path + ".tmp", "w") as f:
                json.dump(log, f)
            os.replace(partial_path + ".tmp", partial_path)
        if verbose:
            print(f"[{label}] {len(log):3d} {color[0]} {mv:8s} {entry.get('plan', '')[:90]}", flush=True)
    winner, reason = game.outcome()
    if partial_path and os.path.exists(partial_path):
        os.remove(partial_path)
    return {
        "label": label, "mode": mode, "max_plies": max_plies, "seed": seed,
        "white": white if isinstance(white, str) else "llm", "black": black if isinstance(black, str) else "llm",
        "winner": winner, "reason": reason, "plies": game.ply, "play_plies": game.play_ply,
        "final_fen": game.fen(), "moves": log,
        "seconds": round(time.time() - t0, 1),
        "faults": sum(1 for e in log if e.get("fault")),
        "cost": round(sum(e.get("cost", 0.0) for e in log), 4),
    }


def game_summary(rec: dict, snapshot_every: int = 16) -> str:
    """A compact, human-readable account of a game for the reflection prompt (White's view)."""
    game = ge.Game(rec["mode"], rec["max_plies"])
    lines = [
        f"Game {rec['label']}: White = {rec['white']}, Black = {rec['black']}. Shown from White's side: "
        "White is UPPERCASE and moves up; Black is lowercase and moves down (when you play Black you see "
        "the board rotated, so Black's plans below are written in Black's own rotated coordinates)."
    ]
    for i, e in enumerate(rec["moves"]):
        if i % snapshot_every == 0:
            lines.append(f"Position before move {i + 1}:")
            lines.append(prompts.render_board(prompts.view_towers(game, "white")))
            lines.append(f"White hand: {prompts.describe_hand(game.hand('white'))} | "
                         f"Black hand: {prompts.describe_hand(game.hand('black'))}")
        plan = f"  -- {e['plan']}" if e.get("plan") else ""
        lines.append(f"{i + 1}. {'White' if e['color'] == 'white' else 'Black'} {e['move']}{plan}")
        game.play(e["move"])
    lines.append("Final position:")
    lines.append(prompts.render_board(prompts.view_towers(game, "white")))
    if rec["winner"]:
        how = {"mate": "the loser had no move keeping the Marshal safe", "capture": "Marshal captured"}
        lines.append(f"RESULT: {rec['winner'].capitalize()} won ({how.get(rec['reason'], rec['reason'])}) "
                     f"after {rec['plies']} moves.")
    else:
        lines.append(f"RESULT: draw ({rec['reason']}) after {rec['plies']} moves.")
    return "\n".join(lines)


def reflect(client, ledger: Ledger, mode: str, gen: int, playbook: str, records: list[dict], max_words: int):
    system = prompts.REFLECT_SYSTEM.format(rules=prompts.RULES, mode=mode, mode_note=prompts.MODE_NOTES[mode],
                                           max_words=max_words)
    user = prompts.REFLECT_USER.format(
        gen=gen, playbook=playbook.strip() or "(empty - no notes yet)",
        games="\n\n".join(game_summary(r) for r in records),
    )
    reply = client.ask(system, user)
    ledger.add("reflect", reply)
    m = re.search(r"<playbook>(.*?)</playbook>", reply.text, re.DOTALL)
    if not m:
        return playbook, reply.text, False
    new = m.group(1).strip()
    words = new.split()
    if len(words) > int(max_words * 1.25):
        new = " ".join(words[: int(max_words * 1.25)])
    return new, reply.text, True


def playbook_path(run: str, gen: int) -> str:
    return os.path.join(run, "playbooks", f"gen_{gen:03d}.md")


def load_playbook(run: str, gen: int) -> str:
    with open(playbook_path(run, gen)) as f:
        return f.read()


def latest_gen(run: str) -> int:
    files = sorted(glob.glob(os.path.join(run, "playbooks", "gen_*.md")))
    return int(os.path.basename(files[-1])[4:7]) if files else -1


def make_client(model: str, effort: str | None):
    return MockClient() if model == "mock" else ClaudeCLI(model, effort)


def learn(args) -> None:
    os.makedirs(os.path.join(args.run, "playbooks"), exist_ok=True)
    os.makedirs(os.path.join(args.run, "games"), exist_ok=True)
    cfg_path = os.path.join(args.run, "config.json")
    if not os.path.exists(cfg_path):
        with open(cfg_path, "w") as f:
            json.dump(vars(args), f, indent=1)
    ledger = Ledger(os.path.join(args.run, "ledger.jsonl"))
    client = make_client(args.model, args.effort)
    reflect_client = make_client(args.reflect_model or args.model, args.reflect_effort or args.effort)
    gen = latest_gen(args.run)
    if gen < 0:
        with open(playbook_path(args.run, 0), "w") as f:
            f.write("")
        gen = 0
    target = gen + args.gens
    while gen < target:
        if args.max_cost and ledger.cost >= args.max_cost:
            print(f"stopping: cost ${ledger.cost:.2f} reached the limit ${args.max_cost:.2f}", flush=True)
            break
        playbook = load_playbook(args.run, gen)
        player = LLMPlayer(client, ledger, args.mode, playbook)
        t = time.time()

        def one(i: int, gen=gen, player=player) -> dict:
            rec = play_game(player, player, args.mode, args.max_plies, seed=gen * 1000 + i,
                            label=f"g{gen}.{i}", verbose=args.verbose)
            with open(os.path.join(args.run, "games", f"gen_{gen:03d}_selfplay_{i}.json"), "w") as f:
                json.dump(rec, f, indent=1)
            return rec

        with ThreadPoolExecutor(max_workers=args.concurrency) as ex:
            records = list(ex.map(one, range(args.games_per_gen)))
        new, analysis, ok = reflect(reflect_client, ledger, args.mode, gen, playbook, records, args.max_words)
        gen += 1
        with open(playbook_path(args.run, gen), "w") as f:
            f.write(new + "\n")
        with open(os.path.join(args.run, "playbooks", f"gen_{gen:03d}_analysis.md"), "w") as f:
            f.write(analysis + "\n")
        row = {
            "gen": gen, "selfplay_games": gen * args.games_per_gen,
            "results": [(r["winner"], r["reason"], r["plies"]) for r in records],
            "faults": sum(r["faults"] for r in records), "playbook_words": len(new.split()),
            "playbook_updated": ok, "seconds": round(time.time() - t, 1), "total_cost": round(ledger.cost, 3),
            "total_calls": ledger.calls,
        }
        with open(os.path.join(args.run, "learn_log.jsonl"), "a") as f:
            f.write(json.dumps(row) + "\n")
        print(json.dumps(row), flush=True)


def rate(args) -> None:
    with open(os.path.join(args.run, "config.json")) as f:
        cfg = json.load(f)
    mode, max_plies = cfg["mode"], cfg["max_plies"]
    os.makedirs(os.path.join(args.run, "games"), exist_ok=True)
    ledger = Ledger(os.path.join(args.run, "ledger.jsonl"))
    client = make_client(args.model or cfg["model"], args.effort or cfg.get("effort"))
    playbook = load_playbook(args.run, args.gen)
    player = LLMPlayer(client, ledger, mode, playbook)
    ladder = arena.load_ladder(mode, max_plies)
    rungs = args.rungs.split(",")
    jobs = [(opp, i) for opp in rungs for i in range(args.games)]

    def one(job) -> tuple[str, float, dict]:
        opp, i = job
        llm_white = i % 2 == 0
        tag = opp.replace(":", "_")
        rec = play_game(player if llm_white else opp, opp if llm_white else player, mode, max_plies,
                        seed=(args.gen * 1_000_003 + rungs.index(opp) * 10_007 + i * 101 + args.seed) & 0xFFFFFFFF, label=f"gen{args.gen} vs {opp} #{i}",
                        verbose=args.verbose)
        score = 0.5 if rec["winner"] is None else float((rec["winner"] == "white") == llm_white)
        rec["llm_score"] = score
        with open(os.path.join(args.run, "games", f"gen_{args.gen:03d}_vs_{tag}_{args.seed}_{i}.json"), "w") as f:
            json.dump(rec, f, indent=1)
        print(f"gen {args.gen} vs {opp} #{i} ({'W' if llm_white else 'B'}): {score} "
              f"({rec['reason']}, {rec['plies']} plies, {rec['faults']} faults, ${rec['cost']:.2f})", flush=True)
        return opp, score, rec

    with ThreadPoolExecutor(max_workers=args.concurrency) as ex:
        out = list(ex.map(one, jobs))
    results = [(opp, s) for opp, s, _ in out]
    # Combine with earlier rating games of this generation.
    eval_path = os.path.join(args.run, "eval_log.jsonl")
    previous: list[tuple[str, float]] = []
    if os.path.exists(eval_path):
        with open(eval_path) as f:
            for line in f:
                row = json.loads(line)
                if row["gen"] == args.gen:
                    previous = [tuple(x) for x in row["results"]]
    allr = previous + results
    rating, se = elo.rate_one(allr, ladder)
    detail = {}
    for opp, s in allr:
        d = detail.setdefault(opp, {"score": 0.0, "games": 0})
        d["score"] += s
        d["games"] += 1
    row = {"gen": args.gen, "elo": rating, "se": se, "detail": detail, "results": allr,
           "model": client.model, "total_cost": round(ledger.cost, 3),
           "faults": sum(r["faults"] for _, _, r in out)}
    with open(eval_path, "a") as f:
        f.write(json.dumps(row) + "\n")
    print(f"generation {args.gen}: Elo {rating:.0f} +- {se:.0f}   {detail}", flush=True)


def vs_ladder(args) -> None:
    """Full games between one model setting ("model:effort", empty playbook) and built-in agents.

    Resumable: finished games are kept in <run>/games.jsonl and unfinished ones resume from their
    last saved move. The rating is fitted against the calibrated ladder of the mode.
    """
    import threading

    os.makedirs(os.path.join(args.run, "games"), exist_ok=True)
    ledger = Ledger(os.path.join(args.run, "ledger.jsonl"))
    model, effort = args.player.split(":")
    playbook = ""
    if args.playbook:
        with open(args.playbook) as f:
            playbook = f.read()
    player = LLMPlayer(make_client(model, None if effort == "default" else effort), ledger, args.mode, playbook)
    res_path = os.path.join(args.run, "games.jsonl")
    done = set()
    if os.path.exists(res_path):
        with open(res_path) as f:
            done = {(r["opponent"], r["index"]) for r in map(json.loads, f)}
    rungs = args.rungs.split(",")
    jobs = [(opp, i) for i in range(args.games) for opp in rungs if (opp, i) not in done]
    stop = threading.Event()
    lock = threading.Lock()

    def one(job):
        opp, i = job
        if stop.is_set():
            return
        llm_white = i % 2 == 0
        tag = f"{opp.replace(':', '_')}_{i:02d}"
        try:
            rec = play_game(player if llm_white else opp, opp if llm_white else player, args.mode, args.max_plies,
                            seed=9000 + 101 * i + 7 * rungs.index(opp), label=f"{args.player} vs {opp} #{i}",
                            verbose=args.verbose, partial_path=os.path.join(args.run, "games", tag + ".partial.json"),
                            should_stop=stop.is_set)
        except Exception as exc:  # noqa: BLE001 - saved; resumes on rerun
            stop.set()
            print(f"{opp} #{i} interrupted: {type(exc).__name__}: {str(exc)[:300]}", flush=True)
            return
        rec["white"] = args.player if llm_white else opp
        rec["black"] = opp if llm_white else args.player
        score = 0.5 if rec["winner"] is None else float((rec["winner"] == "white") == llm_white)
        with open(os.path.join(args.run, "games", tag + ".json"), "w") as f:
            json.dump(rec, f, indent=1)
        row = {"player": args.player, "opponent": opp, "index": i, "llm_white": llm_white, "score": score,
               "reason": rec["reason"], "plies": rec["plies"], "play_plies": rec["play_plies"],
               "cost": rec["cost"], "faults": rec["faults"]}
        with lock:
            with open(res_path, "a") as f:
                f.write(json.dumps(row) + "\n")
        print(json.dumps(row), flush=True)

    with ThreadPoolExecutor(max_workers=args.concurrency) as ex:
        list(ex.map(one, jobs))
    with open(res_path) as f:
        rows = [json.loads(line) for line in f if line.strip()]
    if not rows:
        return
    if not os.path.exists(arena.ladder_path(args.mode, args.max_plies)):
        print(f"{len(rows)} games recorded; no calibrated ladder for {args.mode}/{args.max_plies} yet, so no rating")
        return
    ladder = arena.load_ladder(args.mode, args.max_plies)
    results = [(r["opponent"], r["score"]) for r in rows if r["opponent"] in ladder]
    if not results:
        print(f"{len(rows)} games recorded; their opponents are not on the calibrated ladder yet, so no rating")
        return
    rating, se = elo.rate_one(results, ladder)
    detail: dict[str, list] = {}
    for opp, sc in results:
        d = detail.setdefault(opp, [0.0, 0])
        d[0] += sc
        d[1] += 1
    summary = {"player": args.player, "elo": rating, "se": se, "games": len(results),
               "detail": {k: {"score": v[0], "games": v[1]} for k, v in detail.items()},
               "cost": round(ledger.cost, 2)}
    with open(os.path.join(args.run, "rating.json"), "w") as f:
        json.dump(summary, f, indent=1)
    print(f"{args.player}: Elo {rating:.0f} +- {se:.0f} over {len(results)} games  "
          + "  ".join(f"{k} {v[0]}/{v[1]}" for k, v in detail.items()) + f"  ${ledger.cost:.2f}", flush=True)


def h2h(args) -> None:
    """Direct match between two model settings ("model:effort"), colours alternating."""
    import math

    os.makedirs(os.path.join(args.run, "games"), exist_ok=True)
    ledger = Ledger(os.path.join(args.run, "ledger.jsonl"))
    players = {}
    for spec, book in ((args.a, args.playbook_a), (args.b, args.playbook_b)):
        model, effort = spec.split(":")
        client = make_client(model, None if effort == "default" else effort)
        players[spec] = LLMPlayer(client, ledger, args.mode, "")
        if book:
            with open(book) as f:
                players[spec].system = prompts.system_prompt(
                    args.mode, f.read(), "YOUR PLAYBOOK (the strategy you worked out from the rules before the match; "
                    "use it):")
    res_path = os.path.join(args.run, "h2h.jsonl")
    done = set()
    if os.path.exists(res_path):
        with open(res_path) as f:
            done = {json.loads(line)["game"] for line in f if line.strip()}

    import threading

    stop = threading.Event()

    def one(i: int) -> dict:
        a_white = i % 2 == 0
        white, black = (args.a, args.b) if a_white else (args.b, args.a)
        try:
            rec = play_game(players[white], players[black], args.mode, args.max_plies, seed=7000 + i,
                            label=f"{white} (W) vs {black} (B) #{i}", verbose=args.verbose,
                            partial_path=os.path.join(args.run, "games", f"h2h_{i:03d}.partial.json"),
                            should_stop=stop.is_set)
        except Exception as exc:  # noqa: BLE001 - the game is saved and resumes on rerun
            # A model that cannot be reached (quota, outage) will fail every game, so stop them all.
            stop.set()
            print(f"game {i} interrupted: {type(exc).__name__}: {str(exc)[:300]}", flush=True)
            return {}
        rec["white"], rec["black"] = white, black
        score_a = 0.5 if rec["winner"] is None else float((rec["winner"] == "white") == a_white)
        with open(os.path.join(args.run, "games", f"h2h_{i:03d}.json"), "w") as f:
            json.dump(rec, f, indent=1)
        row = {"game": i, "a": args.a, "b": args.b, "a_white": a_white, "score_a": score_a,
               "reason": rec["reason"], "plies": rec["plies"], "play_plies": rec["play_plies"],
               "cost": rec["cost"], "faults": rec["faults"]}
        with open(res_path, "a") as f:
            f.write(json.dumps(row) + "\n")
        print(json.dumps(row), flush=True)
        return row

    todo = [i for i in range(args.games) if i not in done]
    with ThreadPoolExecutor(max_workers=args.concurrency) as ex:
        list(ex.map(one, todo))
    if not os.path.exists(res_path):
        print("no finished games yet")
        return
    with open(res_path) as f:
        rows = [json.loads(line) for line in f if line.strip()]
    n = len(rows)
    score = sum(r["score_a"] for r in rows)
    wins = sum(1 for r in rows if r["score_a"] == 1.0)
    losses = sum(1 for r in rows if r["score_a"] == 0.0)
    # Elo difference with one virtual draw as a prior, and a standard error from the score variance.
    p = (score + 0.5) / (n + 1)
    diff = -400 * math.log10(1 / p - 1)
    var = sum((r["score_a"] - score / n) ** 2 for r in rows) / max(n - 1, 1) / n
    se = 400 / math.log(10) * math.sqrt(var) / max(p * (1 - p), 1e-6)
    print(f"{args.a} vs {args.b}: +{wins} -{losses} ={n - wins - losses}  score {score}/{n}  "
          f"Elo diff {diff:+.0f} +- {se:.0f}  cost ${ledger.cost:.2f}", flush=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    le = sub.add_parser("learn")
    le.add_argument("--run", required=True)
    le.add_argument("--mode", default="beginner")
    le.add_argument("--max-plies", type=int, default=200)
    le.add_argument("--model", default="sonnet", help="model alias/name for the claude CLI, or 'mock'")
    le.add_argument("--effort", default=None)
    le.add_argument("--reflect-model", default=None)
    le.add_argument("--reflect-effort", default=None)
    le.add_argument("--gens", type=int, default=1)
    le.add_argument("--games-per-gen", type=int, default=2)
    le.add_argument("--concurrency", type=int, default=4)
    le.add_argument("--max-words", type=int, default=700)
    le.add_argument("--max-cost", type=float, default=0.0, help="stop when the run's total cost exceeds this (USD)")
    le.add_argument("--verbose", action="store_true")
    ra = sub.add_parser("rate")
    ra.add_argument("--run", required=True)
    ra.add_argument("--gen", type=int, required=True)
    ra.add_argument("--games", type=int, default=4, help="games per rung")
    ra.add_argument("--rungs", default="ab:2:0.5,ab:2")
    ra.add_argument("--model", default=None)
    ra.add_argument("--effort", default=None)
    ra.add_argument("--concurrency", type=int, default=4)
    ra.add_argument("--seed", type=int, default=0)
    ra.add_argument("--verbose", action="store_true")
    hh = sub.add_parser("h2h")
    hh.add_argument("--run", required=True)
    hh.add_argument("--a", required=True, help="model:effort")
    hh.add_argument("--b", required=True, help="model:effort")
    hh.add_argument("--games", type=int, default=12)
    hh.add_argument("--playbook-a", default="", help="playbook file for player a")
    hh.add_argument("--playbook-b", default="", help="playbook file for player b")
    hh.add_argument("--mode", default="beginner")
    hh.add_argument("--max-plies", type=int, default=200)
    hh.add_argument("--concurrency", type=int, default=6)
    hh.add_argument("--verbose", action="store_true")
    vl = sub.add_parser("vsladder")
    vl.add_argument("--run", required=True)
    vl.add_argument("--player", required=True, help="model:effort")
    vl.add_argument("--rungs", required=True, help="comma-separated built-in agents")
    vl.add_argument("--games", type=int, default=6, help="games per rung")
    vl.add_argument("--playbook", default="", help="a playbook file to show the player (default: none)")
    vl.add_argument("--mode", default="advanced")
    vl.add_argument("--max-plies", type=int, default=200)
    vl.add_argument("--concurrency", type=int, default=8)
    vl.add_argument("--verbose", action="store_true")
    args = ap.parse_args()
    {"learn": learn, "rate": rate, "h2h": h2h, "vsladder": vs_ladder}[args.cmd](args)


if __name__ == "__main__":
    main()
