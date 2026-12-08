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

## Model × effort experiment

Question: before paying for a long run, which Claude model and effort level should play?
Whole games are an expensive unit of observation (about 45 model calls each, results ±80 Elo
after 24 games), so the experiment was staged.

### Design

1. **Screening on single decisions.** 60 positions were sampled from Claude's earlier games
   (its turn, at least a fifth of the legal moves are blunders). Every legal move in each
   position is graded by a depth-3 search with captures resolved; the response is **regret**,
   the material lost relative to the best move (forced wins/losses clipped to ±15). A blunder
   is a regret of 3 or more.
2. **Full 3 × 3 factorial**, Haiku / Sonnet / Opus × low / medium / high effort, as a randomized
   complete block design: every cell answers the same positions, so each comparison is paired
   within position. Run order was randomized.
3. **Replication by cost.** Cheap cells got more replicates per position (3 for Haiku low and
   medium, 2 for Haiku high and Sonnet low and medium, 1 for the rest), roughly ∝ 1/√cost.
4. **One planned interim look** after 30 positions, with the option to extend to 60.
5. **Free anchors.** The built-in agents answered the same positions, which ties regret to
   ladder strength: random 5.2, `ab:2:0.5` 3.1, `ab:2:0.25` 2.0, `ab:2` 0.95, `ab:3` 0.55.
6. **Confirmation in real games** only for the setting the screen picked out.

A first version of the grader (no capture resolution) over-credited moves that ended on an
unanswered capture; it was caught in a $0.98 calibration run and fixed before the factorial.

### Screening result (30 positions, 480 graded decisions, $6.76)

![Cost vs move quality](runs/bench_v2/cost_vs_quality.png)

| Cell | Mean regret | Blunders | $ per move | Seconds |
|---|---|---|---|---|
| Haiku low | 4.57 | 49% | 0.0010 | 11 |
| Haiku medium | 3.29 | 27% | 0.0017 | 18 |
| Haiku high | 3.26 | 23% | 0.0050 | 49 |
| Sonnet low | 4.03 | 33% | 0.0114 | 9 |
| Sonnet medium | 3.82 | 35% | 0.0152 | 12 |
| Sonnet high | 3.07 | 27% | 0.0260 | 22 |
| Opus low | 3.16 | 27% | 0.0244 | 10 |
| Opus medium | 3.06 | 27% | 0.0441 | 21 |
| Opus high | 3.13 | 23% | 0.0599 | 29 |

Paired contrasts (regret points, negative is better, ± s.e. over positions):

| Effect | Estimate | t |
|---|---|---|
| Effort high − low, all models | −0.77 ± 0.22 | −3.5 |
| Effort medium − low, all models | −0.53 ± 0.24 | −2.2 |
| Effort high − low within Haiku | −1.31 ± 0.45 | −2.9 |
| Effort high − low within Sonnet | −0.96 ± 0.49 | −2.0 |
| Effort high − low within Opus | −0.03 ± 0.53 | 0.0 |
| Opus − Haiku, all efforts | −0.59 ± 0.30 | −2.0 |
| Opus − Sonnet, all efforts | −0.52 ± 0.20 | −2.7 |
| Sonnet − Haiku, all efforts | −0.07 ± 0.23 | −0.3 |
| Interaction: effort gain, Opus vs Haiku | +1.29 ± 0.67 | +1.9 |
| Haiku medium − Haiku low | −1.28 ± 0.51 | −2.5 |
| Haiku high − Haiku medium | −0.03 ± 0.36 | −0.1 |
| Opus high − Haiku medium | −0.16 ± 0.39 | −0.4 |

- **Effort helps the smaller models and not Opus.** Haiku and Sonnet improve by about a point
  of regret from low to high; Opus is already at that level at low effort.
- **The model effect exists only at low effort.** Opus low beats Haiku low by 1.41 ± 0.59, but
  at medium or high effort the three models are indistinguishable.
- **Everything plateaus near 3.1 points of regret and about 25% blunders**, the level of the
  depth-2 searcher that plays half its moves at random, and far from full `ab:2` (0.95, 5%).
  No setting tested closes the tactical gap.
- **On this metric Haiku at medium effort is the value pick**: within noise of Opus at high
  effort at about 1/35 of the cost per move. Real games under the full rules tell a different
  story about Opus (next section).
