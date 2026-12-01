"""Move-quality benchmark: a cheap screening experiment for model and effort settings.

Instead of whole games, each observation is ONE move decision on a fixed position, graded by the
engine. The same positions are given to every (model, effort) cell, so positions act as blocks and
the comparison between cells is paired (a randomized complete block design).

    python -m gungi_lab.llm.bench build --games "runs/llm_*/games/*_vs_*.json" --n 36
    python -m gungi_lab.llm.bench run --out runs/bench_v1 --cells haiku:low,sonnet:low --positions 0-11
    python -m gungi_lab.llm.bench report --out runs/bench_v1

Grading: every legal move is scored by a depth-3 alpha-beta search with captures resolved at the
leaves (one step beyond the strongest calibrated ladder agent). "Regret" is how much worse the
chosen move is than the best one, in material points, with forced wins/losses clipped to +-15.
A "blunder" is a regret of 3 points or more. The grader shares the ladder agents' hand-written
material evaluation, so it measures tactical soundness, not positional judgement.
"""
from __future__ import annotations

import argparse
import glob
import json
import math
import os
import random
import time
from concurrent.futures import ThreadPoolExecutor

import gungi_engine as ge

from . import prompts
from .client import ClaudeCLI, Ledger, MockClient

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.normpath(os.path.join(HERE, "..", "..", "..", "data"))
CLIP = 15.0
BLUNDER = 3.0
DEPTH = 3


def utility(score: float) -> float:
    return max(-CLIP, min(CLIP, score))


def analyse(fen: str) -> dict[str, float]:
    return {m: utility(s) for m, s in ge.Game.from_fen(fen, 0).analyze(DEPTH)}


def build(args) -> None:
    """Samples decision positions from recorded games and keeps the ones where the choice matters."""
    rng = random.Random(args.seed)
    candidates = []
    for path in sorted(glob.glob(args.games)):
        with open(path) as f:
            rec = json.load(f)
        game = ge.Game(rec["mode"], rec["max_plies"])
        history: list[tuple[str, str]] = []
        for i, e in enumerate(rec["moves"]):
            # Positions where the LLM was to move, past the first few opening moves.
            if "fault" in e and i >= 8:
                candidates.append({"fen": game.fen(), "history": history[-12:], "ply": i, "source": os.path.basename(path)})
            game.play(e["move"])
            history = history + [(e["color"], e["move"])]
    rng.shuffle(candidates)
    kept = []
    seen_sources: dict[str, int] = {}
    for c in candidates:
        if len(kept) >= args.n:
            break
        # At most two positions per game so the set is varied.
        if seen_sources.get(c["source"], 0) >= 2:
            continue
        scores = analyse(c["fen"])
        best = max(scores.values())
        regrets = sorted(best - v for v in scores.values())
        blunder_share = sum(1 for r in regrets if r >= BLUNDER) / len(regrets)
        good_share = sum(1 for r in regrets if r < 1.0) / len(regrets)
        # Keep positions where the choice matters (a fifth of the moves or more are blunders) and
        # the game is not already lost whatever is played.
        if blunder_share < 0.2 or best <= -CLIP:
            continue
        del good_share
        c.update({"scores": scores, "best": best, "random_regret": sum(regrets) / len(regrets),
                  "blunder_share": blunder_share, "n_moves": len(scores)})
        kept.append(c)
        seen_sources[c["source"]] = seen_sources.get(c["source"], 0) + 1
    os.makedirs(DATA, exist_ok=True)
    out = os.path.join(DATA, args.name + ".json")
    with open(out, "w") as f:
        json.dump({"depth": DEPTH, "clip": CLIP, "positions": kept}, f)
    print(f"{len(kept)} positions -> {out}")
    print("mean regret of a random legal move: %.2f; mean share of blunders among legal moves: %.2f" % (
        sum(p["random_regret"] for p in kept) / len(kept), sum(p["blunder_share"] for p in kept) / len(kept)))


