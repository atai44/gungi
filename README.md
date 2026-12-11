# gungi-lab

Two ways of learning to play Gungi, measured on one scale:

1. **AlphaZero-style self-play**: a policy/value network trained from scratch with MCTS.
2. **LLM self-play**: Claude plays itself, studies its games and rewrites a short playbook that it
   reads before every move.

The question: the LLM should start ahead (it can reason from the rules), the network should
eventually pass it. Where is the crossover, and how much does the playbook actually help Claude?

Text-only: the project contains a rules engine and experiment code, no artwork or other material
from the manga.

## Layout

| Path | What |
|---|---|
| `RULES.md` | The rule set implemented, its sources and every interpretation choice |
| `engine/` | Rust engine (`gungi_engine`): rules, notation, reference agents, batched MCTS, Python bindings |
| `engine/tests/rules.rs` | Rule tests written from `RULES.md` |
| `tests/diff_ligungi.ts` | Differential test against an independent engine (not yet run, see below) |
| `python/gungi_lab/az.py` | Arm 1: self-play + training loop |
| `python/gungi_lab/llm/` | Arm 2: Claude player, self-play, reflection, rating |
| `python/gungi_lab/arena.py`, `elo.py` | Reference ladder, matches, Elo fitting |
| `python/gungi_lab/report.py` | Collects both arms into `runs/report/` |
| `data/ladder_*.json` | Calibrated ladder ratings and the raw results behind them |
| `runs/` | Run directories (logs, playbooks, game records; checkpoints are git-ignored) |

## Setup

```bash
python3 -m venv .venv && . .venv/bin/activate
pip install maturin numpy torch matplotlib
(cd engine && maturin develop --release)
pip install -e python
(cd engine && cargo test --release)
```

## The common yardstick

Both learners are rated against the same fixed ladder of built-in agents, so their curves are
comparable even though they never play each other:

- `random`: uniform over legal moves.
- `ab:<d>`: alpha-beta to depth `d` over a hand-written material evaluation. `ab:2` sees its own
  mate-in-one; `ab:3` also sees the opponent's.
- `ab:<d>:<eps>`: the same, playing a random move with probability `eps`. These fill the gaps
  between depths, which are otherwise several hundred Elo wide.

`python -m gungi_lab.arena calibrate` plays a round-robin between neighbouring rungs and fits Elo
by maximum likelihood with `random = 0`. A learner's rating is then the maximum-likelihood Elo
given its results against the rungs it played, with the ladder held fixed.

All experiment games use a 200-move limit (draw); see `RULES.md` section 10.

## Arm 1: AlphaZero-style

- State: 151 planes on 9×9 from the mover's point of view (pieces per tower level, top pieces,
  heights, hands, phase flags).
- Actions: 18,226 (from-square × direction/distance × {move or capture, stack on enemy, stack
  with betrayal}, drops, "done").
- Network: residual CNN, policy and value heads (default 5 blocks × 48 channels, 0.37 M
  parameters, chosen for CPU speed).
- Search: PUCT MCTS in Rust; hundreds of games advance side by side so leaf evaluations are
  batched. Playout-cap randomisation (a quarter of the moves get a full search and are recorded).
- No hand-written knowledge: draws by move limit are scored 0.

```bash
python -m gungi_lab.az train --run runs/az_beginner --mode beginner --hours 2 \
    --games-per-iter 256 --parallel 256 --eval-every 3
```

The run is resumable; re-running the command continues from the last checkpoint.

## Arm 2: Claude with a playbook

- Each move is one tool-less, single-turn model call: rules, the current playbook, the position
  drawn from the mover's side, and the list of legal moves. The model answers with a one-line
  plan and a move.
- A **generation** is a batch of self-play games (both sides read the same playbook) followed by
  one reflection call that sees the game records and rewrites the playbook (word-limited).
  Generation 0 is the empty playbook.
- Any generation can be rated against the ladder.

```bash
python -m gungi_lab.llm.selfplay learn --run runs/llm_x --model sonnet --effort low --gens 3 --games-per-gen 4
python -m gungi_lab.llm.selfplay rate  --run runs/llm_x --gen 0 --games 4 --rungs ab:2:0.5,ab:2
```

To compare model settings cheaply there is a single-decision benchmark graded by the engine, and
a direct match command:

```bash
python -m gungi_lab.llm.bench build --name bench_v2 --n 60
python -m gungi_lab.llm.bench anchors --name bench_v2
python -m gungi_lab.llm.bench run --out runs/bench_x --name bench_v2 --cells haiku:low,haiku:medium --positions 0-29
python -m gungi_lab.llm.bench doe --out runs/bench_x --name bench_v2
python -m gungi_lab.llm.selfplay h2h --run runs/h2h_x --a haiku:medium --b haiku:low --games 12
```

Tournament analysis and diagnostics:

```bash
python -m gungi_lab.llm.selfplay h2h --run runs/adv_x --a opus:medium --b haiku:medium --games 12 --mode advanced
python -m gungi_lab.llm.tourney elo runs/adv_h2h_*
python -m gungi_lab.llm.tourney grade runs/adv_h2h_*      # engine-grade every move played
python -m gungi_lab.llm.tourney regret runs/adv_h2h_*
python -m gungi_lab.llm.probe run --out runs/probe_x --variant quiz,threats,tags --cells opus:medium
python -m gungi_lab.llm.probe mistakes runs/bench_v2 runs/probe_v1
```

Model calls go through the `claude` CLI and are logged with their cost in `<run>/ledger.jsonl`.
`--model mock` runs the whole loop for free with random moves.

## Results

See [RESULTS.md](RESULTS.md).

## Game viewer

`viewer/` is a browser replay of every finished game: pick a match and a game, step move by move
(buttons, slider, arrow keys), read each player's stated plan, and hover a piece (tap on a phone)
for its name, owner, tier, tower and movement, with the squares it can reach marked on the board.

```bash
python -m gungi_lab.viewer_export --out viewer/games.json   # refresh the game records
node viewer/test_core.js viewer/games.json                  # replay check against the engine
```

Then serve the folder with any static web server and open `index.html`.
