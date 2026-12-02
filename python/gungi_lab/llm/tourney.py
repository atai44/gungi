"""Analysis of head-to-head tournaments between model settings.

    python -m gungi_lab.llm.tourney status runs/adv_h2h_*
    python -m gungi_lab.llm.tourney elo runs/adv_h2h_*
    python -m gungi_lab.llm.tourney grade runs/adv_h2h_*          # engine-grade every play-phase move
    python -m gungi_lab.llm.tourney regret runs/adv_h2h_*         # does regret predict results?
"""
from __future__ import annotations

import argparse
import glob
import json
import math
import os
import random
from multiprocessing import Pool

import gungi_engine as ge

from .. import elo
from .bench import BLUNDER, DEPTH, utility
from .probe import material_balance


def h2h_rows(runs: list[str]) -> list[dict]:
    rows = []
    for run in runs:
        path = os.path.join(run, "h2h.jsonl")
        if os.path.exists(path):
            with open(path) as f:
                rows += [dict(json.loads(line), run=run) for line in f if line.strip()]
    return rows


def status(args) -> None:
    for run in args.runs:
        rows = h2h_rows([run])
        partial = []
        for p in glob.glob(os.path.join(run, "games", "*.partial.json")):
            with open(p) as f:
                partial.append(len(json.load(f)))
        cost = 0.0
        ledger = os.path.join(run, "ledger.jsonl")
        if os.path.exists(ledger):
            with open(ledger) as f:
                cost = sum(json.loads(line).get("cost_usd", 0.0) for line in f if line.strip())
        if rows:
            a, b = rows[0]["a"], rows[0]["b"]
            w = sum(1 for r in rows if r["score_a"] == 1.0)
            l = sum(1 for r in rows if r["score_a"] == 0.0)
            head = f"{a} vs {b}: +{w} -{l} ={len(rows) - w - l}"
        else:
            head = "no finished games"
        print(f"{run}: {head}; in progress at moves {sorted(partial)}; ${cost:.2f}")


def fit_elo(rows: list[dict]) -> dict[str, float]:
    return elo.fit([(r["a"], r["b"], r["score_a"]) for r in rows], prior_games=1.0)


def elo_cmd(args) -> None:
    rows = h2h_rows(args.runs)
    players = sorted({r["a"] for r in rows} | {r["b"] for r in rows})
    print(f"{len(rows)} games")
    pairs: dict[tuple[str, str], list[float]] = {}
    for r in rows:
        pairs.setdefault((r["a"], r["b"]), []).append(r["score_a"])
    for (a, b), sc in pairs.items():
        w, l = sum(1 for s in sc if s == 1.0), sum(1 for s in sc if s == 0.0)
        print(f"  {a:<16} vs {b:<16} +{w} -{l} ={len(sc) - w - l}   ({sum(sc)}/{len(sc)})")
    white = sum(1 for r in rows if (r["score_a"] == 1.0) == r["a_white"] and r["score_a"] != 0.5)
    decisive = sum(1 for r in rows if r["score_a"] != 0.5)
    print(f"  first player (White) won {white} of {decisive} decisive games; draws {len(rows) - decisive}")
    ratings = fit_elo(rows)
    # Bootstrap over games for standard errors.
    rng = random.Random(0)
    boots: dict[str, list[float]] = {p: [] for p in players}
    for _ in range(300):
        sample = [rows[rng.randrange(len(rows))] for _ in rows]
        r = fit_elo(sample)
        for p in players:
            if p in r:
                boots[p].append(r[p])
    out = {}
    print("Elo (mean of the field = 0):")
    for p in sorted(players, key=lambda x: -ratings[x]):
        b = boots[p]
        m = sum(b) / len(b)
        se = math.sqrt(sum((x - m) ** 2 for x in b) / (len(b) - 1))
        out[p] = {"elo": ratings[p], "se": se}
        print(f"  {p:<16} {ratings[p]:+6.0f} +- {se:.0f}")
    os.makedirs(args.out, exist_ok=True)
    with open(os.path.join(args.out, "elo.json"), "w") as f:
        json.dump({"ratings": out, "games": len(rows),
                   "pairs": {f"{a}|{b}": sc for (a, b), sc in pairs.items()}}, f, indent=1)


def grade_game(path: str) -> list[dict]:
    """Regret of every play-phase move of one finished game (depth-3 search with captures resolved)."""
    with open(path) as f:
        rec = json.load(f)
    game = ge.Game(rec["mode"], rec["max_plies"])
    out = []
    for i, e in enumerate(rec["moves"]):
        if game.phase == "play":
            scores = {m: utility(s) for m, s in game.analyze(DEPTH)}
            best = max(scores.values())
            vals = sorted(best - v for v in scores.values())
            # Second opinion: plain material, relative to the material balance before the move.
            cur = material_balance(game)
            gains = {m: (max(-15.0, min(15.0, s - cur)) if abs(s) < 1000 else math.copysign(15.0, s))
                     for m, s in game.analyze(DEPTH, True, True)}
            best_gain = max(gains.values())
            out.append({
                "game": os.path.basename(path), "run": os.path.dirname(os.path.dirname(path)), "ply": i,
                "color": e["color"], "player": rec[e["color"]], "regret": best - scores[e["move"]],
                "n_moves": len(scores), "random_regret": sum(vals) / len(vals), "best": best,
                "best_gain": best_gain, "gain": gains[e["move"]], "move": e["move"],
                "attacked": game.marshal_attacked(e["color"]), "fault": bool(e.get("fault")),
            })
        game.play(e["move"])
    return out


