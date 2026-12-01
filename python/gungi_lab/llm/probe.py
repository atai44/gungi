"""Diagnostics: why do stronger models not choose better moves?

Three probes on the benchmark positions (`bench.py`), each graded by the engine:

- `quiz`:    no move is asked for. The model lists every capture the ENEMY could make right now.
             Tests whether the model can read threats off the board at all.
- `threats`: the usual move prompt plus the list of enemy captures currently available.
- `tags`:    as `threats`, and every legal move after which the moved piece could be captured at
             once is marked with `!`. If move quality jumps with these facts supplied, the
             bottleneck is perceiving tactics, not deciding what to do about them.

    python -m gungi_lab.llm.probe run --out runs/probe_v1 --variant quiz --cells haiku:medium,opus:medium
    python -m gungi_lab.llm.probe report --out runs/probe_v1 --baseline runs/bench_v2
    python -m gungi_lab.llm.probe mistakes runs/bench_v2 runs/probe_v1     # classify the errors
"""
from __future__ import annotations

import argparse
import json
import math
import os
import random
import re
import threading
import time
from concurrent.futures import ThreadPoolExecutor

import gungi_engine as ge

from . import prompts
from .bench import BLUNDER, DATA, cell_means, contrast, load_results, parse_range
from .client import ClaudeCLI, Ledger, MockClient


def enemy_captures(game) -> list[str]:
    """Captures (from+to, real coordinates) the opponent could play if it were their turn now."""
    fields = game.fen().split(" ")
    fields[1] = "b" if fields[1] == "w" else "w"
    flipped = ge.Game.from_fen(" ".join(fields), 0)
    if flipped.is_over():
        return []
    return sorted({m[:4] for m in flipped.legal_moves() if "*" not in m and m[4:5] == "x"})


def en_prise_moves(game) -> set[str]:
    """Legal moves after which the opponent can immediately capture the piece that moved."""
    out = set()
    for mv in game.legal_moves():
        if mv == "done":
            continue
        dest = mv.split("*")[1][:2] if "*" in mv else mv[2:4]
        nxt = game.copy()
        nxt.play(mv)
        if nxt.is_over():
            continue
        if any("*" not in r and r[2:4] == dest and r[4:5] == "x" for r in nxt.legal_moves()):
            out.add(mv)
    return out


QUIZ_SYSTEM = (
    "You are analysing a position of the board game Gungi. Be exact.\n\n" + prompts.RULES
    + "\nThis game's variant ({mode}): {note}\n\n"
    "TASK\nDo not choose a move. List every capture the ENEMY (lowercase) could make if it were the "
    "enemy's turn right now: each as the enemy piece's square followed by the target square, e.g. `e6e5`. "
    "Remember that enemy pieces move DOWN the board, that a piece's tier extends its reach, and that a piece "
    "can only capture a tower no taller than its own tier.\n"
    "Work through the enemy top pieces one by one, then finish with exactly one line:\n"
    "ENEMY CAPTURES: <comma-separated list, or `none`>\n"
)
CAPTURE_LINE = re.compile(r"ENEMY CAPTURES:\s*(.*)", re.IGNORECASE)
PAIR = re.compile(r"[a-i][1-9][a-i][1-9]")


