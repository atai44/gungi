"""AlphaZero-style learning from self-play (arm 1).

    python -m gungi_lab.az train --run runs/az_beginner --mode beginner --hours 1.5

Each iteration: self-play games with the current network (MCTS, batched across games in Rust),
then gradient steps on a sliding window of recent positions. Everything is resumable: the run
directory holds the latest checkpoint, the replay window and a JSONL log.
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import pickle
import time

import numpy as np
import torch
import torch.nn.functional as F

import gungi_engine as ge

from . import arena
from .net import GungiNet, load, save

MIRROR = None


def mirror_table() -> np.ndarray:
    global MIRROR
    if MIRROR is None:
        MIRROR = np.asarray(ge.mirror_action_table()).astype(np.int64)
    return MIRROR


class Replay:
    """Sliding window of samples: (fen, rep, play_ply, actions, probs, z, q)."""

    def __init__(self, window: int):
        self.window = window
        self.items: list[tuple] = []
        self.total = 0

    def add(self, samples: list[tuple]) -> None:
        self.items.extend(samples)
        self.total += len(samples)
        if len(self.items) > self.window:
            self.items = self.items[-self.window:]

    def batch(self, size: int, max_plies: int, rng: np.random.Generator, q_weight: float):
        idx = rng.integers(0, len(self.items), size=size)
        rows = [self.items[i] for i in idx]
        states = np.zeros((size, ge.STATE_SIZE), dtype=np.float32)
        ge.encode_positions([r[0] for r in rows], [r[1] for r in rows], [r[2] for r in rows], max_plies, states)
        x = torch.from_numpy(states).view(size, ge.N_PLANES, 9, 9)
        flip = rng.random(size) < 0.5
        mirror = mirror_table()
        pi = torch.zeros((size, ge.N_ACTIONS), dtype=torch.float32)
        for b, r in enumerate(rows):
            actions = np.asarray(r[3]).astype(np.int64)
            if flip[b]:
                actions = mirror[actions]
            pi[b, torch.from_numpy(actions)] = torch.from_numpy(np.asarray(r[4]))
        flip_t = torch.from_numpy(flip)
        x = torch.where(flip_t.view(-1, 1, 1, 1), x.flip(3), x)
        z = torch.tensor([(1.0 - q_weight) * r[5] + q_weight * r[6] for r in rows], dtype=torch.float32)
        return x, pi, z


def selfplay(model, args, games: int, seed: int) -> tuple[list[dict], float]:
    pool = ge.Pool(
        args.mode, f"net:0:{args.sims}", f"net:0:{args.sims}", games, min(games, args.parallel),
        max_plies=args.max_plies, selfplay=True, sims_fast=args.sims_fast, p_full=args.p_full,
        temp_plies=args.temp_plies, temperature=1.0, c_puct=args.c_puct,
        dirichlet_alpha=args.dirichlet_alpha, dirichlet_eps=0.25, seed=seed, adjudicate=args.adjudicate,
    )
    t = time.time()
    records = arena.run_pool(pool, {0: model})
    return records, time.time() - t


def train_steps(model, opt, replay: Replay, args, steps: int, rng) -> dict:
    model.train()
    tot = {"loss": 0.0, "policy": 0.0, "value": 0.0}
    for _ in range(steps):
        x, pi, z = replay.batch(args.batch, args.max_plies, rng, args.q_weight)
        logits, v = model(x)
        logp = F.log_softmax(logits, dim=1)
        policy_loss = -(pi * logp).sum(dim=1).mean()
        value_loss = F.mse_loss(v, z)
        loss = policy_loss + args.value_weight * value_loss
        opt.zero_grad(set_to_none=True)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 5.0)
        opt.step()
        tot["loss"] += loss.item()
        tot["policy"] += policy_loss.item()
        tot["value"] += value_loss.item()
    model.eval()
    return {k: v / max(steps, 1) for k, v in tot.items()}


def nearest_rungs(mode: str, max_plies: int, estimate: float, k: int) -> list[str]:
    """The k ladder agents whose ratings are closest to `estimate`, weakest first."""
    ladder = arena.load_ladder(mode, max_plies)
    names = [n for n in arena.ladder_for(mode) if n in ladder]
    near = sorted(names, key=lambda n: abs(ladder[n] - estimate))[:k]
    return sorted(near, key=lambda n: ladder[n])


def evaluate_now(model, args, state: dict, last_elo: float) -> dict:
    rungs = nearest_rungs(args.mode, args.max_plies, last_elo, args.eval_rungs)
    t = time.time()
    res = arena.rate_net(model, args.mode, args.max_plies, args.eval_sims, args.eval_games, rungs,
                         seed=state["iteration"])
    row = {**state, **res, "eval_seconds": round(time.time() - t, 1)}
    with open(os.path.join(args.run, "eval_log.jsonl"), "a") as f:
        f.write(json.dumps(row) + "\n")
    print(f"  eval @ iter {state['iteration']} ({state['games']} games): Elo {res['elo']:.0f} +- {res['se']:.0f} "
          f"({row['eval_seconds']:.0f}s)", flush=True)
    return row


def last_eval_elo(run: str) -> float:
    path = os.path.join(run, "eval_log.jsonl")
    if not os.path.exists(path):
        return 0.0
    rows = [json.loads(line) for line in open(path) if line.strip()]
    return rows[-1]["elo"] if rows else 0.0


def latest_checkpoint(run: str) -> str | None:
    files = sorted(glob.glob(os.path.join(run, "checkpoints", "iter_*.pt")))
    return files[-1] if files else None


def train(args) -> None:
    torch.set_num_threads(args.threads)
    os.makedirs(os.path.join(args.run, "checkpoints"), exist_ok=True)
    log_path = os.path.join(args.run, "train_log.jsonl")
    replay_path = os.path.join(args.run, "replay.pkl")
    state = {"iteration": 0, "games": 0, "samples": 0, "selfplay_seconds": 0.0, "train_seconds": 0.0,
             "wall_seconds": 0.0, "train_steps": 0}
    ckpt_path = latest_checkpoint(args.run)
    replay = Replay(args.window)
    if ckpt_path:
        model, ckpt = load(ckpt_path)
        state.update(ckpt["progress"])
        opt = torch.optim.AdamW(model.parameters(), lr=args.lr, weight_decay=args.weight_decay)
        opt.load_state_dict(ckpt["optimizer"])
        for g in opt.param_groups:
            g["lr"] = args.lr
        if os.path.exists(replay_path):
            with open(replay_path, "rb") as f:
                replay.items = pickle.load(f)[-args.window:]
        print(f"resumed from {ckpt_path}: iteration {state['iteration']}, {state['games']} games, "
              f"{len(replay.items)} samples in window", flush=True)
    else:
        torch.manual_seed(args.seed)
        model = GungiNet(args.channels, args.blocks)
        opt = torch.optim.AdamW(model.parameters(), lr=args.lr, weight_decay=args.weight_decay)
        with open(os.path.join(args.run, "config.json"), "w") as f:
            json.dump(vars(args), f, indent=1)
        save(model, os.path.join(args.run, "checkpoints", "iter_00000.pt"), progress=state,
             optimizer=opt.state_dict())
    model.eval()
    last_elo = last_eval_elo(args.run)
    if args.eval_every > 0 and state["iteration"] == 0 and not os.path.exists(os.path.join(args.run, "eval_log.jsonl")):
        last_elo = evaluate_now(model, args, state, last_elo)["elo"]
    rng = np.random.default_rng(args.seed + state["iteration"])
    deadline = time.time() + args.hours * 3600 if args.hours > 0 else None
    while state["iteration"] < args.iters and (deadline is None or time.time() < deadline):
        t_iter = time.time()
        it = state["iteration"] + 1
        records, sp_seconds = selfplay(model, args, args.games_per_iter, seed=args.seed * 1_000_003 + it)
        samples = [s for r in records for s in r["samples"]]
        replay.add(samples)
        decisive = sum(1 for r in records if r["winner"] is not None)
        reasons: dict[str, int] = {}
        for r in records:
            reasons[r["reason"]] = reasons.get(r["reason"], 0) + 1
        white = sum(1 for r in records if r["winner"] == "white")
        t = time.time()
        # Steps scale with the amount of new data: each new sample is seen `epochs` times on average.
        steps = max(1, int(len(samples) * args.epochs / args.batch))
        if len(replay.items) >= args.min_samples:
            losses = train_steps(model, opt, replay, args, steps, rng)
        else:
            steps, losses = 0, {}
        tr_seconds = time.time() - t
        state["iteration"] = it
        state["games"] += len(records)
        state["samples"] += len(samples)
        state["selfplay_seconds"] += sp_seconds
        state["train_seconds"] += tr_seconds
        state["train_steps"] += steps
        state["wall_seconds"] += time.time() - t_iter
        row = {
            **state,
            "iter_games": len(records),
            "iter_samples": len(samples),
            "decisive": decisive / max(len(records), 1),
            "white_wins": white / max(len(records), 1),
            "avg_plies": float(np.mean([r["plies"] for r in records])),
            "reasons": reasons,
            "sp_seconds": round(sp_seconds, 1),
            "tr_seconds": round(tr_seconds, 1),
            **{k: round(v, 4) for k, v in losses.items()},
        }
        with open(log_path, "a") as f:
            f.write(json.dumps(row) + "\n")
        print(
            f"iter {it:4d}  games {state['games']:6d}  samples {state['samples']:7d}  "
            f"decisive {row['decisive']:.2f}  plies {row['avg_plies']:.0f}  "
            f"loss {losses.get('loss', float('nan')):.3f} (p {losses.get('policy', float('nan')):.3f} "
            f"v {losses.get('value', float('nan')):.3f})  sp {sp_seconds:.0f}s tr {tr_seconds:.0f}s",
            flush=True,
        )
        if it % args.checkpoint_every == 0:
            save(model, os.path.join(args.run, "checkpoints", f"iter_{it:05d}.pt"), progress=state,
                 optimizer=opt.state_dict())
            with open(replay_path + ".tmp", "wb") as f:
                pickle.dump(replay.items, f, protocol=pickle.HIGHEST_PROTOCOL)
            os.replace(replay_path + ".tmp", replay_path)
        if args.eval_every > 0 and it % args.eval_every == 0:
            last_elo = evaluate_now(model, args, state, last_elo)["elo"]
    print("done", flush=True)


def evaluate(args) -> None:
    """Rates checkpoints of a run against the ladder; appends to <run>/eval_log.jsonl."""
    torch.set_num_threads(args.threads)
    out_path = os.path.join(args.run, "eval_log.jsonl")
    done = set()
    if os.path.exists(out_path):
        with open(out_path) as f:
            done = {(json.loads(line)["iteration"], json.loads(line)["sims"]) for line in f if line.strip()}
    files = sorted(glob.glob(os.path.join(args.run, "checkpoints", "iter_*.pt")))
    if args.only:
        files = [f for f in files if any(f.endswith(f"iter_{int(i):05d}.pt") for i in args.only.split(","))]
    elif args.every > 1:
        files = [f for k, f in enumerate(files) if k % args.every == 0 or k == len(files) - 1]
    with open(os.path.join(args.run, "config.json")) as f:
        cfg = json.load(f)
    rungs = args.rungs.split(",") if args.rungs else None
    for path in files:
        model, ckpt = load(path)
        prog = ckpt["progress"]
        if (prog["iteration"], args.sims) in done:
            continue
        print(f"{os.path.basename(path)}: {prog['games']} games", flush=True)
        t = time.time()
        res = arena.rate_net(model, cfg["mode"], cfg["max_plies"], args.sims, args.games, rungs, seed=prog["iteration"])
        row = {**prog, **res, "eval_seconds": round(time.time() - t, 1)}
        with open(out_path, "a") as f:
            f.write(json.dumps(row) + "\n")
        print(f"  -> Elo {res['elo']:.0f} +- {res['se']:.0f}", flush=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    t = sub.add_parser("train")
    t.add_argument("--run", required=True)
    t.add_argument("--mode", default="beginner")
    t.add_argument("--max-plies", type=int, default=200)
    t.add_argument("--iters", type=int, default=100000)
    t.add_argument("--hours", type=float, default=0.0, help="stop after this much wall time (0 = no limit)")
    t.add_argument("--games-per-iter", type=int, default=128)
    t.add_argument("--parallel", type=int, default=128)
    t.add_argument("--sims", type=int, default=128, help="simulations for full (recorded) moves")
    t.add_argument("--sims-fast", type=int, default=24, help="simulations for fast (unrecorded) moves")
    t.add_argument("--p-full", type=float, default=0.25)
    t.add_argument("--temp-plies", type=int, default=30)
    t.add_argument("--c-puct", type=float, default=1.5)
    t.add_argument("--dirichlet-alpha", type=float, default=0.15)
    t.add_argument("--channels", type=int, default=48)
    t.add_argument("--blocks", type=int, default=5)
    t.add_argument("--batch", type=int, default=256)
    t.add_argument("--epochs", type=float, default=2.0, help="average times each new sample is trained on")
    t.add_argument("--window", type=int, default=150000)
    t.add_argument("--min-samples", type=int, default=2000)
    t.add_argument("--lr", type=float, default=2e-3)
    t.add_argument("--weight-decay", type=float, default=1e-4)
    t.add_argument("--value-weight", type=float, default=1.0)
    t.add_argument("--q-weight", type=float, default=0.0, help="blend search value into the value target")
    t.add_argument("--adjudicate", action="store_true",
                   help="score move-limit and repetition draws in self-play by piece balance (up to +-0.5) instead of 0")
    t.add_argument("--checkpoint-every", type=int, default=5)
    t.add_argument("--eval-every", type=int, default=0, help="rate against the ladder every k iterations (0 = never)")
    t.add_argument("--eval-games", type=int, default=16, help="games per ladder rung")
    t.add_argument("--eval-rungs", type=int, default=4, help="number of ladder rungs nearest the last estimate")
    t.add_argument("--eval-sims", type=int, default=128)
    t.add_argument("--threads", type=int, default=4)
    t.add_argument("--seed", type=int, default=1)
    e = sub.add_parser("eval")
    e.add_argument("--run", required=True)
    e.add_argument("--sims", type=int, default=128)
    e.add_argument("--games", type=int, default=16, help="games per ladder rung")
    e.add_argument("--rungs", default="", help="comma-separated subset of the ladder")
    e.add_argument("--every", type=int, default=1, help="evaluate every k-th checkpoint")
    e.add_argument("--only", default="", help="comma-separated iteration numbers")
    e.add_argument("--threads", type=int, default=4)
    args = ap.parse_args()
    if args.cmd == "train":
        train(args)
    else:
        evaluate(args)


if __name__ == "__main__":
    main()