- The screen was stopped at the interim look. The decision-relevant effect (Haiku low →
  medium) was resolved, and the remaining differences among the plateau cells are a few tenths
  of a point against cost ratios of 3–35×; doubling the sample would not change the choice.

### Confirmation in games ($4.99)

| Test | Result |
|---|---|
| Haiku medium vs Haiku low, head-to-head, 12 games | +9 −1 =2 (10 / 12), about +250 ± 105 Elo |
| Haiku medium on the ladder, 24 games, same rungs as before | 14.5 / 24, Elo 606 ± 78 |
| Haiku low on the ladder (from above) | 11.5 / 24, Elo 516 ± 78 |

The head-to-head result agrees clearly with the screen. The ladder difference points the same
way (+90) but is inside its error.

### Caveats specific to this experiment

- Twelve contrasts were examined without correction; those with |t| near 2 are suggestive only.
- The grader uses the ladder agents' hand-written material evaluation. It measures tactical
  soundness as that evaluation sees it, not positional judgement.
- Only low, medium and high effort were tested (not the two levels above high), one prompt
  format, empty playbook, Beginner mode.
- The playbook generations earlier in this file were all played at low effort, the weakest
  setting found here, so the "no measurable gain from the playbook" result should be re-tested
  at medium effort before it is taken as a property of the method.

Cost of this experiment: $0.98 calibration + $6.76 screen + $2.50 ladder + $2.49 head-to-head
= **$12.73**.

## Do stronger models play better? Full-rules tournament and diagnostics

The screen above said Haiku, Sonnet and Opus choose equally good single moves at medium effort.
Two follow-ups tested that: real games under the full **Advanced** rules (draft, all pieces,
towers of 3), and probes into where the single-move errors come from.

### Tournament: Advanced rules, medium effort, 12 games per pairing

| Pairing | Result | Score |
|---|---|---|
| Opus vs Haiku | +9 −1 =2 | 10 / 12 |
| Opus vs Sonnet | +10 −0 =2 | 11 / 12 |
| Haiku vs Sonnet | +2 −2 =8 | 6 / 12 |

Elo fitted over the 36 games (field mean 0, bootstrap s.e.): **Opus +198 ± 44**, Haiku −88 ± 39,
Sonnet −109 ± 33. White (the first player) won 12 of the 24 decisive games. All 4,224 move
decisions were legal. Drafts were short: players placed 9–11 of their 25 pieces before
declaring done.

So in real games the strongest model is far stronger, which the single-move screen did not
predict. The screen did predict Haiku ≈ Sonnet, and (earlier) Haiku medium > Haiku low.

### Every move of those games, graded by the engine

| Player | Regret, full grader | Regret, material only | Dropped material | Checks per 100 moves | Forced wins taken |
|---|---|---|---|---|---|
| Opus | 1.23 ± 0.18 | 1.54 ± 0.14 | 9.5% | 20.2 | 19 of 32 |
| Haiku | 1.52 ± 0.11 | 1.65 ± 0.14 | 11.8% | 9.9 | 3 of 14 |
| Sonnet | 1.27 ± 0.10 | 1.27 ± 0.11 | 13.7% | 7.0 | 2 of 6 |

- **Per-move regret is about the same for all three**, in the games as in the screen. Opus is
  not winning by making fewer short-range mistakes; Sonnet's material regret is the lowest.
- **Opus plays for mate and the others do not.** It gives check about twice as often, reaches
  positions with a forced win two to five times as often and takes 59% of them (Haiku 21%,
  Sonnet 33%). Its plans mention checking, attacking or mating the enemy Marshal on 32% of
  moves (Haiku 10%, Sonnet 14%). Its wins take a median of 59 moves; the few Haiku and Sonnet
  wins take about 127, and 8 of the 12 Haiku–Sonnet games ran to the 200-move limit.
- **Within a game regret does track the result**: the side with the lower mean regret won 19
  of the 24 decisive games (correlation with the score 0.42; material grader 16 of 24, 0.27).
  Part of that is circular, since a side being mated is graded on worse positions.

"Forced wins" are positions where the depth-3 search sees the enemy Marshal fall; consecutive
moves in one game are counted separately, so the counts are not independent.

