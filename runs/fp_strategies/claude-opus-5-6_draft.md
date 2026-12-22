# Gungi playbook (advanced variant)

I traced every line by hand from the rules, not with an engine. Piece values and timing advice are judgement. The legal-move list always overrides this text. Formations are given with the Marshal on the left. Mirror them (a↔i, b↔h, c↔g, d↔f) if you prefer the other side.

## 1. What the tier rules imply

**Attack rule.** A piece on tier t can only touch towers of height ≤ t.
- Ground pieces cannot touch a 2-high tower, and only tier-3 pieces can touch a 3-high tower.
- A piece dropped on an empty square is tier 1, so it never threatens anything on tier 2 or 3.

**Capture or stack.** This is the most important choice in the game.
- `x` on an all-enemy tower removes everything in it, but you land on tier 1, where anything can retake.
- `=` on a tower of height h puts you on tier h+1. Only enemies of tier ≥ h+1 can retake.
- A full tower (3) cannot be stacked on, only captured. The capturer lands on tier 1, so any defender can retake.

**Step rule.** A lone piece of yours on an open line is a *step* for the invader.
- An enemy G on tier 1 can slide in, play `=` and sit on tier 2, where your ground pieces cannot touch it.
- An empty square is safer than a badly guarded single piece.
- Every single needs a **tier-2** guard. Every 2-high tower that can be reached needs a **tier-3** guard.

**Drop zone.** You can drop up to the rank of your most advanced top piece.
- One invader surviving a turn on rank 7 or 8 opens that whole rank to your hand.
- Remove any enemy piece that settles in your half at once.

**Tall towers are targets.** One tier-3 shot can take 3 pieces for 1. These pieces reach rank 7 from rank 3 (4 squares):
- N, R, K, A and Y on tier 3
- C on tier 2 or 3
- G and L on any tier

Only C on tier 3, G and L reach rank 8.

## 2. Mating patterns

**The Kiss (main pattern).** The enemy Marshal is on its back rank, tier 1, at e9. Your G, L or J stands on e8 at **tier 2 or higher**.

| Piece on e8, tier 2 | e9 | d9, f9 | d8, f8 |
|---|---|---|---|
| G | forward | diagonal (reach 2) | sideways |
| L | forward (reach 2) | diagonal | sideways |
| J | forward | forward-diagonal | sideways |

- The Marshal cannot capture on e8 (tier 1 against height 2), and nothing can be interposed.
- Stepping onto a friendly single only lifts it to tier 2, which is still capturable.
- It is mate unless a tier-2+ defender can take e8 (tier 3 if your piece is on tier 3).
- S and N miss d8 and f8. F misses d9 and f9.

**Ways to reach the Kiss**
1. **Slide in.** With G e2, e3–e7 empty and a single enemy piece on e8, `e2e8=` is mate on the spot.
2. **Diagonal.** With L i3 and h4, g5, f6, e7 empty, a single on d8 and the Marshal on d9, `i3d8=` is mate.
3. **Drop.** If your own piece survives on e8, `J*e8` on top of it is mate. G or L also works.
4. **Protected tier-1 Kiss.** G, L or J on e8 at tier 1, guarded by another piece, also mates. It fails if the Marshal can step onto a friendly single and reach tier 2.

**The General's invasion.** Enemy Marshal e9, e8 empty, a single on e7 with no tier-2 guard, your G on an open e-file.
1. `e2e7=` puts G on tier 2 with check. It covers e8, d8, f8, c9 and g9.
2. If they interpose on e8, `e7e8=` is a Kiss and mate.
3. If the Marshal goes to an empty d9, play `N*d7` if d7 is empty.
   - N hits d8, d9, c8 and e8. G hits d8, c9, e8 and e9. Every flight square is covered.
   - If they interpose on d8, `e7d8=` is a Kiss and mate.
   - It fails if they can capture d7, or if the Marshal can step onto a friendly single on c8, c9 or e9, unless G covers that square.
