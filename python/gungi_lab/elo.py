"""Elo ratings from game results (Bradley-Terry maximum likelihood, draws count as half)."""
from __future__ import annotations

import math
from collections import defaultdict
from typing import Iterable

Result = tuple[str, str, float]  # (player_a, player_b, score of a in {0, 0.5, 1})


def expected(ra: float, rb: float) -> float:
    return 1.0 / (1.0 + 10.0 ** ((rb - ra) / 400.0))


def fit(
    results: Iterable[Result],
    fixed: dict[str, float] | None = None,
    prior_games: float = 1.0,
    iters: int = 2000,
) -> dict[str, float]:
    """Fits ratings for every player in `results`.

    Players in `fixed` keep their rating. `prior_games` virtual drawn games are added to every
    pairing that was played, which keeps ratings finite when one side wins everything.
    If nothing is fixed, the mean rating is 0.
    """
    fixed = dict(fixed or {})
    wins: dict[tuple[str, str], float] = defaultdict(float)  # score of first vs second
    games: dict[tuple[str, str], float] = defaultdict(float)
    players: set[str] = set(fixed)
    for a, b, s in results:
        key, score = ((a, b), s) if a <= b else ((b, a), 1.0 - s)
        wins[key] += score
        games[key] += 1.0
        players.update((a, b))
    for key in games:
        wins[key] += prior_games / 2.0
        games[key] += prior_games
    rating = {p: fixed.get(p, 0.0) for p in players}
    free = [p for p in players if p not in fixed]
    if not free:
        return rating
    k = math.log(10.0) / 400.0
    for _ in range(iters):
        grad = dict.fromkeys(free, 0.0)
        hess = dict.fromkeys(free, 0.0)
        for (a, b), n in games.items():
            e = expected(rating[a], rating[b])
            g = k * (wins[(a, b)] - n * e)
            h = k * k * n * e * (1.0 - e)
            if a in grad:
                grad[a] += g
                hess[a] += h
            if b in grad:
                grad[b] -= g
                hess[b] += h
        step = 0.0
        for p in free:
            if hess[p] > 0:
                d = max(-100.0, min(100.0, grad[p] / hess[p]))
                rating[p] += d
                step = max(step, abs(d))
        if not fixed:
            mean = sum(rating.values()) / len(rating)
            for p in rating:
                rating[p] -= mean
        if step < 1e-4:
            break
    return rating


def rate_one(
    results: Iterable[tuple[str, float]],
    ladder: dict[str, float],
    prior_games: float = 1.0,
) -> tuple[float, float]:
    """Rating of a single player from (opponent, score) results against a fixed ladder.

    Returns (rating, standard error). The standard error comes from the curvature of the
    likelihood, so it is only a rough guide with few games.
    """
    rs = [("__x__", opp, s) for opp, s in results]
    rating = fit(rs, fixed=ladder, prior_games=prior_games)["__x__"]
    k = math.log(10.0) / 400.0
    info = 0.0
    for opp, _ in results:
        e = expected(rating, ladder[opp])
        info += k * k * e * (1.0 - e)
    se = 1.0 / math.sqrt(info) if info > 0 else float("inf")
    return rating, se