**Reading:** regret against a three-move search measures short-range tactical soundness. It
responds to effort and separates careless from careful play, but it is blind to the skill that
decided these games, which is steering the game towards a mating attack over many moves. For
choosing a model it is the wrong yardstick on its own.

### Why the single-move screen plateaus

Three probes on the same 30 Beginner positions, all three models at medium effort ($6.68):

1. **Threat-reading quiz** ("list every capture the enemy could make right now"): Haiku and
   Opus 100% recall and precision, Sonnet 100% recall and 97% precision. The models read
   immediate threats off the text board essentially perfectly.
2. **Tactical facts supplied** (the enemy's available captures, and a mark on every move that
   leaves the moved piece capturable): no reliable change in move quality for any model
   (regret differences −0.42 ± 0.32 to +0.42 ± 0.42).
3. **Error classification** with a plain material count, so the engine's own taste for pins
   and development plays no part:

| Cell | Fine | Missed a material win | Dropped material |
|---|---|---|---|
| Haiku low | 69% | 12% | 19% |
| Haiku medium | 80% | 12% | 8% |
| Haiku high | 83% | 13% | 3% |
| Sonnet low | 77% | 13% | 10% |
| Sonnet medium | 78% | 13% | 8% |
| Sonnet high | 83% | 13% | 3% |
| Opus low | 87% | 13% | 0% |
| Opus medium | 80% | 10% | 10% |
| Opus high | 80% | 13% | 7% |

- **Dropping material falls with effort** for Haiku and Sonnet; every such drop was visible one
  reply ahead.
- **Missing a win is constant at 10–13% for every model and effort.** A win of 3+ points exists
  in 11 of the 30 positions, and nearly all of the misses need the opponent's reply and a
  follow-up to see. No setting looks that far ahead for material on its own.
- With the original grader, most of the plateau sat in the 9 positions where the engine wanted
  a stack onto an enemy piece and the models captured instead; when the best move was a capture,
  medium- and high-effort answers were within about 1 point of it.

So the plateau has two parts: blunder avoidance, which effort buys and which saturates, and
multi-move calculation, which nothing tested here buys. Opus cells have 30 answers each, so
their percentages move in steps of 3 points.

### What this changes

- The earlier line "paying for a bigger model does not look worthwhile" was wrong for real
  play. In Advanced games Opus is about 300 Elo above Haiku and Sonnet at the same effort.
- Model choice should be made on games, or on a benchmark of the missing skill (for example
  conversion of positions with a forced win), not on short-horizon regret alone.
- Not yet tested: whether Opus's edge also holds in Beginner mode, where the screen was run,
  and other effort levels in games. The Advanced-mode ladder results are in the next section.

Cost: tournament $102.08 (Opus vs Sonnet $46.08, Opus vs Haiku $32.38, Haiku vs Sonnet $23.62),
probes $6.68.

## Full games against alpha-beta, and Opus vs Fable (Advanced rules)

### Advanced-mode ladder

Built-in agents only, 40 games per pairing (24 where depth 4 is involved), `random = 0`
(`data/ladder_advanced_200.json`). The agents draft with a simple heuristic (Marshal on the back
rank, then random placements, stopping at random after 15 pieces) and then search.

| Agent | Elo |
|---|---|
| random | 0 |
| ab:1 | 92 |
| ab:2:0.5 | 352 |
| ab:2 | 589 |
| ab:3:0.3 | 627 |
| ab:4:0.3 | 742 |
| ab:3 | 942 |
| ab:4 | 1089 |

Depth 5 is implemented but takes about 3 minutes of CPU per game, so it is not on the ladder.

### Models against alpha-beta depths 1–4

Medium effort, empty playbook, 6 games per depth (colours alternating), 72 games in all.

| Model | vs ab:1 | vs ab:2 | vs ab:3 | vs ab:4 | Elo (ladder games only) |
|---|---|---|---|---|---|
| Opus | +5 −1 =0 | +4 −2 =0 | +2 −2 =2 | +1 −4 =1 | 798 ± 97 |
| Haiku | +6 −0 =0 | +1 −4 =1 | +0 −5 =1 | +0 −6 =0 | 515 ± 109 |
| Sonnet | +2 −1 =3 | +0 −4 =2 | +0 −6 =0 | +0 −6 =0 | 283 ± 121 |

