"""Matches and ratings against the built-in ladder of reference agents.

The ladder is the common yardstick for both learners: every agent (network checkpoint or LLM
playbook generation) is rated by playing the same fixed opponents.

    python -m gungi_lab.arena calibrate --mode beginner --games 60
"""
from __future__ import annotations

import argparse
import itertools
import json
import os
import time

import numpy as np
import torch

import gungi_engine as ge

from . import elo

# From weakest to strongest. "ab:<depth>:<eps>" is alpha-beta over a material evaluation that
# plays a uniformly random move with probability eps.
LADDER = ["random", "ab:1", "ab:2:0.75", "ab:2:0.5", "ab:2:0.25", "ab:2", "ab:3:0.6", "ab:3:0.3", "ab:3:0.15", "ab:3", "ab:4"]
# Depth-4 search is slow, so its pairings get fewer games.
SLOW_PREFIXES = ("ab:4", "ab:5")


def is_slow(agent: str) -> bool:
    return agent.startswith(SLOW_PREFIXES)


# Rungs used for the full (Advanced) game.
LADDER_ADVANCED = ["random", "ab:1", "ab:2:0.5", "ab:2", "ab:3:0.3", "ab:3", "ab:4:0.3", "ab:4"]


def ladder_for(mode: str) -> list[str]:
    return LADDER_ADVANCED if mode in ("advanced", "intermediate") else LADDER

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.normpath(os.path.join(HERE, "..", "..", "data"))


def ladder_path(mode: str, max_plies: int) -> str:
    return os.path.join(DATA, f"ladder_{mode}_{max_plies}.json")


def load_ladder(mode: str, max_plies: int) -> dict[str, float]:
    with open(ladder_path(mode, max_plies)) as f:
        return json.load(f)["ratings"]


def calibrate(mode: str, max_plies: int, games: int, games_slow: int, seed: int = 0, span: int = 3,
              agents: list[str] | None = None) -> dict:
    """Round-robin between ladder agents up to `span` rungs apart; fits Elo with random = 0.

    Resumable: pairings already stored in the ladder file are not replayed.
    """
    path = ladder_path(mode, max_plies)
    pairs: dict[str, dict] = {}
    if os.path.exists(path):
        with open(path) as f:
            pairs = {f"{r['stronger']}|{r['weaker']}": r for r in json.load(f)["pairs"]}
    os.makedirs(DATA, exist_ok=True)

    def write() -> dict:
        results: list[elo.Result] = []
        for r in pairs.values():
            results += [(r["stronger"], r["weaker"], s) for s in r["scores"]]
        ratings = elo.fit(results, fixed={"random": 0.0})
        out = {"mode": mode, "max_plies": max_plies, "ratings": ratings, "pairs": list(pairs.values())}
        with open(path + ".tmp", "w") as f:
            json.dump(out, f, indent=1)
        os.replace(path + ".tmp", path)
        return out

    names = agents or ladder_for(mode)
    todo = [(i, j) for i, j in itertools.combinations(range(len(names)), 2) if j - i <= span]
    # Fast pairings first so a usable ladder exists early.
    todo.sort(key=lambda ij: (is_slow(names[ij[0]]) or is_slow(names[ij[1]]), ij))
    out = write() if pairs else {}
    for i, j in todo:
        a, b = names[i], names[j]
        if f"{b}|{a}" in pairs:
            continue
        n = games_slow if (is_slow(a) or is_slow(b)) else games
        if n <= 0:
            continue
        t = time.time()
        recs = ge.play_builtin_match(b, a, n, mode, max_plies, seed + 1000 * i + j)
        scores = [r["score_a"] for r in recs]
        row = {
            "stronger": b, "weaker": a, "games": n, "score": sum(scores),
            "draws": sum(1 for s in scores if s == 0.5),
            "avg_plies": float(np.mean([r["plies"] for r in recs])),
            "seconds": round(time.time() - t, 1), "scores": scores,
        }
        pairs[f"{b}|{a}"] = row
        print(f"{b:>10} vs {a:<10} {row['score']:5.1f}/{n}  draws {row['draws']:3d}  "
              f"plies {row['avg_plies']:.0f}  {row['seconds']}s", flush=True)
        out = write()
    for name in names:
        if name in out.get("ratings", {}):
            print(f"  {name:<10} {out['ratings'][name]:7.0f}")
    return out