def grade(args) -> None:
    os.makedirs(args.out, exist_ok=True)
    out_path = os.path.join(args.out, "graded.jsonl")
    done = set()
    if os.path.exists(out_path):
        with open(out_path) as f:
            done = {(json.loads(line)["run"], json.loads(line)["game"]) for line in f if line.strip()}
    paths = []
    for run in args.runs:
        for p in sorted(glob.glob(os.path.join(run, "games", "h2h_*.json"))):
            if not p.endswith(".partial.json") and (run, os.path.basename(p)) not in done:
                paths.append(p)
    print(f"grading {len(paths)} games", flush=True)
    with Pool(args.workers) as pool:
        for rows in pool.imap_unordered(grade_game, paths):
            with open(out_path, "a") as f:
                for r in rows:
                    f.write(json.dumps(r) + "\n")
            if rows:
                print(f"  {rows[0]['run']}/{rows[0]['game']}: {len(rows)} moves", flush=True)


def regret(args) -> None:
    """Per-player move quality in the games, and whether the better-graded side won."""
    with open(os.path.join(args.out, "graded.jsonl")) as f:
        moves = [json.loads(line) for line in f if line.strip()]
    results = {(r["run"], f"h2h_{r['game']:03d}.json"): r for r in h2h_rows(args.runs)}
    by_game: dict[tuple[str, str], list[dict]] = {}
    for m in moves:
        m["mat_regret"] = m["best_gain"] - m["gain"]
        by_game.setdefault((m["run"], m["game"]), []).append(m)
    # A check given by X shows up as X's opponent facing an attacked marshal on its next move.
    checks: dict[str, int] = {}
    for ms in by_game.values():
        names = sorted({m["player"] for m in ms})
        for m in ms:
            if m["attacked"]:
                for other in names:
                    if other != m["player"]:
                        checks[other] = checks.get(other, 0) + 1
    players = sorted({m["player"] for m in moves})
    print(f"{'player':<16} {'games':>5} {'moves':>6} {'regret':>7} {'+-se':>5} {'material':>9} {'+-se':>5} "
          f"{'dropped':>8} {'missed':>7} {'checks/100':>10} {'forced wins taken':>18}")
    summary = {}

    def mean_se(values: list[float]) -> tuple[float, float]:
        m = sum(values) / len(values)
        return m, math.sqrt(sum((v - m) ** 2 for v in values) / (len(values) - 1) / len(values))

    for p in players:
        mine = [m for m in moves if m["player"] == p]
        games = {}
        for m in mine:
            games.setdefault((m["run"], m["game"]), []).append(m)
        reg, reg_se = mean_se([sum(x["regret"] for x in g) / len(g) for g in games.values()])
        mat, mat_se = mean_se([sum(x["mat_regret"] for x in g) / len(g) for g in games.values()])
        bad = [m for m in mine if m["mat_regret"] >= BLUNDER]
        # Positions where the search sees a forced win within its horizon (marshal capture in <= 3 plies).
        wins = [m for m in mine if m["best_gain"] >= 15]
        summary[p] = {
            "games": len(games), "moves": len(mine), "regret": reg, "regret_se": reg_se,
            "material_regret": mat, "material_regret_se": mat_se,
            "dropped": sum(1 for m in bad if m["gain"] <= -1.5) / len(mine),
            "missed_win": sum(1 for m in bad if m["gain"] > -1.5) / len(mine),
            "checks_per_100": 100 * checks.get(p, 0) / len(mine),
            "forced_wins_available": len(wins), "forced_wins_taken": sum(1 for m in wins if m["gain"] >= 15),
        }
        s = summary[p]
        print(f"{p:<16} {s['games']:>5} {s['moves']:>6} {reg:>7.2f} {reg_se:>5.2f} {mat:>9.2f} {mat_se:>5.2f} "
              f"{100 * s['dropped']:>7.1f}% {100 * s['missed_win']:>6.1f}% {s['checks_per_100']:>10.1f} "
              f"{s['forced_wins_taken']:>8}/{s['forced_wins_available']:<9}")
    out = {"players": summary}
    for key, label in (("regret", "full grader"), ("mat_regret", "material grader")):
        pts = []
        for (run, game), r in results.items():
            ms = by_game.get((run, game), [])
            a = [m[key] for m in ms if m["player"] == r["a"]]
            b = [m[key] for m in ms if m["player"] == r["b"]]
            if a and b:
                pts.append((sum(b) / len(b) - sum(a) / len(a), r["score_a"]))  # positive = A played better
        if len(pts) < 3:
            continue
        decisive = [(d, s) for d, s in pts if s != 0.5]
        agree = sum(1 for d, s in decisive if (d > 0) == (s == 1.0))
        xs, ys = [d for d, _ in pts], [s for _, s in pts]
        mx, my = sum(xs) / len(xs), sum(ys) / len(ys)
        sxx, syy = sum((x - mx) ** 2 for x in xs), sum((y - my) ** 2 for y in ys)
        corr = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / math.sqrt(sxx * syy) if sxx and syy else 0.0
        print(f"{label}: the side with the lower mean regret won {agree} of {len(decisive)} decisive games; "
              f"correlation with the score = {corr:.2f} over {len(pts)} games")
        out[f"per_game_{key}"] = {"agree": agree, "decisive": len(decisive), "corr": corr, "games": len(pts)}
    with open(os.path.join(args.out, "regret.json"), "w") as f:
        json.dump(out, f, indent=1)


def main() -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("status", "elo", "grade", "regret"):
        p = sub.add_parser(name)
        p.add_argument("runs", nargs="+")
        p.add_argument("--out", default="runs/adv_tourney")
        p.add_argument("--workers", type=int, default=4)
    args = ap.parse_args()
    {"status": status, "elo": elo_cmd, "grade": grade, "regret": regret}[args.cmd](args)


if __name__ == "__main__":
    main()
