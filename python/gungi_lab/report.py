"""Collects results of both arms and draws the comparison chart.

    python -m gungi_lab.report --az runs/az_beginner --llm runs/llm_haiku_beginner --out runs/report

Writes <out>/summary.json and <out>/elo_vs_games.png.
"""
from __future__ import annotations

import argparse
import json
import os

from . import arena

BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
LLM_STYLES = [(ORANGE, "s"), (AQUA, "D")]
TEXT, MUTED, GRID = "#191919", "#666666", "#e6e6e6"


def read_jsonl(path: str) -> list[dict]:
    if not os.path.exists(path):
        return []
    with open(path) as f:
        return [json.loads(line) for line in f if line.strip()]


def collect(az_run: str | None, llm_runs: list[str], mode: str, max_plies: int) -> dict:
    ladder = arena.load_ladder(mode, max_plies)
    out: dict = {"mode": mode, "max_plies": max_plies, "ladder": ladder, "az": [], "llm": {}}
    if az_run:
        for r in read_jsonl(os.path.join(az_run, "eval_log.jsonl")):
            out["az"].append({
                "games": r["games"], "elo": r["elo"], "se": r["se"], "iteration": r["iteration"],
                "hours": (r["selfplay_seconds"] + r["train_seconds"]) / 3600.0, "sims": r["sims"],
                "detail": r["detail"],
            })
    for run in llm_runs:
        with open(os.path.join(run, "config.json")) as f:
            cfg = json.load(f)
        per_gen = cfg["games_per_gen"]
        latest: dict[int, dict] = {}
        for r in read_jsonl(os.path.join(run, "eval_log.jsonl")):
            latest[r["gen"]] = r  # later rows include earlier games of the same generation
        ledger = read_jsonl(os.path.join(run, "ledger.jsonl"))
        out["llm"][os.path.basename(run.rstrip("/"))] = {
            "model": cfg["model"], "effort": cfg.get("effort"), "games_per_gen": per_gen,
            "total_cost_usd": round(sum(x.get("cost_usd", 0.0) for x in ledger), 2),
            "calls": len(ledger),
            "points": [
                {"gen": g, "games": g * per_gen, "elo": r["elo"], "se": r["se"], "detail": r["detail"],
                 "rating_games": len(r["results"])}
                for g, r in sorted(latest.items())
            ],
            "learn": read_jsonl(os.path.join(run, "learn_log.jsonl")),
        }
    return out


def chart(summary: dict, path: str) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(9, 5.2), dpi=160)
    ladder = summary["ladder"]
    # Symlog-like x: generation 0 (no self-play) sits at the left edge, labelled "0".
    def x_of(games: float) -> float:
        return max(games, 0.5)

    xs_all = [x_of(p["games"]) for p in summary["az"]]
    for run in summary["llm"].values():
        xs_all += [x_of(p["games"]) for p in run["points"]]
    x_max = max(xs_all + [10.0]) * 1.6
    # Rungs within 30 Elo of each other share one label so the names do not collide.
    groups: list[tuple[float, list[str]]] = []
    for name, rating in sorted(ladder.items(), key=lambda kv: kv[1]):
        ax.axhline(rating, color=GRID, lw=1, zorder=0)
        if groups and rating - groups[-1][0] < 30:
            groups[-1][1].append(name)
        else:
            groups.append((rating, [name]))
    for rating, names in groups:
        ax.text(x_max * 1.03, rating, " / ".join(names), va="center", ha="left", fontsize=7.5, color=MUTED,
                clip_on=False)
    if summary["az"]:
        pts = summary["az"]
        xs, ys, es = [x_of(p["games"]) for p in pts], [p["elo"] for p in pts], [p["se"] for p in pts]
        ax.fill_between(xs, [y - e for y, e in zip(ys, es)], [y + e for y, e in zip(ys, es)], color=BLUE,
                        alpha=0.12, lw=0)
        ax.plot(xs, ys, color=BLUE, lw=2, marker="o", ms=4.5, mec="white", mew=1, label="AlphaZero-style self-play (4 CPU cores)")
        ax.annotate("AlphaZero-style", (xs[-1], ys[-1]), xytext=(-6, 9), textcoords="offset points",
                    ha="right", fontsize=9, color=TEXT)
    for k, (name, run) in enumerate(summary["llm"].items()):
        pts = run["points"]
        if not pts:
            continue
        color, marker = LLM_STYLES[k % len(LLM_STYLES)]
        # Runs that share an x position are nudged apart so their error bars stay readable.
        nudge = 1.0 + 0.18 * k
        xs, ys, es = [x_of(p["games"]) * nudge for p in pts], [p["elo"] for p in pts], [p["se"] for p in pts]
        ax.errorbar(xs, ys, yerr=es, color=color, lw=2, marker=marker, ms=5.5, mec="white", mew=1, capsize=3,
                    elinewidth=1, label=f"Claude {run['model'].capitalize()} + self-written playbook")
        ax.annotate(f"Claude {run['model'].capitalize()}", (xs[-1], ys[-1]),
                    xytext=(8, 8) if k == 0 else (8, -14), textcoords="offset points", fontsize=9, color=TEXT)
    ax.set_xscale("log")
    ax.set_xlim(0.4, x_max)
    ticks = [0.5] + [t for t in (1, 10, 100, 1000, 10000, 100000, 1000000) if t < x_max]
    ax.set_xticks(ticks)
    ax.set_xticklabels(["0"] + [f"{t:,}" for t in ticks[1:]])
    ax.minorticks_off()
    ax.set_xlabel("Self-play games used for learning (log scale)", color=MUTED, fontsize=9)
    ax.set_ylabel("Elo vs reference ladder (random = 0)", color=MUTED, fontsize=9)
    ax.set_title(f"Gungi ({summary['mode']}): playing strength vs self-play experience", loc="left",
                 fontsize=11, color=TEXT)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(GRID)
    ax.tick_params(colors=MUTED, labelsize=8, length=0)
    ax.legend(frameon=False, fontsize=8.5, loc="upper left", labelcolor=TEXT)
    fig.subplots_adjust(right=0.86)
    fig.savefig(path, facecolor="white")
    plt.close(fig)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--az", default=None)
    ap.add_argument("--llm", nargs="*", default=[])
    ap.add_argument("--mode", default="beginner")
    ap.add_argument("--max-plies", type=int, default=200)
    ap.add_argument("--out", default="runs/report")
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    summary = collect(args.az, args.llm, args.mode, args.max_plies)
    with open(os.path.join(args.out, "summary.json"), "w") as f:
        json.dump(summary, f, indent=1)
    chart(summary, os.path.join(args.out, "elo_vs_games.png"))
    for p in summary["az"]:
        print(f"AZ  games {p['games']:7d}  hours {p['hours']:.2f}  Elo {p['elo']:6.0f} +- {p['se']:.0f}")
    for name, run in summary["llm"].items():
        for p in run["points"]:
            print(f"LLM {name} gen {p['gen']} ({p['games']} games)  Elo {p['elo']:6.0f} +- {p['se']:.0f}  "
                  f"[{p['rating_games']} rating games]")
        print(f"    cost so far ${run['total_cost_usd']:.2f} over {run['calls']} calls")


if __name__ == "__main__":
    main()