@torch.inference_mode()
def run_pool(pool, models: dict[int, torch.nn.Module], on_record=None) -> list[dict]:
    """Drives a `gungi_engine.Pool` to completion, evaluating leaves with `models[id]`."""
    states = np.zeros((pool.parallel, ge.STATE_SIZE), dtype=np.float32)
    records: list[dict] = []
    for m in models.values():
        m.eval()
    while True:
        n, ids = pool.collect(states)
        if n == 0:
            break
        x = torch.from_numpy(states[:n])
        if len(models) == 1:
            logits, values = next(iter(models.values()))(x)
        else:
            ids_t = torch.tensor(ids)
            logits = torch.empty((n, ge.N_ACTIONS), dtype=torch.float32)
            values = torch.empty((n,), dtype=torch.float32)
            for mid, model in models.items():
                sel = (ids_t == mid).nonzero(as_tuple=True)[0]
                if len(sel):
                    lg, v = model(x[sel])
                    logits[sel] = lg
                    values[sel] = v
        pool.feed(np.ascontiguousarray(logits.numpy()), np.ascontiguousarray(values.numpy()))
        for rec in pool.take_finished():
            records.append(rec)
            if on_record:
                on_record(rec)
    for rec in pool.take_finished():
        records.append(rec)
        if on_record:
            on_record(rec)
    return records


def net_vs_agent(model, opponent: str, games: int, sims: int, mode: str, max_plies: int, seed: int = 0,
                 temp_plies: int = 6) -> list[dict]:
    """The network (player A, MCTS with `sims` simulations) against a built-in agent."""
    pool = ge.Pool(
        mode, f"net:0:{sims}", opponent, games, min(games, 64), max_plies=max_plies, selfplay=False,
        temp_plies=temp_plies, temperature=1.0, seed=seed,
    )
    return run_pool(pool, {0: model})


def rate_net(model, mode: str, max_plies: int, sims: int, games_per_rung: int, rungs: list[str] | None = None,
             seed: int = 0, verbose: bool = True) -> dict:
    """Rates a network against the calibrated ladder. Returns rating, standard error and raw scores."""
    ladder = load_ladder(mode, max_plies)
    rungs = rungs or ladder_for(mode)
    results: list[tuple[str, float]] = []
    detail = {}
    for k, opp in enumerate(rungs):
        t = time.time()
        recs = net_vs_agent(model, opp, games_per_rung, sims, mode, max_plies, seed + 97 * k)
        score = sum(r["score_a"] for r in recs)
        detail[opp] = {"score": score, "games": len(recs), "draws": sum(1 for r in recs if r["score_a"] == 0.5)}
        results += [(opp, r["score_a"]) for r in recs]
        if verbose:
            print(f"    vs {opp:<10} {score:5.1f}/{len(recs)}  ({time.time() - t:.0f}s)", flush=True)
    rating, se = elo.rate_one(results, ladder)
    return {"elo": rating, "se": se, "detail": detail, "sims": sims}


def main() -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("calibrate", help="round-robin between ladder agents and fit their Elo")
    c.add_argument("--mode", default="beginner")
    c.add_argument("--max-plies", type=int, default=200)
    c.add_argument("--games", type=int, default=60)
    c.add_argument("--games-slow", type=int, default=24)
    c.add_argument("--seed", type=int, default=0)
    c.add_argument("--span", type=int, default=3, help="pair agents up to this many rungs apart")
    c.add_argument("--agents", default="", help="comma-separated ladder (default depends on the mode)")
    args = ap.parse_args()
    if args.cmd == "calibrate":
        calibrate(args.mode, args.max_plies, args.games, args.games_slow, args.seed, args.span,
                  args.agents.split(",") if args.agents else None)


if __name__ == "__main__":
    main()
