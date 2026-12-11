"""Exports every finished game in runs/ for the browser game viewer (viewer/).

    python -m gungi_lab.viewer_export --out viewer/games.json

Each record: id, group, title, white, black, winner, reason, mode, max_plies, init (starting
position string), fen (final position, for checking the replay), moves [[colour, move, plan,
phase]]. Duplicate games (the same moves copied into two run folders) are written once.
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import re

import gungi_engine as ge

MODEL_NAMES = {"haiku": "Haiku", "sonnet": "Sonnet", "opus": "Opus", "fable": "Fable"}


def player_name(spec: str, run_model: str | None = None) -> str:
    if spec == "llm":
        spec = run_model or "llm"
    if spec == "random":
        return "Random mover"
    m = re.fullmatch(r"(abs?):(\d)(?::([\d.]+))?", spec)
    if m:
        kind, depth, eps = m.groups()
        name = f"Alpha-beta depth {depth}"
        if eps:
            name += f", {round(float(eps) * 100)}% random moves"
        if kind == "abs":
            name += " (solid draft)"
        return name
    if ":" in spec:
        model, effort = spec.split(":", 1)
        return f"{MODEL_NAMES.get(model, model)} ({effort} effort)"
    return MODEL_NAMES.get(spec, spec)


def group_of(path: str) -> tuple[str, int]:
    """A readable match name for a game file, and a sort key for the group list."""
    parts = path.split(os.sep)
    run, name = parts[1], parts[-1]
    gen = re.search(r"gen_(\d{3})", path)
    g = int(gen.group(1)) if gen else None
    table = {
        "adv_h2h_haiku_sonnet": ("Tournament: Haiku vs Sonnet", 10),
        "adv_h2h_haiku_opus": ("Tournament: Haiku vs Opus", 11),
        "adv_h2h_sonnet_opus": ("Tournament: Sonnet vs Opus", 12),
        "adv_h2h_opus_fable": ("Opus vs Fable", 13),
        "adv_ladder_haiku_medium": ("Haiku vs alpha-beta", 20),
        "adv_ladder_sonnet_medium": ("Sonnet vs alpha-beta", 21),
        "adv_ladder_opus_medium": ("Opus vs alpha-beta", 22),
        "adv_ladder_opus_high": ("Opus (high effort) vs alpha-beta", 23),
        "h2h_haiku_medium_vs_low": ("Beginner: Haiku medium vs Haiku low", 60),
    }
    if run in table:
        return table[run]
    if run == "learn_opus_adv":
        if "olddraft" in path:
            return ("Opus learning: playbook gen 3 vs old-draft agents", 30.035)
        opp = "solid-draft" if (g or 0) >= 3 else "old-draft"
        return (f"Opus learning: playbook gen {g} vs {opp} agents", 30 + (g or 0) * 0.01)
    if run == "learn_fable_adv":
        return (f"Fable learning: playbook gen {g} vs old-draft agents", 40 + (g or 0) * 0.01)
    m = re.fullmatch(r"rerate_(opus|fable)_gen(\d)", run)
    if m:
        model, gg = m.groups()
        return (f"{MODEL_NAMES[model]} playbook gen {gg} vs solid-draft agents", 50 + int(gg) * 0.01 + (model == "fable"))
    m = re.fullmatch(r"llm_(\w+?)_(medium_)?beginner", run)
    if m:
        model = MODEL_NAMES[m.group(1)]
        effort = "medium" if m.group(2) else "low"
        kind = "self-play" if "selfplay" in name else "vs alpha-beta"
        return (f"Beginner: {model} ({effort}) playbook gen {g}, {kind}", 70 + (g or 0) * 0.01)
    return (run, 99)


def run_model(path: str) -> str | None:
    cfg = os.path.join(path.split(os.sep)[0], path.split(os.sep)[1], "config.json")
    if os.path.exists(cfg):
        with open(cfg) as f:
            c = json.load(f)
        model = c.get("player") or (f"{c['model']}:{c.get('effort') or 'low'}" if "model" in c else None)
        return model
    return None


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="viewer/games.json")
    args = ap.parse_args()
    records = []
    seen = set()
    for path in sorted(glob.glob(os.path.join("runs", "**", "*.json"), recursive=True)):
        if path.endswith(".partial.json"):
            continue
        try:
            with open(path) as f:
                r = json.load(f)
        except (OSError, ValueError):
            continue
        if not isinstance(r, dict) or "winner" not in r or not isinstance(r.get("moves"), list) or not r["moves"]:
            continue
        if not isinstance(r["moves"][0], dict):
            continue
        key = tuple(e["move"] for e in r["moves"])
        if key in seen:
            continue
        seen.add(key)
        group, order = group_of(path)
        rm = run_model(path)
        init = ge.Game(r["mode"], r["max_plies"]).fen()
        records.append({
            "group": group, "order": order, "file": path,
            "white": player_name(r["white"], rm), "black": player_name(r["black"], rm),
            "winner": r["winner"], "reason": r["reason"], "mode": r["mode"], "max_plies": r["max_plies"],
            "init": init, "fen": r.get("final_fen", ""),
            "moves": [[e["color"][0], e["move"], (e.get("plan") or "")] for e in r["moves"]],
        })
    records.sort(key=lambda x: (x["order"], x["file"]))
    counters: dict[str, int] = {}
    for i, rec in enumerate(records):
        counters[rec["group"]] = counters.get(rec["group"], 0) + 1
        rec["id"] = f"g{i + 1}"
        rec["n"] = counters[rec["group"]]
        del rec["order"]
    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    with open(args.out, "w") as f:
        f.write("[\n" + ",\n".join(json.dumps(r, ensure_ascii=False, separators=(",", ":")) for r in records) + "\n]\n")
    print(f"{len(records)} games, {len(counters)} groups, {os.path.getsize(args.out) / 1e6:.1f} MB -> {args.out}")


if __name__ == "__main__":
    main()
