I checked this by hand from the rules, with no engine. Piece values and timing are judgement.

## What I corrected

**Rule and sequence errors**
- **General's invasion:** the `N*d7` follow-up fails only if the Marshal can step onto a friendly single on c8, or if d7 can be captured. The General already covers c9 and e9. With a single on d8, `e7d8=` is the right move instead.
- **Landing tier:** a piece's tier after `=` depends only on the tower's height, not on where it came from. The "Kiss from tier 3" warning applies only if you make the blocker 2-high.
- **Jumpers:** A, C and K are all blocked by towers taller than themselves. The draft implied this was special to A.
- **Turn order:** the rules don't say who moves first after the draft. The playbook now marks this as an assumption.

**Where the old formation broke**
- **Open flank:** an enemy G could slide down the g, h or i file to rank 1, where G e2 could not reach it. It then threatened `=` on c1, a check that no piece could retake. That entry also opened every rank to enemy drops.
- **Cannon targets:** a tier-3 C drafted on rank 7 hits ranks 2–4. The 3-high d2 and f3 towers each offered it three pieces for one.

**What I changed**
- The second guard tower is now on rank 1, out of reach of every drafted jumper, and G guards rank 1.
- The Marshal's only empty neighbour is c2, which both J guard.
- The remaining tall tower, b2, now has a timing rule against C.
- I added two attacking ideas: placing C late against a tower that can no longer move, and entering on the flank with G followed by a drop-mate.

<playbook>
# GUNGI PLAYBOOK (advanced)
Hand-analysed. The legal-move list overrides this. Mirror a↔i, b↔h, c↔g, d↔f if useful.

## Core facts
- Tier t touches only towers of height ≤ t. A drop on an empty square is tier 1 and cannot hurt tier 2+.
- `=` on height h puts you on tier h+1; only tier ≥ h+1 can retake. `x` on an all-enemy tower lands you on tier 1; anything can retake.
- A reachable single needs a tier-2+ guard. A 2-high tower reachable by tier-2+ enemies needs a tier-3 guard. Empty beats badly guarded.
- You may drop up to the rank of your most advanced top piece. One surviving invader opens their camp to your hand, and the reverse.
- From rank 3, tier-3 N, R, K, A, Y reach rank 7. Tier-3 C hits 3–5 ahead (rank 8). Your rank 1 is safe from all drafted jumpers; rank 2 fears only C.

## Mates (enemy Marshal e9, tier 1)
- **Kiss:** G, L or J on e8 at tier 2+ is mate unless a defender of sufficient tier takes it. Get there by sliding `=` onto a single on e8, or by dropping onto your own surviving piece there.
- **Guarded Kiss:** G, L or J on e8 at tier 1, guarded. Fails if any piece can take it or the Marshal can step onto a friendly single.
- **Flank entry:** G slides up an open file to i8 with f8–h8 empty. Next `L*e8`, guarded by G, is a Guarded Kiss.
- **Invasion:** e8 empty, single on e7 without a tier-2 guard: `G e7=` is check.
  - Block on e8: `e7e8=` mates.
  - Marshal to d9: `N*d7` mates unless d7 can be taken or a friendly single stands on c8. If a single is on d8, play `e7d8=`. Mirror for f9.

## Draft formation
Towers are bottom→top.
```
3:  .     .      P   N    .
2:  F  [P S J]   .   .    .
1: [P P]  M      F  [S J] G
    a     b      c   d    e
```
Order:
1. `M*b1`
2. `P*b2`
3. `S*b2`
4. `N*d3`
5. `S*d1`
6. `J*d1`
7. `F*c1`
8. `P*c3`
9. `J*b2`
10. `F*a2`
11. `P*a1`
12. `P*a1`
13. `G*e1` (use f1 if their G faces the e-file)

Hand: L, N, N, R, R, Y, Y, A, A, C, K, T. Keep L and at least one N in hand.

Why it holds:
- J b2 guards a2, a3, b3, c3, c2.
- J d1 guards c1, c2, d3, e1, f1, f3.
- G guards rank 1 to the right.
- c2 is the Marshal's only empty neighbour.

If the draft list has no stacking: singles M b1, F c1, P b3, P c3, N d3, G e1, with b2 empty. Then build [S J] on d1 first.

### Cannon pad (after the 13)
Pads: d3 [N A C], c3 [P A C], f3 [N A C]. All are guarded. Choose the file where they have a 2–3-high tower on rank 7 or 8. Place C last, since placed towers cannot move away.

### First player
- They can end the draft at any time. Presumably you then move first; repair the biggest hole or strike.
- Wait for their tall tower, then build the pad and fire on move 1.
- Don't say `done` early; it gives them free placements. Say it when any further placement would hurt.
- If a tier-3 C ends up on b7, use move 1 to play `b2a2=` or `b2c3=` with J, unless you have something stronger.

### Second player
- Assume they move first after your `done`.
- Put J on b2 only if b7 is under 2-high or their C is already placed elsewhere. If they then make b7 2-high with C in hand, say `done` at once.
- If a tier-3 C already stands on b7, put that J on a2 instead.
- Build no 3-high tower on rank 3 that a tier-3 enemy can hit.
- Before `done`, check: no line to b1; no unguarded `=` landing; no tall tower in C range. Then stop, ideally while they have an unfinished pad or unguarded single.
- If they say `done`, finish the formation, then aim C.

## Opening play, first that applies
1. Mate, Kiss, Invasion or Flank entry.
2. C takes a 2–3-high tower if you gain value even when retaken.
3. `=` onto a piece no higher-tier enemy covers; next turn drop beside it or on it.
4. Lift the Marshal: `b1c1=` (tier 2), then `c1a1=` (tier 3, through empty b1). Only tier-3 pieces can then take it.
5. Siege on the file of their Marshal or best tower: `N*e3`, `e3e5` (guarded by G e1), `R*e5`, `K*e5`. Tier-3 K hits e7, e8, e9. Go only if they can't profitably hit e5 at height 1–2.

Keep d3 and c3 filled until the Marshal is lifted.

## Defence
- Invader on your piece: retake at once with sufficient tier. If impossible, move the Marshal.
- Enemy G or L in your half: capture or chase it immediately; it opens their drops.
- Line check: block away from the Marshal on a guarded square. An adjacent unguarded single invites the Kiss.
- A, C, K checks: take the shooter, move, or block with a tower taller than its tier.
- If one J must guard two attacked points, add a guard before they strike.

## Values
G10 L9 J6 C5 (8 on tier 3) A5 N/R/Y/K4 S/F/T3 P1–2. Bury cheap pieces.

T: stacking diagonally forward onto an enemy type you hold in hand, use `^` to convert it.

## Converting
- Ahead: trade, removing tier-2/3 guards first, then invade. Avoid a third repetition. Behind: seek a fourth.
- Against a tier-3 Marshal, use two tier-3 attackers on towers of your own pieces.
- Assume 200 moves counts both sides. Marshal lifted by about 15, outpost by 40, forcing play from 140.

## Every move
1. Can I mate? Check every `=`, and every drop near their Marshal.
2. After my move, what are their checks, `=` landings and drops?
3. Does this piece leave a guard duty or open a line?
4. `x` or `=`: who can retake at that tier?
5. Is any tall tower of mine in tier-3 range?
6. Is their drop zone inside my camp?
7. Nothing urgent: lift, add a guard, or advance a guarded outpost.
</playbook>