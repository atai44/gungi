# Gungi playbook (advanced variant, 3-high towers, draft)

Everything below is derived from the rules as given; nothing was tested against an engine. Four points must be confirmed from the legal-move list the first time they matter:

- **Draft stacking:** whether draft placements may go onto your own pieces. I assume yes; a flat fallback is in section 4.
- **Who moves first in play:** I assume the first drafter.
- **Tier-3 Archer:** I assume it adds (0,+4) and (±3,+4), by extrapolation from the tier-2 rule.
- **Move limit:** whether 200 moves means 100 each. I budget as if it does.

Towers are written bottom-first, e.g. `[P,S]` is a Samurai on a Soldier.

## 1. What the tier rules imply

- **Who can attack what.** A single piece can be attacked by anything. A 2-tower can only be attacked from tier 2 or 3. A 3-tower can only be attacked from tier 3 and can never be stacked on.
- **Towers are all-or-nothing.** They are immune from below, but one capture from an equal tier removes every piece in them. So pedestals must be cheap and only the top piece valuable.
- **A capture spends tier.** The capturer lands at tier 1 (unless my own pieces were in that tower) and anything can recapture it.
- **Stacking on the enemy ("sitting", `=`) keeps tier.** My piece lands at height+1, pins what is beneath, and can only be removed from that tier or higher. Sit when the recapture would come from a lower tier; capture when the haul is two or more pieces.
- **A 2-tower is a mount.** Drops ignore the tier rule, so any piece in hand lands on it at tier 3 in one move. It is also a seat: an enemy tier-2 or tier-3 piece that reaches it becomes a tier-3 piece inside my camp.
- **Line rule.** The front piece of every file or diagonal facing an enemy General or Lieutenant should be a cheap single or a full tower, never a 2-tower.
- **Jumpers at tier 3 cannot be blocked,** because nothing is taller than 3. Best squares:

| Tier-3 piece on (x, r) | Squares hit |
|---|---|
| Cannon | x on ranks r+3, r+4, r+5 (from rank 4: ranks 7, 8, 9) |
| Musketeer | x on ranks r+2, r+3, r+4 (from rank 5: ranks 7, 8, 9) |
| Archer | (x, x±1) at r+2; (x, x±2) at r+3; (x, x±3) at r+4 (assumed) |
| General / Lieutenant | Unlimited lines to the first piece, any height; blockable by a drop |

- **Tier belongs to the square.** A top piece keeps tier 3 only by hopping onto another of my 2-towers.
- **Drop frontier.** One piece on rank r opens every square up to rank r for drops. A piece sitting on rank 9 opens the whole board.
- **Opening geometry.** From ranks 7–9 nothing can hit my rank 1 except sliders on open lines. My rank 2 is hit only by a tier-3 Cannon on rank 7 of the same file. My rank 3 is hit by tier-3 Cannon, Musketeer and Archer from rank 7. The same holds for me against them.

## 2. Mate and safety

**When a check is real.** Only an attacker whose tier is at least the Marshal's tower height gives check. The Marshal's flight squares, and what I need to cover each:

| Flight square | Marshal lands at | Covered by |
|---|---|---|
| Empty | Tier 1 | Any attacker |
| His own single | Tier 2 | Tier 2 or higher |
| His own 2-tower (only reachable from tier 2+) | Tier 3 | Tier 3 only |
| His own tower taller than his tier, or full | Blocked | Nothing needed |

**His defences.** He can move, capture the checker (needs tier at least its height), or interpose against sliders, including by a drop. Against a tier-1 or tier-2 jumper he can raise a tower in its path. A tier-3 jumper check cannot be blocked. So mate is normally delivered by dropping a Cannon, Musketeer or Archer onto a 2-tower, with every flight already covered at the right tier.

**Model mate (twin turrets).** Enemy Marshal on a 3-tower at a9, 2-towers at a8 and b9, a single at b8.
1. I hold `[x,x,C]` on b4. The tier-3 Cannon hits b7, b8, b9.
2. I have `[x,x]` on a5 and play `K*a5`. The tier-3 Musketeer hits a7, a8, a9, so it is check.
3. His flights: a8 lands at tier 3, hit by K. b9 lands at tier 3, hit by C. b8 lands at tier 2, hit by C. Everything beyond is blocked by his own pieces.
4. It cannot be blocked. It is mate unless one of his tier-3 pieces attacks a5.