4. If the Marshal goes to f9, mirror this with `N*f7`.

**What makes a Marshal safe**
- **Tier 2** (one move) makes it immune to every drop on an empty square.
- **Tier 3** (two moves) means only tier-3 pieces can capture it, and it can capture adjacent invaders of any height.
- A Marshal on tier t can step onto friendly towers of height ≤ t (not full ones), so friendly singles are escape steps, not a smother.
- Never leave a single directly in front of a ground Marshal on an open line.
- The corner is best because it has only 3 neighbours and the fewest squares from which jumpers can hit it.

**Beating a tier-3 Marshal.** You need tier-3 attackers, usually two.
- Strip its shield first.
- Build the attacking tower from **your own** pieces. If the Marshal captures it, the whole tower vanishes and the Marshal falls to tier 1, where any guard of yours can take it.

## 3. Piece values (judgement)

| Piece | Value | Best use |
|---|---|---|
| G | 10 | Open file towards their Marshal; Kiss |
| L | 9 | In hand until a diagonal opens; Kiss |
| J | 6 | Best guard on tier 2–3; drop-mate piece |
| C | 5 (8 on tier 3) | Only jumper reaching rank 8 from rank 3 |
| A | 5 | Tier-3 siege; blocked only by taller towers |
| N, R, Y, K | 4 | Invaders and follow-up drops; K for siege |
| S, F | 3 | Tower bodies, Marshal's neighbours |
| T | 3 | Worth more when your hand matches nearby enemy types |
| P | 1–2 | Buried bodies and guarded blockers |

- A buried piece does nothing until uncovered, so bury P and S. In an attacking tower, order the pieces as a magazine: when the top one fires, the next becomes active.
- A piece in hand cannot be captured and can appear anywhere in your drop zone. Keep about 8, including L, N and one shooter.

## 4. The draft

First check whether the list lets you place onto your own pieces.

### Formation "Corner Keep" (17 placed, 8 in hand)

```
rank 3:  .    P     P    N      .   [N A C]  .  .  .
rank 2:  F   [S J]  .   [S R J] G    .       .  .  .
rank 1: [P P] M     F    .      .    .       .  .  .
         a    b     c    d      e    f       g  h  i
```
Towers are listed bottom to top. Hand: L, N, R, Y, Y, A, K, T.

**Why it holds**
- J b2 (tier 2) guards a2, a3, b3, c3 and c2.
- J d2 (tier 3) guards c3, d3, e3, e2 and, through empty c2, **b2 at tier 3**.
- b3 closes the b-file, c3 closes the long diagonal to b2, and d3 closes the diagonal d3–c2–b1.
- If G plays `=` on b3, J b2 captures it. If G comes down the a-file onto a2, J b2 captures it sideways.
- G e2 guards f3 diagonally.

**Order**
1. `M*b1`
2. `P*b3`
3. `S*b2`
4. `J*b2`
5. `N*d3`
6. `P*c3`
7. `S*d2`
8. `J*d2`, or `R*d2` then `J*d2` for the 3-high version. J must end on top.
9. `F*c1`
10. `F*a2`
11. `G*e2`
12. `P*a1` twice
13. `N*f3`, `A*f3`, `C*f3`

**Adjust to the enemy**
- Put G on their Marshal's file if a Kiss or invasion is possible there. Keep it guarded.
- Put the C tower on the file of their best 2- or 3-high tower on rank 8, on a square one of your pieces guards.
- If they have a tier-3 C on the d-file, keep d2 at height 2 or less, or move that tower.

### As first player
- They can end the draft at any moment, but I assume you then move first. Stay sound after every placement, and close lines to your Marshal first.
- **Do not say `done` early.** It gives them free placements. Say it only when complete, or when any further placement would hurt you.
- A 3-high launcher on rank 3 is acceptable because you should fire first.

### As second player
- You control the end of the draft, so nothing can hit you until you say `done`.
- Put the launcher on f2, not f3. There only a tier-3 C, G or L can reach it, and G e2 guards it.
- If they say `done` first, keep placing until the formation is complete.

