# First results (pilot)

One session on a 4-core CPU container with no GPU, 1 December 2026. Everything here is Beginner
mode (fixed setup, towers of 2, Archers as the only special pieces) with a 200-move limit. Treat
the numbers as a pilot: the pipeline works end to end and the first data points exist, but the
samples are small.

![Elo vs self-play games](runs/report/elo_vs_games.png)

## The yardstick

Elo fitted from 40 games per pairing between neighbouring rungs, `random = 0`
(`data/ladder_beginner_200.json`).

| Agent | Elo |
|---|---|
| random | 0 |
| ab:1 (greedy one-ply) | 135 |
| ab:2:0.75 | 257 |
| ab:2:0.5 | 443 |
| ab:2:0.25 | 582 |
| ab:3:0.6 | 670 |
| ab:2 | 679 |
| ab:3:0.3 | 986 |
| ab:3:0.15 | 1148 |
| ab:3 | 1406 |

`ab:4` is implemented but not calibrated (about a minute of CPU per game); neither learner is
near the top of this ladder yet.

## Arm 1: AlphaZero-style self-play

5 blocks × 48 channels, 128 simulations per recorded move, 256 games per iteration, rated with
128 simulations over 48 games (12 against each of the four nearest rungs).

| Self-play games | Compute (h, 4 cores) | Elo | ± s.e. |
|---|---|---|---|
| 0 (untrained net + search) | 0 | 57 | 58 |
| 768 | 0.36 | 133 | 56 |
| 1,536 | 0.73 | 150 | 55 |
| 2,304 | 1.15 | 166 | 55 |
| 3,072 | 1.51 | 215 | 55 |
| 3,840 | 1.78 | 174 | 55 |

- Throughput here is about 2,000 self-play games per hour.
- **A purely zero-knowledge run stalled.** With draws scored 0, the share of decisive self-play
  games fell from 7% to 2% within three iterations and the rating stayed at random level
  (53 ± 50 untrained, −19 ± 54 after 768 games; `runs/az_beginner/`). Nearly every game ended at
  the move limit or by repetition, so the value target carried almost no signal.
- The run in the table therefore uses **one training aid**: in self-play only, a game drawn by
  move limit is scored by piece balance, `0.5·tanh(Δpieces/4)`, instead of 0. From game 1,537 on
  the same score is applied to repetition draws, after self-play had collapsed into repetition
  (about 170 of 256 games per iteration). Rating games always use the real rules.
- Even so, self-play remained about 70% repetition draws at the end, and the network gained
  roughly 100–150 Elo in 3,840 games. It is learning (value output correlates 0.42 with game
  outcomes; the policy agrees with search on 41% of moves), just slowly.

## Arm 2: Claude with a self-written playbook

Claude Haiku at low effort, 4 self-play games per generation, playbook capped at 700 words.
Each generation was rated over 24 games (4–8 against each of `ab:2:0.75`, `ab:2:0.5`, `ab:2`,
`ab:3:0.6`).

| Generation | Self-play games seen | Score | Elo | ± s.e. |
|---|---|---|---|---|
| 0 (empty playbook) | 0 | 11.5 / 24 | 516 | 78 |
| 1 | 4 | 15.5 / 24 | 637 | 79 |
| 2 | 8 | 12.0 / 24 | 531 | 78 |

One extra point: Claude Sonnet at low effort with an empty playbook scored 5 / 12 against
`ab:2:0.5`, `ab:2`, `ab:3:0.6`: 549 ± 106.

- Across 5,091 move decisions there were no unusable answers (4 needed one retry).
- The playbooks read sensibly (`runs/llm_haiku_beginner/playbooks/`): an opening plan, piece
  roles, a per-move safety checklist, and from generation 2 a "ply budget" to stop drifting
  into move-limit draws. They also contain small rule errors (for example treating the Lancer
  and Rider as jumpers).
- Self-play itself was drawish: 5 of the 8 Haiku self-play games hit the move limit.
- Claude loses to anything that reliably punishes a one-move oversight. Against full `ab:2`,
  Haiku scored 5 / 24 over all generations and Sonnet 0 / 4, yet both did better against
  `ab:3:0.6` (8 / 12 and 2 / 4), which is rated about the same but hands out free material on
  its random moves. Strength here is not one-dimensional, so the Elo figures are approximate.

## What this says about the hypothesis

- **"The LLM starts ahead": yes, clearly.** With no experience at all, Claude plays at about
  500–550 Elo, between the 50%-random and 25%-random depth-2 searchers. After 3,840 games the
  network is at about 150–200.
- **"The network eventually overtakes": not reached, and not locatable from this data.** The
  network gained on the order of 100 Elo in 1.8 CPU-hours and is still about 350 Elo below
  Claude. Extrapolating that curve would be guesswork.
- **"How much does self-play improve Claude, and where do returns diminish": no measurable
  gain yet.** Generation 1 looked better (+121 Elo) but the difference is about one standard
  error, and generation 2 fell back to the generation-0 level. With 24 rating games per
  generation the resolution is roughly ±80 Elo, so effects smaller than about 150 Elo are
  invisible. The honest reading is "no evidence of improvement so far".
- A stronger model did not obviously help either: Sonnet's single point overlaps Haiku's.

## Cost

| Item | Calls | Cost |
|---|---|---|
| Haiku: 8 self-play games + 2 reflections | 1,440 | $1.99 |
| Haiku: 72 rating games | 3,186 | $4.58 |
| Sonnet: 12 rating games | 467 | $7.62 |
| **Total model spend** | | **$14.19** |

Haiku costs about $0.0014 per move and 10 s; Sonnet at low effort about $0.016 per move. A Haiku
self-play generation of 4 games takes about 40 minutes of wall time at 4 games in parallel.

## Caveats

- **Rule verification is incomplete.** The engine passes its own 24 spec tests, but the
  differential test against the independent ligungi engine has not been run (see `RULES.md`
  section 11). A rules bug would affect every number here.
- **Small samples.** Standard errors are 55–110 Elo. Rating-game results are not independent of
  the choice of rungs.
- **The AlphaZero arm is not zero-knowledge** in the reported run (piece-balance scoring of
  drawn self-play games), and the scoring rule changed once mid-run.
- **Beginner mode only.** The Advanced game adds the draft, three more piece types and towers of
  3; nothing here has been measured there.
- **Model settings.** Low effort, no tools, one call per move. Higher effort or a stronger model
  may change the Claude numbers substantially.

## What would locate the crossover

1. **A GPU for arm 1.** Network evaluation is about 80% of self-play time on CPU; a single GPU
   should give one to two orders of magnitude more games per hour with a larger network.
2. **Fix the draw collapse in self-play** rather than patching it: penalise repetition for the
   side that is ahead, shorten the self-play move limit, add resignation, and consider
   value-target blending (`--q-weight`). Until self-play produces mostly decisive games the
   value head has little to learn from.
3. **More rating games per point for arm 2**: about 100 games per generation for ±40 Elo
   (roughly $5 per generation on Haiku), and more generations (10–20) before judging returns.
4. **Give the reflection better evidence**: include games lost to ladder agents, not only
   self-play, since self-play between two copies that share blind spots rarely exposes them.
5. **Calibrate `ab:4`** and add rungs above `ab:3` before either learner gets there.
6. **Run the differential rules test**, then repeat in Advanced mode.