def anchors(args) -> None:
    """Grades the built-in ladder agents on the same positions (free), to anchor the regret scale."""
    with open(os.path.join(DATA, args.name + ".json")) as f:
        positions = json.load(f)["positions"]
    out = {}
    print(f"{'agent':<10} {'regret':>7} {'blunder%':>9}")
    for agent in args.agents.split(","):
        regrets = []
        for i, p in enumerate(positions):
            for seed in range(args.reps):
                mv = ge.Game.from_fen(p["fen"], 0).agent_move(agent, 1000 * i + seed)
                regrets.append(p["best"] - p["scores"][mv])
        out[agent] = {"regret": sum(regrets) / len(regrets),
                      "blunder": sum(1 for r in regrets if r >= BLUNDER) / len(regrets)}
        print(f"{agent:<10} {out[agent]['regret']:>7.2f} {100 * out[agent]['blunder']:>8.0f}%")
    with open(os.path.join(DATA, args.name + "_anchors.json"), "w") as f:
        json.dump(out, f, indent=1)


def parse_range(text: str, n: int) -> list[int]:
    out: list[int] = []
    for part in text.split(","):
        if "-" in part:
            a, b = part.split("-")
            out += list(range(int(a), int(b) + 1))
        else:
            out.append(int(part))
    return [i for i in out if i < n]


def run(args) -> None:
    with open(os.path.join(DATA, args.name + ".json")) as f:
        bench = json.load(f)
    positions = bench["positions"]
    os.makedirs(args.out, exist_ok=True)
    res_path = os.path.join(args.out, "results.jsonl")
    done = set()
    if os.path.exists(res_path):
        with open(res_path) as f:
            done = {(r["cell"], r["position"], r["rep"]) for r in map(json.loads, f)}
    ledger = Ledger(os.path.join(args.out, "ledger.jsonl"))
    jobs = []
    for cell in args.cells.split(","):
        for i in parse_range(args.positions, len(positions)):
            for rep in range(args.reps):
                if (cell, i, rep) not in done:
                    jobs.append((cell, i, rep))
    # Random run order, so drift in the service does not line up with any factor.
    random.Random(args.seed).shuffle(jobs)
    clients = {}
    system = prompts.system_prompt(args.mode, "")
    import threading
    lock = threading.Lock()

    def one(job):
        cell, i, rep = job
        model, effort = cell.split(":")
        with lock:
            if cell not in clients:
                clients[cell] = MockClient() if model == "mock" else ClaudeCLI(model, None if effort == "default" else effort)
        client = clients[cell]
        p = positions[i]
        game = ge.Game.from_fen(p["fen"], 0)
        color = game.turn
        legal_view = [prompts.to_view(m, color) for m in game.legal_moves()]
        hist = [("you" if c == color else "enemy", prompts.to_view(m, color)) for c, m in p["history"]]
        user = prompts.state_text(game, hist)
        t = time.time()
        reply = client.ask(system, user)
        ledger.add(cell, reply)
        mv = prompts.parse_reply(reply.text, legal_view)
        row = {"cell": cell, "model": model, "effort": effort, "position": i, "rep": rep,
               "cost": reply.cost_usd, "out_tokens": reply.output_tokens, "seconds": round(time.time() - t, 1),
               "served_model": reply.model}
        if mv is None:
            # An unusable answer is scored as a random legal move would be on average.
            row.update({"move": None, "regret": p["random_regret"], "valid": False})
        else:
            real = prompts.from_view(mv, color)
            row.update({"move": real, "regret": p["best"] - p["scores"][real], "valid": True})
        with lock:
            with open(res_path, "a") as f:
                f.write(json.dumps(row) + "\n")
        print(f"{cell:<14} pos {i:2d}  regret {row['regret']:5.1f}  ${row['cost']:.3f}  {row['seconds']:.0f}s  "
              f"{row['out_tokens']} out", flush=True)
        if args.max_cost and ledger.cost > args.max_cost:
            raise SystemExit(f"cost limit ${args.max_cost} reached")
        return row

    with ThreadPoolExecutor(max_workers=args.concurrency) as ex:
        list(ex.map(one, jobs))
    print(f"total cost of this benchmark so far: ${ledger.cost:.2f} over {ledger.calls} calls")


def load_results(out: str) -> list[dict]:
    with open(os.path.join(out, "results.jsonl")) as f:
        return [json.loads(line) for line in f if line.strip()]