def run(args) -> None:
    with open(os.path.join(DATA, args.name + ".json")) as f:
        positions = json.load(f)["positions"]
    os.makedirs(args.out, exist_ok=True)
    res_path = os.path.join(args.out, "results.jsonl")
    done = set()
    if os.path.exists(res_path):
        with open(res_path) as f:
            done = {(r["variant"], r["cell"], r["position"], r["rep"]) for r in map(json.loads, f)}
    ledger = Ledger(os.path.join(args.out, "ledger.jsonl"))
    jobs = [(v, c, i, rep) for v in args.variant.split(",") for c in args.cells.split(",")
            for i in parse_range(args.positions, len(positions)) for rep in range(args.reps)
            if (v, c, i, rep) not in done]
    random.Random(args.seed).shuffle(jobs)
    clients: dict[str, object] = {}
    lock = threading.Lock()
    move_system = prompts.system_prompt(args.mode, "")
    quiz_system = QUIZ_SYSTEM.format(mode=args.mode, note=prompts.MODE_NOTES[args.mode])

    def one(job):
        variant, cell, i, rep = job
        model, effort = cell.split(":")
        with lock:
            if cell not in clients:
                clients[cell] = MockClient() if model == "mock" else ClaudeCLI(model, effort)
        p = positions[i]
        game = ge.Game.from_fen(p["fen"], 0)
        color = game.turn
        hist = [("you" if c == color else "enemy", prompts.to_view(m, color)) for c, m in p["history"]]
        truth = [prompts.to_view(m, color) for m in enemy_captures(game)]
        row = {"variant": variant, "cell": cell, "position": i, "rep": rep}
        t = time.time()
        if variant == "quiz":
            reply = clients[cell].ask(quiz_system, prompts.state_text(game, hist, include_moves=False))
            found = CAPTURE_LINE.findall(reply.text)
            said = sorted(set(PAIR.findall(found[-1]))) if found else []
            hit = len(set(said) & set(truth))
            row.update({"truth": truth, "said": said, "hit": hit, "answered": bool(found),
                        "exact": bool(found) and set(said) == set(truth)})
        else:
            extra = ["ENGINE FACTS (always correct):",
                     "Captures the enemy could make right now if you do nothing about them: "
                     + (", ".join(truth) if truth else "none") + "."]
            tags = None
            if variant == "tags":
                tags = {prompts.to_view(m, color) for m in en_prise_moves(game)}
                extra.append("In the legal move list, a trailing `!` marks a move after which the enemy can "
                             "immediately capture the piece you just moved or dropped (it may still be a good "
                             "trade). Do not write the `!` in your answer.")
            legal_view = [prompts.to_view(m, color) for m in game.legal_moves()]
            reply = clients[cell].ask(move_system, prompts.state_text(game, hist, extra=extra, tags=tags))
            mv = prompts.parse_reply(reply.text, legal_view)
            if mv is None:
                row.update({"move": None, "regret": p["random_regret"], "valid": False})
            else:
                real = prompts.from_view(mv, color)
                row.update({"move": real, "regret": p["best"] - p["scores"][real], "valid": True})
        ledger.add(f"{variant}/{cell}", reply)
        row.update({"cost": reply.cost_usd, "seconds": round(time.time() - t, 1), "out_tokens": reply.output_tokens})
        with lock:
            with open(res_path, "a") as f:
                f.write(json.dumps(row) + "\n")
        brief = f"regret {row['regret']:.1f}" if "regret" in row else f"{row['hit']}/{len(truth)} found, {len(row['said'])} listed"
        print(f"{variant:<8} {cell:<14} pos {i:2d}  {brief}  ${row['cost']:.3f}", flush=True)

    with ThreadPoolExecutor(max_workers=args.concurrency) as ex:
        list(ex.map(one, jobs))
    print(f"probe cost so far: ${ledger.cost:.2f} over {ledger.calls} calls")


def report(args) -> None:
    rows = load_results(args.out)
    out: dict = {"quiz": {}, "moves": {}}
    quiz = [r for r in rows if r["variant"] == "quiz"]
    if quiz:
        print("Threat-reading quiz: list every capture the enemy could make")
        print(f"{'cell':<14} {'n':>3} {'recall':>7} {'precision':>9} {'exact':>6} {'true/pos':>8} {'listed/pos':>10}")
        for cell in sorted({r["cell"] for r in quiz}):
            rs = [r for r in quiz if r["cell"] == cell]
            true_n = sum(len(r["truth"]) for r in rs)
            said_n = sum(len(r["said"]) for r in rs)
            hit = sum(r["hit"] for r in rs)
            out["quiz"][cell] = {"n": len(rs), "recall": hit / max(true_n, 1), "precision": hit / max(said_n, 1),
                                 "exact": sum(1 for r in rs if r["exact"]) / len(rs),
                                 "true_per_position": true_n / len(rs), "listed_per_position": said_n / len(rs)}
            q = out["quiz"][cell]
            print(f"{cell:<14} {len(rs):>3} {100 * q['recall']:>6.0f}% {100 * q['precision']:>8.0f}% "
                  f"{100 * q['exact']:>5.0f}% {q['true_per_position']:>8.1f} {q['listed_per_position']:>10.1f}")
    moves = [r for r in rows if r["variant"] != "quiz"]
    if moves:
        base_rows = [dict(r, variant="base") for r in load_results(args.baseline)] if args.baseline else []
        allm = base_rows + moves
        cells = sorted({r["cell"] for r in moves})
        variants = [v for v in ("base", "threats", "tags") if any(r["variant"] == v for r in allm)]
        means = cell_means([dict(r, cell=f"{r['cell']}|{r['variant']}") for r in allm if r["cell"] in cells])
        print("\nMove quality with tactical facts supplied (mean regret, blunder share)")
        print(f"{'cell':<14} " + " ".join(f"{v:>16}" for v in variants) + f" {'tags - base':>22}")
        for cell in cells:
            cols = []
            for v in variants:
                rs = [r for r in allm if r["cell"] == cell and r["variant"] == v]
                if not rs:
                    cols.append(f"{'-':>16}")
                    continue
                key = f"{cell}|{v}"
                m = sum(means[key].values()) / len(means[key])
                b = sum(1 for r in rs if r["regret"] >= BLUNDER) / len(rs)
                out["moves"].setdefault(cell, {})[v] = {"regret": m, "blunder": b, "calls": len(rs)}
                cols.append(f"{m:>9.2f} ({100 * b:>2.0f}%)")
            delta = ""
            if f"{cell}|base" in means and f"{cell}|tags" in means:
                d, se, n = contrast(means, {f"{cell}|tags": 1.0, f"{cell}|base": -1.0})
                out["moves"][cell]["tags_minus_base"] = {"estimate": d, "se": se, "n": n}
                delta = f"{d:+.2f} +- {se:.2f} (t={d / se:+.1f})"
            print(f"{cell:<14} " + " ".join(cols) + f" {delta:>22}")
    with open(os.path.join(args.out, "report.json"), "w") as f:
        json.dump(out, f, indent=1)


