# Gungi rules implemented by this engine

Gungi appears in the manga without a complete rule set. This engine implements the rules of the
official 2022 boxed edition (rulebook plus the publisher's FAQ), which is the only complete,
authoritative rule set. Where the rulebook is silent or ambiguous, the engine follows the
interpretations documented by the open-source [ligungi](https://github.com/beater-studios/ligungi)
project (`docs/rules.md`), which cites the rulebook page by page and the FAQ question by
question. Each such choice is listed in section 9.

Sources consulted:

- ligungi rules specification (official rulebook + FAQ Q1–Q30, with interpretation notes).
- [gungi.js](https://github.com/jwyce/gungi.js), an independent implementation of the same
  official rules, read as a cross-check for movement tables. It differs on a few points
  (section 9).
- A rules analysis of the official edition by a Japanese blogger
  ([note.com/roggysan_phd](https://note.com/roggysan_phd/n/n903eeed54e90)), for level
  differences and piece counts.

Older fan rule sets (2014–2021, different pieces and movements) are not used.

## 1. Overview

- Two players, White and Black, 25 pieces each in 14 types, on a 9×9 board.
- The three ranks nearest each player are that player's territory.
- Pieces stack into towers of up to 3 (2 in the simpler modes). Only the top piece of a tower
  moves. The height of the tower a piece stands on is its **tier**.
- You win by capturing the enemy Marshal or by mate.

Coordinates: files `a`–`i` left to right, ranks `1`–`9` bottom to top, seen from White. White
moves up the board, Black moves down.

## 2. Pieces

| Letter | Piece | Count |
|---|---|---|
| M | Marshal | 1 |
| G | General | 1 |
| L | Lieutenant General | 1 |
| J | Major General | 2 |
| S | Samurai | 2 |
| N | Lancer | 3 |
| R | Rider | 2 |
| Y | Spy | 2 |
| F | Fortress | 2 |
| P | Soldier | 4 |
| C | Cannon | 1 |
| A | Archer | 2 |
| K | Musketeer | 1 |
| T | Tactician | 1 |

## 3. Movement

Directions are from the mover's side: F forward, B backward, S sideways, FD forward-diagonal,
BD backward-diagonal. Let `t` be the mover's tier.

A ray with base range `b` reaches distance `1..b + t − 1`. An unlimited ray reaches the edge and
does not change with the tier. Rays never jump: the first occupied square can be a destination,
nothing beyond it.

| Piece | Rays (base range) |
|---|---|
| Marshal | all 8 directions: 1 |
| General | F, B, S: unlimited; FD, BD: 1 |
| Lieutenant General | FD, BD: unlimited; F, B, S: 1 |
| Major General | F, FD, S, B: 1 |
| Samurai | F, FD, B: 1 |
| Lancer | F: 2; FD, B: 1 |
| Rider | F, B: 2; S: 1 |
| Spy | FD, BD: 2 |
| Fortress | F, S, BD: 1 |
| Soldier | F, B: 1 |
| Tactician | FD, B: 1 |

Three pieces jump forward. A jump passes over occupied squares as long as none of the towers on
the way is taller than `t`.

| Piece | Forward jump lands at | Other rays |
|---|---|---|
| Cannon | distance `3..2 + t` straight ahead | S, B: 1 |
| Musketeer | distance `2..1 + t` straight ahead | BD: 1 |
| Archer | distance `2..1 + t` straight ahead, and the diagonal shots `(±k, k + 1)` for `k = 1..t` | B: 1 |

For an Archer's diagonal shot, "on the way" means every square crossed by the straight line from
the Archer to the target: for `(±k, k + 1)` those are `(±(j−1), j)` and `(±j, j)` for `j = 1..k`.

## 4. What a move does on its destination

Let `h` be the height of the destination tower and `max` the mode's tower limit.

- Empty: the piece moves there.
- `h > t`: nothing is possible.
- Own piece on top, `h ≤ t`: the piece may **stack** if `h + 1 ≤ max`.
- Enemy piece on top, `h ≤ t`: the player chooses to
  - **capture**: every enemy piece in the tower leaves the game; own pieces in it stay in order
    and the mover ends on top; or
  - **stack** on top without capturing, if `h + 1 ≤ max`.
- Nothing is ever stacked on a Marshal. An enemy Marshal can only be captured.
- The Marshal itself may stack only in Intermediate and Advanced. It may always capture.
- Captured pieces are gone for good; there are no promotions.

## 5. Drops

Instead of moving, a player places a piece from hand on an empty square or on a tower topped by
one of their own pieces (not the Marshal, `h + 1 ≤ max`). The destination may not be further
forward than the player's most advanced piece that is on top of a tower. Drops never capture.

## 6. Tactician: betrayal

When the Tactician lands by stacking (by move or by drop) on a tower that contains enemy pieces,
the player may swap **all** of those enemy pieces for same-type pieces from hand, in place. It
requires a matching hand piece for each enemy piece; it is all or nothing and optional. The
swapped enemy pieces leave the game. No betrayal happens on a capture.

## 7. Setup and modes

| Mode | Setup | Special pieces | Tower limit | Marshal stacks |
|---|---|---|---|---|
| Intro | fixed | none | 2 | no |
| Beginner | fixed | Archers | 2 | no |
| Intermediate | draft | all | 2 | yes |
| Advanced | draft | all | 3 | yes |

Fixed setups (White; Black is the same rotated 180°):

- Intro: rank 3 `P·FSPSF·P`, rank 2 `·Y··N··Y·`, rank 1 `···GML···`; hand: 2 J, 2 N, 2 R, 1 P.
- Beginner: rank 3 `P·FSPSF·P`, rank 2 `·YA·N·AR·`, rank 1 `···GML···`; hand: 2 J, 2 N, 1 R, 1 Y, 1 P.

Draft: players alternate placing one piece in their own territory, Marshal first; stacking on
own pieces is allowed. On their turn a player may instead declare **done**. If the second player
declares done, the draft ends at once for both. If the first player declares done, the second
keeps placing until done. Unplaced pieces stay in hand. The first player of the draft moves
first in play. White is always the first player.

## 8. End of the game

- Capturing the enemy Marshal wins.
- **Mate**: a player with no move that keeps their Marshal safe loses, whether or not the Marshal
  is attacked at that moment. Moves that leave the mover's own Marshal capturable are not legal.
  Capturing the enemy Marshal is always legal (possible right after a draft, which does not check
  Marshal safety).
- The same position (board, hands, side to move) for the fourth time is a draw.
- Only the two Marshals left, not adjacent, empty hands: draw (platform convention).

## 9. Interpretation choices

1. **No safe move is a loss, never a draw.** The rulebook has no stalemate; gungi.js scores it
   as a draw. This engine follows the rulebook reading.
2. **"Done" is its own turn** in the draft (as in ligungi); gungi.js attaches it to the last
   placement.
3. **Betrayal is all-or-nothing** over every enemy piece in the tower; gungi.js allows subsets.
4. **Betrayal also applies on own-topped towers** that hold an enemy piece below, by move or by
   drop (FAQ Q30).
5. **Archer line of fire** is the straight line described in section 3 (matches the FAQ's
   diagrams).
6. **Drop zone** counts only own pieces on top of towers (FAQ Q25) and extends beyond the
   territory.
7. **White always moves first.** The rulebook draws lots; all modes are symmetric, so this
   loses nothing.

## 10. Additions for experiments (not rulebook rules)

- **Move limit.** Training and rating games are drawn after a fixed number of play-phase moves
  (200 by default). Random and weak players otherwise rarely finish.

## 11. Verification status

- 24 rule tests written from this specification pass (`engine/tests/rules.rs`), including
  randomized games in all four modes that check invariants and that the optimized legality
  filter agrees with a naive one.
- A differential test against the ligungi engine (`tests/diff_ligungi.ts`) is included but has
  **not been run**: the session's permission system declined to execute the downloaded
  reference code. Running it is the strongest remaining check; see the README.