def report(args) -> None:
    rows = load_results(args.out)
    cells = sorted({r["cell"] for r in rows}, key=lambda c: (["haiku", "sonnet", "opus"].index(c.split(":")[0])
                   if c.split(":")[0] in ("haiku", "sonnet", "opus") else 9,
                   ["low", "medium", "high", "xhigh", "max", "default"].index(c.split(":")[1])))
    by: dict[str, dict[int, list[dict]]] = {c: {} for c in cells}
    for r in rows:
        by[r["cell"]].setdefault(r["position"], []).append(r)
    print(f"{'cell':<14} {'n':>3} {'regret':>7} {'+-se':>6} {'blunder%':>8} {'$/move':>8} {'sec':>5} {'out tok':>8}")
    summary = {}
    for c in cells:
        rs = [r for rr in by[c].values() for r in rr]
        n = len(rs)
        mean = sum(r["regret"] for r in rs) / n
        sd = math.sqrt(sum((r["regret"] - mean) ** 2 for r in rs) / max(n - 1, 1))
        summary[c] = {
            "n": n, "regret": mean, "se": sd / math.sqrt(n),
            "blunder": sum(1 for r in rs if r["regret"] >= BLUNDER) / n,
            "cost": sum(r["cost"] for r in rs) / n, "seconds": sum(r["seconds"] for r in rs) / n,
            "out_tokens": sum(r["out_tokens"] for r in rs) / n, "invalid": sum(1 for r in rs if not r["valid"]),
        }
        s = summary[c]
        print(f"{c:<14} {n:>3} {s['regret']:>7.2f} {s['se']:>6.2f} {100 * s['blunder']:>7.0f}% {s['cost']:>8.4f} "
              f"{s['seconds']:>5.0f} {s['out_tokens']:>8.0f}")
    # Paired differences against the reference cell, over the positions both cells answered.
    ref = args.ref if args.ref in by else cells[0]
    print(f"\npaired difference in regret vs {ref} (negative = better than {ref}), same positions:")
    for c in cells:
        if c == ref:
            continue
        common = sorted(set(by[c]) & set(by[ref]))
        if len(common) < 2:
            continue
        d = [sum(r["regret"] for r in by[c][i]) / len(by[c][i]) - sum(r["regret"] for r in by[ref][i]) / len(by[ref][i])
             for i in common]
        m = sum(d) / len(d)
        se = math.sqrt(sum((x - m) ** 2 for x in d) / (len(d) - 1) / len(d))
        print(f"  {c:<14} {m:+6.2f} +- {se:.2f}  (n={len(common)}, t={m / se if se else 0:+.1f})")
    with open(os.path.join(args.out, "summary.json"), "w") as f:
        json.dump(summary, f, indent=1)


MODELS = ["haiku", "sonnet", "opus"]
EFFORTS = ["low", "medium", "high"]


def cell_means(rows: list[dict]) -> dict[str, dict[int, float]]:
    """Mean regret per cell and position (replicates averaged)."""
    acc: dict[str, dict[int, list[float]]] = {}
    for r in rows:
        acc.setdefault(r["cell"], {}).setdefault(r["position"], []).append(r["regret"])
    return {c: {i: sum(v) / len(v) for i, v in d.items()} for c, d in acc.items()}


def contrast(means: dict[str, dict[int, float]], weights: dict[str, float]) -> tuple[float, float, int]:
    """A linear contrast of cells, evaluated within each position and averaged over positions.

    Positions are blocks: the standard error comes from the spread of the per-position contrast.
    """
    common = None
    for c in weights:
        common = set(means[c]) if common is None else common & set(means[c])
    vals = [sum(w * means[c][i] for c, w in weights.items()) for i in sorted(common)]
    n = len(vals)
    m = sum(vals) / n
    se = math.sqrt(sum((v - m) ** 2 for v in vals) / (n - 1) / n) if n > 1 else float("nan")
    return m, se, n


def regret_to_elo(regret: float, anchors: dict[str, dict], ladder: dict[str, float]) -> float:
    """Rough ladder-Elo equivalent of a mean regret, interpolated along the depth-2 agents."""
    chain = ["random", "ab:2:0.75", "ab:2:0.5", "ab:2:0.25", "ab:2"]
    pts = sorted((anchors[a]["regret"], ladder[a]) for a in chain if a in anchors and a in ladder)
    if regret <= pts[0][0]:
        return pts[0][1]
    for (r0, e0), (r1, e1) in zip(pts, pts[1:]):
        if regret <= r1:
            return e0 + (e1 - e0) * (regret - r0) / (r1 - r0)
    return pts[-1][1]