VALUES = dict(zip("MGLJSNRYFPCAKT", [0, 9, 8, 5, 4, 4, 4, 4, 3, 1.5, 5, 4, 4, 3]))


def material_balance(game) -> float:
    """Plain piece count by value for the side to move (board, covered pieces and hands all in full)."""
    upper = game.turn == "white"
    total = 0.0
    for tower in game.towers().values():
        for ch in tower:
            total += VALUES[ch.upper()] * (1 if ch.isupper() == upper else -1)
    enemy = "black" if game.turn == "white" else "white"
    for color, sign in ((game.turn, 1), (enemy, -1)):
        for letter, n in game.hand(color).items():
            total += sign * VALUES[letter] * n
    return total


def mistakes(args) -> None:
    """Re-grades recorded answers by material only and classifies every 3-point mistake.

    - missed win: a line winning material existed and the answer did not take it. "one-move" if a
      single capture wins it, "deeper" if it needs the reply and a follow-up.
    - dropped material: the answer loses material against the best reply.
    """
    with open(os.path.join(DATA, args.name + ".json")) as f:
        positions = json.load(f)["positions"]
    clip = 15.0
    info = {}
    rows = [dict(r, variant=r.get("variant", "base")) for run in args.runs for r in load_results(run)]
    rows = [r for r in rows if r.get("move")]
    for i in sorted({r["position"] for r in rows}):
        game = ge.Game.from_fen(positions[i]["fen"], 0)
        cur = material_balance(game)
        gains = {}
        for depth in (1, 2, 3):
            gains[depth] = {m: (max(-clip, min(clip, s - cur)) if abs(s) < 1000 else math.copysign(clip, s))
                            for m, s in game.analyze(depth, True, True)}
        info[i] = {"gains": gains, "threats": bool(enemy_captures(game)), "en_prise": en_prise_moves(game)}
    wins = sum(1 for x in info.values() if max(x["gains"][3].values()) >= 3)
    print(f"{len(info)} positions; a material win of 3+ points exists in {wins}")
    keys = ["ok", "missed win", "  one-move", "  deeper", "dropped material", "  moved piece hung",
            "  existing threat ignored", "  other", "regret"]
    out = {}
    groups = sorted({(r["cell"], r["variant"]) for r in rows})
    print(f"{'cell':<14} {'variant':<8} {'n':>4} " + " ".join(f"{k.strip():>12}"[:12].rjust(12) for k in keys))
    for cell, variant in groups:
        k = dict.fromkeys(keys, 0.0)
        rs = [r for r in rows if r["cell"] == cell and r["variant"] == variant]
        per_pos: dict[int, list[float]] = {}
        for r in rs:
            x = info[r["position"]]
            g3 = x["gains"][3]
            best, chosen = max(g3.values()), g3[r["move"]]
            per_pos.setdefault(r["position"], []).append(best - chosen)
            if best - chosen < 3:
                k["ok"] += 1
            elif chosen <= -1.5:
                k["dropped material"] += 1
                if r["move"] in x["en_prise"]:
                    k["  moved piece hung"] += 1
                elif x["threats"]:
                    k["  existing threat ignored"] += 1
                else:
                    k["  other"] += 1
            else:
                k["missed win"] += 1
                k["  one-move" if max(x["gains"][1].values()) >= best - 1 else "  deeper"] += 1
        n = len(rs)
        share = {key: v / n for key, v in k.items()}
        share["regret"] = sum(sum(v) / len(v) for v in per_pos.values()) / len(per_pos)
        out[f"{cell}|{variant}"] = dict(share, n=n)
        print(f"{cell:<14} {variant:<8} {n:>4} " + " ".join(
            (f"{share[key]:>12.2f}" if key == "regret" else f"{100 * share[key]:>11.0f}%") for key in keys))
    with open(os.path.join(args.runs[0], "mistakes.json"), "w") as f:
        json.dump(out, f, indent=1)


def main() -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--out", required=True)
    r.add_argument("--name", default="bench_v2")
    r.add_argument("--mode", default="beginner")
    r.add_argument("--variant", required=True, help="comma-separated: quiz, threats, tags")
    r.add_argument("--cells", required=True)
    r.add_argument("--positions", default="0-29")
    r.add_argument("--reps", type=int, default=1)
    r.add_argument("--concurrency", type=int, default=8)
    r.add_argument("--seed", type=int, default=0)
    p = sub.add_parser("report")
    p.add_argument("--out", required=True)
    p.add_argument("--baseline", default="", help="a bench run directory with unaided results for the same positions")
    m = sub.add_parser("mistakes")
    m.add_argument("runs", nargs="+", help="bench/probe run directories with recorded answers")
    m.add_argument("--name", default="bench_v2")
    args = ap.parse_args()
    {"run": run, "report": report, "mistakes": mistakes}[args.cmd](args)


if __name__ == "__main__":
    main()