Six pieces mate a complete corner fortress.

**What makes my Marshal safe.**
- It stands at tier 3 on rank 1, with every neighbour my own piece, so no sliding line reaches it.
- At least one adjacent 2-tower ("perch") lies off its file.
- A Cannon or Musketeer stays in hand for counter-battery.
- Tier 2 already makes it immune to every single piece.
- The Marshal should never capture onto tier 1.

## 3. Piece values (Soldier = 1; my rough estimates)

| Piece | Tier 1 on board | Top of a 3-tower | In hand | Best use |
|---|---|---|---|---|
| G | 6 | 12 | 10 | Crown or sit; best piece at tier 3, fragile at tier 1 |
| L | 5 | 10 | 8 | Same, on diagonals |
| A | 3 | 8 | 6 | Area shell: up to 9 unblockable squares |
| C | 3 | 7 | 6 | File shell; long-range sit onto rank 9 |
| K | 2.5 | 6 | 5 | File shell; counter-battery |
| Y | 3 | 5 | 3 | Home guard (four diagonals, also backward) |
| J | 3 | 5 | 3 | Fortress or mount top |
| R / N | 3 / 2.5 | 4 / 3.5 | 3 | Runners that set the frontier; middle layer |
| S | 2 | 3 | 2 | Guard top or pedestal |
| F / P | 1.5 / 1 | 2 / 1 | 1.5 | Pedestals and blockers |
| T | 1 | 2 | 2 | Pedestal; betrayal if hand matches |

- A buried piece is worth nothing until uncovered, yet dies with its tower.
- Shells (G, L, C, K, A) are worth most in hand, because every 2-tower of mine then threatens every square it could hit.

## 4. Draft

Place 14, keep 11 in hand: G, L, C, K, A, A, Y, Y, N, R, T. The Marshal goes to c1 and climbs into the a1 corner in play.

```
      a       b     c    d     e      f
3     N       .     .    .     N      R
2   [P,S]     P     P    .   [S,J]    .
1   [F,F]   [P,J]   M    .     .      .
```

**Order.** Every prefix is sound, so being cut off early costs nothing essential.

| # | Placement | Purpose |
|---|---|---|
| 1 | `M*c1` | |
| 2 | `P*b2` | Step for the Marshal |
| 3 | `P*c2` | Closes the c-file |
| 4 | `N*e3` | Closes the c1–i7 diagonal; frontier 3 |
| 5–6 | `F*a1`, `F*a1` | Throne |
| 7–8 | `P*a2`, `S*a2` | Perch; closes the a-file |
| 9–10 | `P*b1`, `J*b1` | Perch; closes rank 1 |
| 11 | `N*a3` | Front of the a-file; covers a4, a5 |
| 12–13 | `S*e2`, `J*e2` | Central tier-2 guard and home mount |
| 14 | `R*f3` | Runner |

Then say `done`.

**Why this shape.**
- All towers are on ranks 1–2, behind singles.
- e2 is shielded on its file, and its diagonals end at a6 and i6, short of rank 7.
- Every single is covered by a tier-2 guard: a3 by the Samurai on a2, b2 and c2 by the General on b1, e3 and f3 by the General on e2. A sitter on any of them is recaptured, freeing my piece.

**Draft rules that override the order.**
- After every enemy G or L placement, trace its lines to my Marshal and to my 2-towers. If one is open, block it now with a single. If they move first, an open line to c1 loses at once.
- **As first player:** say `done` only after #14. They can cut me off at any time, which is why the order is prefix-safe. If they keep placing afterwards, re-scan before move 1.
- **Snipe (first player):** if they have two or more pieces on a square that one more placement of mine would hit, load it. They cannot move a tower in the draft and I shoot first. Example: `C*e2` hits e5, e6, e7.
- **As second player:** if they say `done` first, finish all 14. Say `done` myself when complete.
- **Second player, end early:** say `done` the moment they have a 2-tower whose next placement would aim a shell at one of my towers or open a line I cannot block. If they load in the draft they fire on move 1; if I end it first I get a reply.
- **If stacking is not allowed in the draft:** place the bottom pieces on the same squares, in this order: M c1, P b2, P c2, N e3, F a1, P a2, P b1, N a3, S e2, R f3. Add second layers by drops in play, starting with `F*a1`.

## 5. First moves of play

**Priority 0.** Take any tower of two or more pieces a turret can capture. Take the Marshal if they left a line open.