def doe(args) -> None:
    """Factorial analysis: main effects of model and effort, interaction, and the cost frontier."""
    rows = load_results(args.out)
    means = cell_means(rows)
    cells = [f"{m}:{e}" for m in MODELS for e in EFFORTS if f"{m}:{e}" in means]
    with open(os.path.join(DATA, args.name + "_anchors.json")) as f:
        anchors = json.load(f)
    from .. import arena
    ladder = arena.load_ladder(args.mode, 200)
    stats = {}
    print(f"{'cell':<14} {'calls':>5} {'regret':>7} {'+-se':>5} {'blunder%':>8} {'~Elo':>5} {'$/move':>8} {'sec':>5}")
    for c in cells:
        rs = [r for r in rows if r["cell"] == c]
        per_pos = list(means[c].values())
        m = sum(per_pos) / len(per_pos)
        se = math.sqrt(sum((v - m) ** 2 for v in per_pos) / (len(per_pos) - 1) / len(per_pos))
        stats[c] = {"calls": len(rs), "positions": len(per_pos), "regret": m, "se": se,
                    "blunder": sum(1 for r in rs if r["regret"] >= BLUNDER) / len(rs),
                    "elo": regret_to_elo(m, anchors, ladder),
                    "cost": sum(r["cost"] for r in rs) / len(rs), "seconds": sum(r["seconds"] for r in rs) / len(rs),
                    "invalid": sum(1 for r in rs if not r["valid"])}
        s_ = stats[c]
        print(f"{c:<14} {s_['calls']:>5} {s_['regret']:>7.2f} {s_['se']:>5.2f} {100 * s_['blunder']:>7.0f}% "
              f"{s_['elo']:>5.0f} {s_['cost']:>8.4f} {s_['seconds']:>5.0f}")
    full = len(cells) == 9
    effects = {}

    def show(label: str, weights: dict[str, float]) -> None:
        m, se, n = contrast(means, weights)
        effects[label] = {"estimate": m, "se": se, "n": n, "t": m / se if se else 0.0}
        print(f"  {label:<44} {m:+6.2f} +- {se:.2f}   t = {m / se if se else 0:+.1f}  (n = {n})")

    if full:
        print("\nMain effects and interaction (regret points; negative = better). Paired within position.")
        avg = lambda keys: {k: 1.0 / len(keys) for k in keys}  # noqa: E731
        def diff(a: list[str], b: list[str]) -> dict[str, float]:
            w = {k: v for k, v in avg(a).items()}
            for k, v in avg(b).items():
                w[k] = w.get(k, 0.0) - v
            return w
        by_model = {m: [f"{m}:{e}" for e in EFFORTS] for m in MODELS}
        by_effort = {e: [f"{m}:{e}" for m in MODELS] for e in EFFORTS}
        show("model: sonnet - haiku (all efforts)", diff(by_model["sonnet"], by_model["haiku"]))
        show("model: opus - haiku (all efforts)", diff(by_model["opus"], by_model["haiku"]))
        show("model: opus - sonnet (all efforts)", diff(by_model["opus"], by_model["sonnet"]))
        show("effort: medium - low (all models)", diff(by_effort["medium"], by_effort["low"]))
        show("effort: high - low (all models)", diff(by_effort["high"], by_effort["low"]))
        for m in MODELS:
            show(f"effort within {m}: high - low", {f"{m}:high": 1.0, f"{m}:low": -1.0})
        show("interaction: (high-low) opus vs haiku",
             {"opus:high": 1.0, "opus:low": -1.0, "haiku:high": -1.0, "haiku:low": 1.0})
        show("interaction: (high-low) sonnet vs haiku",
             {"sonnet:high": 1.0, "sonnet:low": -1.0, "haiku:high": -1.0, "haiku:low": 1.0})
    # Cost frontier: cells not beaten on both cost and regret by another cell.
    frontier = [c for c in cells if not any(
        stats[o]["cost"] <= stats[c]["cost"] and stats[o]["regret"] < stats[c]["regret"] for o in cells if o != c)]
    print("\nCost frontier (no other cell is both cheaper and better): " + ", ".join(frontier))
    out = {"cells": stats, "effects": effects, "frontier": frontier, "anchors": anchors,
           "total_cost": sum(r["cost"] for r in rows), "calls": len(rows)}
    with open(os.path.join(args.out, "doe.json"), "w") as f:
        json.dump(out, f, indent=1)
    doe_chart(out, os.path.join(args.out, "cost_vs_quality.png"))
    print(f"total: {len(rows)} calls, ${out['total_cost']:.2f}")


