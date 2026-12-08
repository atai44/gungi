"""Learning curves of playbook runs against the ladder.

    python -m gungi_lab.llm.learncurve runs/learn_opus_adv runs/learn_fable_adv --out runs/report/learning_curves.png
"""
from __future__ import annotations

import argparse
import glob
import json
import os

from .. import arena, elo

COLORS = ["#257de0", "#f47230"]
TEXT, MUTED, GRID = "#191919", "#666666", "#e6e6e6"


def score(rec: dict) -> float:
    me = "white" if not rec["white"].startswith("ab") else "black"
    return 0.5 if rec["winner"] is None else float(rec["winner"] == me)


def curve(run: str, ladder: dict[str, float], quick: int = 5) -> list[dict]:
    pts = []
    for g in sorted(glob.glob(os.path.join(run, "games", "gen_*"))):
        recs = [json.load(open(p)) for p in glob.glob(os.path.join(g, "*.json")) if not p.endswith(".partial.json")]
        if len(recs) < 6:
            continue
        res = [(r["black"] if not r["white"].startswith("ab") else r["white"], score(r)) for r in recs]
        e, se = elo.rate_one(res, ladder)
        fast = [r for r in recs if score(r) == 1.0 and r["play_plies"] <= quick]
        rest = [(r["black"] if not r["white"].startswith("ab") else r["white"], score(r)) for r in recs if r not in fast]
        e2, se2 = elo.rate_one(rest, ladder)
        pts.append({"gen": int(g[-3:]), "games": len(recs), "points": sum(s for _, s in res), "elo": e, "se": se,
                    "quick_wins": len(fast), "elo_without_quick_wins": e2, "se_without_quick_wins": se2})
    return pts


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("runs", nargs="+")
    ap.add_argument("--out", default="runs/report/learning_curves.png")
    args = ap.parse_args()
    ladder = arena.load_ladder("advanced", 200)
    data = {}
    for run in args.runs:
        with open(os.path.join(run, "config.json")) as f:
            player = json.load(f)["player"]
        data[player] = curve(run, ladder)
        for p in data[player]:
            print(f"{player:<14} gen {p['gen']}: {p['points']}/{p['games']}  Elo {p['elo']:.0f} +- {p['se']:.0f}   "
                  f"without {p['quick_wins']} quick wins: {p['elo_without_quick_wins']:.0f} +- {p['se_without_quick_wins']:.0f}")
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(8.5, 5), dpi=160)
    for name in ("ab:2", "ab:3", "ab:4"):
        ax.axhline(ladder[name], color=GRID, lw=1, zorder=0)
        ax.text(1.01, ladder[name], name, transform=ax.get_yaxis_transform(), va="center", fontsize=8, color=MUTED)
    for k, (player, pts) in enumerate(data.items()):
        c = COLORS[k % len(COLORS)]
        xs = [p["gen"] + (k - 0.5) * 0.08 for p in pts]
        ax.errorbar(xs, [p["elo"] for p in pts], yerr=[p["se"] for p in pts], color=c, lw=2, marker="o", ms=6,
                    mec="white", mew=1.2, capsize=3, elinewidth=1, label=f"Claude {player.split(':')[0].capitalize()}")
        ax.plot(xs, [p["elo_without_quick_wins"] for p in pts], color=c, lw=1.2, ls="--", alpha=0.8)
        last = pts[-1]
        ax.annotate(f"{player.split(':')[0].capitalize()}", (xs[-1], last["elo"]), xytext=(8, 0),
                    textcoords="offset points", va="center", fontsize=9, color=TEXT)
    ax.set_xticks(sorted({p["gen"] for pts in data.values() for p in pts}))
    ax.set_xlabel("Playbook generation (0 = no playbook; 12-18 games per point)", color=MUTED, fontsize=9)
    ax.set_ylabel("Elo vs alpha-beta ladder (Advanced rules)", color=MUTED, fontsize=9)
    ax.set_title("Learning from losses: rating by playbook generation", loc="left", fontsize=11, color=TEXT, pad=20)
    ax.text(0, 1.02, "Solid: all games. Dashed: excluding wins within 5 moves of the draft (exploits of the engine's setup).",
            transform=ax.transAxes, fontsize=8, color=MUTED)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(GRID)
    ax.tick_params(colors=MUTED, labelsize=8, length=0)
    ax.legend(frameon=False, fontsize=8.5, loc="lower right", labelcolor=TEXT)
    fig.subplots_adjust(right=0.9)
    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    fig.savefig(args.out, facecolor="white")
    with open(os.path.splitext(args.out)[0] + ".json", "w") as f:
        json.dump(data, f, indent=1)


if __name__ == "__main__":
    main()