**Moves 1–2: climb.**
1. `c1b2=`. The Marshal steps diagonally onto the single P (tier 1 ≥ height 1) and is now tier 2.
2. `b2a1=`. From tier 2 it steps onto `[F,F]` (tier 2 ≥ height 2), giving `[F,F,M]` at tier 3. Neighbours a2, b1, b2 are all mine.
3. Later, when convenient, `Y*b2` makes a third perch.

**Moves 3–5: forward turret.** Build it on the file of their Marshal or their tallest tower.
1. `e3e4`. The Lancer steps forward. It is covered by the General on e2, whose tier-2 forward reach is e3, e4. Frontier is now rank 4.
2. `N*e4`. The tower is `[N,N]`, immune to singles.
3. `C*e4`. The tower is `[N,N,C]`. The Cannon hits e7, e8, e9 over everything.

On another file x, after `e3e4` play `N*x4`, `T*x4`, then the shell. The base is unprotected for one turn, so scan first.

Then fire, in this order of preference:
- **Capture a tower of two or more pieces,** e.g. `e4e8x`.
- **Sit on a back-rank single and crown it:** `e4e9=` (jump of 5; the Cannon lands at tier 2 on rank 9, frontier 9), then `G*e9`. That gives `[x,C,G]`, a tier-3 General on their back rank that only tier 3 can remove. From there it sits on 2-towers (stays tier 3, pins two) and captures 3-towers.
- **Reload** the mount with the next shell.

**Alternative against flat setups: squat and crown.**
1. `f3f5`. Needs f4 empty.
2. `f5f7=`. Needs f6 empty and a single on f7. The Rider is now tier 2.
3. `G*f7`.

Preconditions: f7 is not N, R or K; no Archer on e7, f7 or g7; no Cannon on f8; no slider line to f5; and nothing of theirs at tier 2 or higher attacks f7.

## 6. Meeting the same ideas

- **Kill bases early.** An enemy single on ranks 4–6 is taken by any safe piece. At height 2, take it with a tier-2 top. If it stands where a shell would bear on files a, b or e, load a counter-shell immediately.
  - Example: they reach height 2 on a6. I play `K*a2`, giving `[P,S,K]`, which hits a4, a5, a6. If they still load a Cannon (check on a1), `a2a6x` takes all three.
  - Mounts: a2 covers the a-file, b1 with the Cannon covers b4–b6, e2 covers e4–e7.
- **Keep one of C or K in hand** while they still hold C, K or A.
- **Sitter on my single:** recapture at once with the tier-2 guard. Example: `a2a3x` leaves `[N,S]`.
- **Loaded turret aimed at my tower:** capture it from tier 3. Otherwise move the top piece away with a threat and concede the pedestal.
- **Unblockable check on a1:** hop to a perch off the line, e.g. `a1b1=`, which keeps tier 3.
- **Enemy G or L at tier 2+ with an open line to one of my 2-towers,** or one of their 2-towers with such a line while G or L is still in their hand: drop a single blocker first.
- **Enemy T on a tower** within diagonal reach of my 2-towers counts as a shell if their hand matches my pieces.

## 7. Converting before the limit

1. **Harvest (to about my move 40).** Use shells only for hauls of two or more pieces or for sits. Reload mounts. Sit on their 2-towers to spike mounts and pin pieces.
2. **Open the board.** Get a sitter onto rank 8 or 9 and crown it.
3. **Disarm.** Count their 2-towers and the shells left in their hand, and remove the mounts first.
4. **Net.** Put one file-gun on each file their throne and perches occupy (the twin-turret pattern). Cover step-up squares from tier 2 or higher. The last move is a drop-check.
5. **Clock.** Never repeat a position when ahead. If I am clearly ahead by about my move 70 with no net, trade down with sits. Pinned pieces cannot move, and a side with no safe move loses.
6. **If behind:** keep the fortress, hold C or K back, kill bases, and play for the draw.

## 8. Every-move checklist

1. Can I mate with a drop-check, or capture the Marshal?
2. Which enemy tops, by tier and reach, hit my towers of that height or lower? Which of their 2-towers plus shells in hand would? Which lines are open to my 2-towers?
3. Which towers of two or more pieces can I capture, and where can I sit safely?
4. Otherwise build: climb, then mount, then shell.
5. Before any capture or advance, check the landing tier and who can recapture it.