Fitting the 72 ladder games, the 36 tournament games and the 5 finished Opus–Fable games
together, with the ladder held fixed (bootstrap s.e.):

| Player | Elo | Roughly level with |
|---|---|---|
| Fable (medium) | 824 ± 171 | between ab:3 and ab:4 |
| Opus (medium) | 766 ± 79 | ab:4:0.3, below ab:3 |
| Haiku (medium) | 465 ± 56 | between ab:2:0.5 and ab:2 |
| Sonnet (medium) | 390 ± 61 | just above ab:2:0.5 |

- **The ladder confirms the tournament's ordering.** Opus is about 300 Elo above Haiku on both
  measures (tournament +286, ladder +283). Sonnet is the weakest under the full rules; the
  ladder puts it further below Haiku than the tournament did (8 of their 12 games were draws).
- **Opus takes points off depth-3 and depth-4 search** (4 / 12); Haiku and Sonnet together
  scored 0.5 / 24 against those depths.
- **Sonnet draws a lot.** Three of its six games against depth 1, which plays one ply ahead,
  ran to the move limit. It plays safely but rarely converts.
- **The draft decides many games against deep search.** Ten of the 18 model losses to depth 3
  and 4 were mates within 20 moves of the draft ending; the engine punishes an open line to the
  Marshal at once. Sonnet as the second player often declared done after only 5–7 pieces, which
  ends the draft for both sides. One Opus win was the reverse: the engine's heuristic draft left
  its Marshal on an open file and Opus captured it on the first move.
- Every one of the 3,600+ model decisions in these games was legal.

### Opus at high effort against depths 2–4

6 more games per depth with Opus at high effort, otherwise identical.

| Opponent | Opus high | Opus medium (above) |
|---|---|---|
| ab:2 | +3 −2 =1 (3.5 / 6) | +4 −2 =0 (4 / 6) |
| ab:3 | +1 −3 =2 (2 / 6) | +2 −2 =2 (3 / 6) |
| ab:4 | +0 −6 =0 (0 / 6) | +1 −4 =1 (1.5 / 6) |
| Total | 5.5 / 18, Elo 718 ± 102 | 8.5 / 18, Elo 862 ± 96 (these depths only) |

High effort did not help; if anything it scored 3 points worse over the same 18 pairings,
which is within the noise of 18-game samples (the two ratings are about one standard error
apart). It cost about $3.96 per game against $2.43 at medium. Six of its 12 losses were mates
within 20 moves of the draft ending, against 4 of 9.5 at medium, so the draft weakness noted
above is not something extra thinking fixed. This matches the single-decision screen, where
Opus also gained nothing from low to high effort. High effort did change the calls: about 2,600
output tokens and 32 seconds per move, against 1,400 and 19 at medium.

Cost: $71.28.

### Opus vs Fable (medium effort)

Stopped after 5 of 10 games when the Fable usage limit was reached. The other five games are
saved move by move (`runs/adv_h2h_opus_fable/games/*.partial.json`) and resume with the same
command.

| Game | White | Black | Result | Moves |
|---|---|---|---|---|
| 0 | Opus | Fable | Fable mates | 98 |
| 1 | Fable | Opus | Fable mates | 99 |
| 3 | Fable | Opus | Opus mates | 42 |
| 4 | Opus | Fable | Opus mates | 11 |
| 5 | Fable | Opus | Fable mates | 73 |

Fable 3, Opus 2. At the stop, Fable was ahead on material in three of the five unfinished
games. Five games cannot separate the two (Fable +58 ± 175 Elo over Opus).

Cost of this section: Opus–Fable $80.86 (Fable $51, Opus $30), ladder games $87.06 (Opus
$58.31, Sonnet $25.42, Haiku $3.33).

### Opus vs Fable: final

All 10 games were completed after the Fable limit reset: **Opus 4 wins, Fable 3, 3 draws**
(Opus 5.5 / 10, +32 ± 97 Elo). The five resumed games went Opus, Opus and three draws at the
move limit, including game 6, where Fable had been 22 points of material ahead at the pause. The
two models cannot be separated with this sample. Cost: $101.68 in total.

## Learning from losses: playbooks written from games against the ladder