**Audit before saying `done`.** Assume they move next and check each item:
1. Can any G or L line reach my Marshal?
2. Can G or L land beside my Marshal with `=`?
3. Is every reachable single guarded by tier 2+, and every reachable 2-high tower by tier 3?
4. Can a tier-3 shooter take a 2- or 3-high tower of mine?

If all are clean, say `done` when they have an unfinished launcher or an unguarded step. Ideally do it **before** their C reaches tier 3.

### If stacking is not allowed in the draft
- Nobody starts with a tier-2 guard, so the first G or L `=` onto a single cannot be retaken. As first player, look for it immediately.
- As second player, place M b1, F c1, P b3, P c3 and N d3, and leave b2 **empty**.
- If G plays `=` on b3 with check, answer `b1c1=`. G on b3 covers b2, b1, a2, c2 and d1, but not c1.
- Use your first quiet moves to build a tier-2 J.

## 5. First moves of the play phase

Take the first item that applies:
1. Capture the Marshal, Kiss, or start the General's invasion.
2. **Cannon shot.** With C on tier 3 at f3 and a 2- or 3-high tower on f8, `f3f8x` (5 squares, jumping) wins 2 or 3 pieces for 1. A on f3 becomes active on tier 2.
3. **Safe invasion.** Play `=` onto an enemy piece that no tier-(h+1) enemy covers. Next turn, drop beside it or on top of it.
4. **Lift the Marshal.**
   - `b1c1=`: onto F, now tier 2.
   - `c1a1=`: two squares sideways through the vacated b1, onto [P P], now tier 3.
5. **Siege tower.** `d3d5` (d4 and d5 empty), then `R*d5`, then `K*d5`.
   - K on tier 3 hits d7, d8 and d9, and only tier-3 pieces can remove it.
   - Start only if they cannot take d5 while it is 1 or 2 high.
   - Moving N off d3 opens the diagonal to b1, so lift the Marshal first.

**Meeting the same ideas**
- **An invader on your piece:** retake at once with a high enough tier, which also frees your buried piece. If you cannot, move the Marshal up a tier or away first. Do not just add a second piece in front of it: a tier-2 G can stack on that too and Kiss from tier 3.
- **A siege tower:** hit it at height 1 or 2. At height 3 you need a tier-3 piece.
- **A distant line check:** interpose away from the Marshal, on a guarded square. An adjacent single invites the Kiss.
- **A, C or K checks:** ordinary blocks fail. Capture the shooter, move, or use a tower taller than it.

**Tactician.** Drop T diagonally behind an enemy piece whose type you hold. For example, with T d6, an enemy N on e7 and N in your hand, `d6e7=^1` (copy the exact form from the list) leaves [N T], both yours.

## 6. Converting an advantage

- **Trade when ahead.** Captured pieces never return, so each even trade reduces their guards. Trade off their tier-2 and tier-3 guards first.
- **Then invade** where no guard of the needed tier remains, and drop G, L or J for the Kiss.
- **Clock.** Assume the 200 moves count both sides, so about 100 are yours.
  - By move 40: Marshal lifted, first outpost on rank 5.
  - By move 100: a tier-3 siege piece or an invader in place.
  - From move 140: prefer forcing moves and captures to quiet improvement.
- **Repetition.** When ahead, change the plan before a position occurs a third time. When losing, aim for the fourth.

## 7. Checklist for every move

1. Can I capture the Marshal or mate? Check every `=` and drop next to it.
2. What are their Kiss squares, line checks and `=` landings after my move?
3. Does the piece I am moving uncover a line or abandon a guard duty?
4. For each capture, compare `x` with `=`: which enemy tiers can retake?
5. Am I leaving a tall tower in range of a tier-3 shooter?
6. Does an enemy piece extend their drop zone into my camp? Remove it.
7. If nothing is urgent: lift the Marshal, add a tier-2 or tier-3 guard, or advance a guarded outpost.