def doe_chart(out: dict, path: str) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    colors = {"haiku": "#257de0", "sonnet": "#f47230", "opus": "#00b894"}
    markers = {"low": "o", "medium": "s", "high": "D"}
    text, muted, grid = "#191919", "#666666", "#e6e6e6"
    fig, ax = plt.subplots(figsize=(9, 5.2), dpi=160)
    xs = [s["cost"] for s in out["cells"].values()]
    x_lo, x_hi = min(xs) / 1.8, max(xs) * 1.8
    for name in ("random", "ab:2:0.5", "ab:2:0.25", "ab:2", "ab:3"):
        if name in out["anchors"]:
            y = out["anchors"][name]["regret"]
            ax.axhline(y, color=grid, lw=1, zorder=0)
            ax.text(x_hi * 1.04, y, name, va="center", ha="left", fontsize=7.5, color=muted, clip_on=False)
    for model in MODELS:
        pts = [(c, s) for c, s in out["cells"].items() if c.startswith(model + ":")]
        if not pts:
            continue
        ax.plot([s["cost"] for _, s in pts], [s["regret"] for _, s in pts], color=colors[model], lw=2, zorder=2,
                label=f"Claude {model.capitalize()}")
        # Labels go above for Haiku and Sonnet and below for Opus, whose points sit beside Sonnet's.
        offset = {"haiku": (0, 9), "sonnet": (0, 9), "opus": (0, -15)}[model]
        for c, s in pts:
            effort = c.split(":")[1]
            ax.plot([s["cost"]], [s["regret"]], color=colors[model], marker=markers[effort], ms=8, mec="white",
                    mew=1.4, zorder=3, ls="none")
            ax.annotate(effort, (s["cost"], s["regret"]), xytext=offset, textcoords="offset points", fontsize=8,
                        color=text, ha="center")
    ax.set_xscale("log")
    ax.set_xlim(x_lo, x_hi)
    ax.set_xlabel("Cost per move decision, USD (log scale)", color=muted, fontsize=9)
    ax.set_ylabel("Mean regret vs depth-3 search, material points (lower is better)", color=muted, fontsize=9)
    ax.set_title("Move quality vs cost by model and effort", loc="left", fontsize=11, color=text, pad=22)
    ax.text(0, 1.03, "Same positions for every setting; the s.e. of a difference between two settings is about 0.5 "
            "points. Grey lines: built-in agents.", transform=ax.transAxes, fontsize=8, color=muted)
    ax.set_ylim(0, 5.8)
    ticks = [t for t in (0.001, 0.003, 0.01, 0.03, 0.1) if x_lo <= t <= x_hi]
    ax.set_xticks(ticks)
    ax.set_xticklabels([f"${t:g}" for t in ticks])
    ax.minorticks_off()
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(grid)
    ax.tick_params(colors=muted, labelsize=8, length=0)
    ax.legend(frameon=False, fontsize=8.5, loc="lower left", labelcolor=text)
    fig.subplots_adjust(right=0.88)
    fig.savefig(path, facecolor="white")
    plt.close(fig)


def main() -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build")
    b.add_argument("--games", default="runs/llm_*/games/*_vs_*.json")
    b.add_argument("--n", type=int, default=36)
    b.add_argument("--name", default="bench_beginner")
    b.add_argument("--seed", type=int, default=0)
    r = sub.add_parser("run")
    r.add_argument("--out", required=True)
    r.add_argument("--name", default="bench_beginner")
    r.add_argument("--mode", default="beginner")
    r.add_argument("--cells", required=True, help="comma-separated model:effort, e.g. haiku:low,opus:high")
    r.add_argument("--positions", default="0-11")
    r.add_argument("--reps", type=int, default=1)
    r.add_argument("--concurrency", type=int, default=6)
    r.add_argument("--max-cost", type=float, default=0.0)
    r.add_argument("--seed", type=int, default=0)
    a = sub.add_parser("anchors")
    a.add_argument("--name", default="bench_beginner")
    a.add_argument("--agents", default="random,ab:1,ab:2:0.75,ab:2:0.5,ab:2:0.25,ab:2,ab:3:0.3,ab:3")
    a.add_argument("--reps", type=int, default=20)
    d = sub.add_parser("doe")
    d.add_argument("--out", required=True)
    d.add_argument("--name", default="bench_beginner")
    d.add_argument("--mode", default="beginner")
    p = sub.add_parser("report")
    p.add_argument("--out", required=True)
    p.add_argument("--ref", default="haiku:low")
    args = ap.parse_args()
    {"build": build, "run": run, "report": report, "anchors": anchors, "doe": doe}[args.cmd](args)


if __name__ == "__main__":
    main()
