"""Strategy from the rules alone: each model writes a playbook before it has seen any game.

    python -m gungi_lab.llm.firstprinciples --out runs/fp_strategies \
        --players claude-opus-5-6:high,claude-opus-5-5:high,claude-fable-5-2:high

Every model gets the same two prompts and nothing else: no tools, no engine, no game records, no
notes from other experiments. Call 1 analyses the rules and drafts a strategy. Call 2 gets that
draft back, checks each claim against the rules, attacks the plan as an opponent would, and writes
the final playbook, which that model then reads before every move.
"""
from __future__ import annotations

import argparse
import json
import os
import re
from concurrent.futures import ThreadPoolExecutor

from . import prompts
from .client import ClaudeCLI, Ledger

SYSTEM = """\
You are a strategist preparing to play a match of the board game Gungi against other strong
players. You have only the rules below. Work from first principles: derive what matters from the
rules themselves. Where you use an idea from chess, shogi or another game, check that it survives
these rules. If you have heard anything about how Gungi is played elsewhere, do not rely on it.

{rules}
This game's variant ({mode}): {note}

Each player has 25 pieces, all in hand when the draft starts:
{counts}

Match conditions: a game is drawn after {max_plies} moves in the play phase. You will play both as
the first and as the second player. During play you choose one move at a time. You are shown the
board, both hands, recent moves and the full list of legal moves, along with your own playbook, and
nothing else from this session.
"""

ANALYSE = """\
Think the game through and draft a strategy. Among other things, work out:
- what the tier and tower rules imply about which pieces can and cannot be attacked;
- how a Marshal can actually be mated under these rules, and what makes one safe;
- what each piece is really worth here, on the board, in a tower and in hand;
- how many pieces to place in the draft, where, in what order, and when to say done, as first and
  as second player;
- the strongest way to use the first moves of the play phase, and how to meet the same ideas;
- how to turn an advantage into a win before the move limit.
Give concrete formations and move sequences in the game's notation, and trace through them square
by square to make sure they are legal and do what you claim.
"""

REFINE = """\
Below is the analysis and draft strategy you wrote.

<draft>
{draft}
</draft>

Now test it.
1. Check every factual claim and every sequence against the rules. Correct what is wrong.
2. Play the opponent: find the strongest way to break your formation and your plan, including in
   the first few moves after the draft, and fix what fails.
3. Write the final playbook. It is the only thing you will have at the board, so it must change
   your decisions there: at most {max_words} words, dense and concrete, with the draft as an exact
   placement list, plans for both sides of the board order, and a short checklist for every move.
   Coordinates are always from your own point of view (your pieces move up towards rank 9).

Write a short account of what you corrected, then the complete playbook between the lines
<playbook> and </playbook>.
"""


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="runs/fp_strategies")
    ap.add_argument("--players", required=True)
    ap.add_argument("--mode", default="advanced")
    ap.add_argument("--max-plies", type=int, default=200)
    ap.add_argument("--max-words", type=int, default=1000)
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    counts = dict(zip("MGLJSNRYFPCAKT", [1, 1, 1, 2, 2, 3, 2, 2, 2, 4, 1, 2, 1, 1]))
    system = SYSTEM.format(rules=prompts.RULES, mode=args.mode, note=prompts.MODE_NOTES[args.mode],
                           counts=prompts.describe_hand(counts), max_plies=args.max_plies)
    with open(os.path.join(args.out, "prompts.md"), "w") as f:
        f.write(f"# System\n\n{system}\n\n# Call 1\n\n{ANALYSE}\n\n# Call 2\n\n{REFINE}")
    ledger = Ledger(os.path.join(args.out, "ledger.jsonl"))

    def one(spec: str) -> None:
        model, effort = spec.split(":")
        base = os.path.join(args.out, model)
        if os.path.exists(base + ".md"):
            print(f"{model}: playbook exists, skipped", flush=True)
            return
        client = ClaudeCLI(model, effort, timeout=3000, retries=4)
        if os.path.exists(base + "_draft.md"):
            with open(base + "_draft.md") as f:
                draft = f.read()
        else:
            first = client.ask(system, ANALYSE)
            ledger.add("analyse", first)
            draft = first.text
            with open(base + "_draft.md", "w") as f:
                f.write(draft)
            print(f"{model}: draft, {len(draft.split())} words, {first.output_tokens} output tokens, "
                  f"{first.seconds:.0f}s, ${first.cost_usd:.2f}", flush=True)
        second = client.ask(system, REFINE.format(draft=draft, max_words=args.max_words))
        ledger.add("refine", second)
        with open(base + "_refine.md", "w") as f:
            f.write(second.text)
        m = re.search(r"<playbook>(.*)</playbook>", second.text, re.DOTALL)
        if not m:
            raise RuntimeError(f"{model} returned no playbook")
        with open(base + ".md", "w") as f:
            f.write(m.group(1).strip() + "\n")
        print(f"{model}: playbook, {len(m.group(1).split())} words, {second.output_tokens} output tokens, "
              f"{second.seconds:.0f}s, ${second.cost_usd:.2f}", flush=True)

    with ThreadPoolExecutor(max_workers=4) as ex:
        list(ex.map(one, args.players.split(",")))


if __name__ == "__main__":
    main()