The first playbook experiment (Haiku, Beginner, self-play) showed no gain. This one changes three
things: the full Advanced rules, the strongest models, and learning material that punishes
mistakes. Each generation the model (medium effort) plays 12 games against depths 2, 3 and 4
(4 each, colours alternating). Those games both rate the current playbook and are given in full
to the same model at high effort, which writes the next playbook (`gungi_lab.llm.ladderlearn`).
Opus's generation 0 is its 18 earlier no-playbook games.

![Learning curves](runs/report/learning_curves.png)

| Run | Generation | Score | Elo | Wins within 5 moves | Elo without them |
|---|---|---|---|---|---|
| Opus | 0 (no playbook) | 8.5 / 18 | 862 ± 96 | 1 | 825 ± 99 |
| Opus | 1 | 9 / 12 | 1073 ± 120 | 1 | 1070 ± 122 |
| Opus | 2 | 8 / 12 | 1009 ± 117 | 4 | 878 ± 146 |
| Fable | 0 (no playbook) | 4.5 / 12 | 788 ± 121 | 0 | 788 ± 121 |
| Fable | 1 | 9 / 11 | 1110 ± 132 | 0 | 1110 ± 132 |

- **One reflection step helped both models.** Opus gained about 210 Elo and Fable about 320
  from their first playbook, from roughly ab:3 level to roughly ab:4 level. Each jump is
  1.5–2 standard errors on its own; that both models moved the same way, by similar amounts and
  for the same reason makes the effect more credible than either alone.
- **Both found the same exploit independently.** A Marshal on a tower of 3 can only be captured
  by a piece standing at tier 3. Both first playbooks say to climb the Marshal onto a 3-high tower
  within the first few moves (Fable's scripts it as "move 1: e1f1=, move 2: f1e2="). With the
  Opus generation-1 playbook the Marshal reached tier 3 in 8 of 12 games, at a median of move 5
  (generation 0: 5 of 18 games, around move 85), and quick losses after the draft fell from 4
  to 0.
- **The second step mostly learned to exploit the engine.** Opus's generation-2 playbook added
  draft tricks (place the General on the enemy Marshal's file, keep most pieces in hand) that
  win within a few moves against the ladder agents' haphazard draft. Four of its eight points
  came that way, and without them its rating falls back to about generation-0 level. The two
  generation-3 games played before the pause were both wins of this kind. This is a real
  weakness of the ladder agents, not of Gungi play in general, and it inflates later
  generations. A fair continuation needs the agents to draft sensibly.
- **Returns:** with this design most of the gain arrives in the first reflection, and the
  second shows no further improvement in real play. Two generations are not enough to say
  where returns end.

Not finished: Opus generation 3 (10 games saved mid-draft) and Fable generation 1 (1 game
saved). Both resume with the same command. Cost: Opus run $63.83, Fable run $145.80.

## AlphaZero, continued

Training on two cores continued to 7,680 self-play games. Ladder ratings (Beginner mode, 48
games each): 215 ± 55 at 3,072 games, 190 ± 55 at 4,608, 182 ± 55 at 6,144, 150 ± 55 at 7,680.
The network has stopped improving: self-play is almost entirely repetition and move-limit draws
(decisive games about 1%), so the value target carries no signal. The fixes listed earlier
(repetition penalty, shorter self-play games, resignation, a GPU) are needed before this arm can
say anything about a crossover.

## Cost

| Item | Calls | Cost |
|---|---|---|
| Haiku: 8 self-play games + 2 reflections | 1,440 | $1.99 |
| Haiku: 72 rating games | 3,186 | $4.58 |
| Sonnet: 12 rating games | 467 | $7.62 |
| Pilot subtotal | | $14.19 |
| Model × effort experiment | 3,141 | $12.73 |
| Advanced-rules tournament | 5,010 | $102.08 |
| Diagnostic probes | 270 | $6.68 |
| Opus vs Fable (5 games) | 1,309 | $80.86 |
| Models vs alpha-beta (72 games) | 4,172 | $87.06 |
| Opus high vs alpha-beta (18 games) | 1,000 | $71.28 |
| Opus vs Fable, last 5 games | | $20.82 |
| Opus playbook learning (gens 1–3) | 1,225 | $63.83 |
| Fable playbook learning (gens 0–1) | 1,512 | $145.80 |
| **Total model spend** | | **$605.33** |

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
