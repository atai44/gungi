## What I corrected

**Rule errors**
- **Marshal reach.** Every tier adds reach for the Marshal too, so a tier-3 Marshal moves and captures up to 3 squares along open lines. The draft counted only adjacent flight squares; mate nets must cover the longer ones and keep turrets out of his reach.
- **Capture economics.** A capturing shell lands at tier 1 and is usually retaken, so "capture any 2-tower" often loses the shell for two cheap pieces. Sitting on a 2-tower instead keeps tier 3 and pins both pieces.
- **Labelling.** The guards on b1 and e2 are Major Generals (J), not Generals.

**Holes found playing the opponent**
- **Open diagonal h9–a2.** It ran straight to my [P,S] perch, so a tier-2 Lieutenant could sit there as a tier-3 piece beside my Marshal. A Lancer on b3 now blocks it.
- **`Y*b2` perch.** It would have put a 2-tower at the front of the long diagonal. It is dropped; a Spy on c3 closes that diagonal instead.
- **Central tower on e2.** A tier-3 Cannon built on e7 could sit on it and pin it for good, and I had no tier-3 answer. It moves to e1, since no jumper reaches rank 1 from their camp, and the Rider moves to g3 so the guard still covers it.
- **Saying `done` as first player.** It gives the second player unlimited free placements, so I now place 17 before stopping.
- **Turret build.** The old three-move build on e4 passed through an exposed step. The middle layer is now placed in the draft on e3, so one drop arms it.

**Checked and kept:** the two-move climb, the jumper ranges, the twin-turret mate and the guard coverage of every single.

**Still unverified:** draft stacking, who moves first, the tier-3 Archer pattern, and how the 200 moves are counted.

<playbook>
# GUNGI PLAYBOOK (advanced, 3-high towers)

**Verify on the legal list:** (a) Draft stacking: at placement 3, are drops onto b2 offered? If not, use Flat draft. (b) Who moves first after the draft; until known, assume they do. (c) If a listed placement is missing, put T or Y there.

## Laws
- Capturing or stacking needs my tier ≥ target height. Singles cannot touch 2-towers; only tier 3 touches 3-towers.
- A capture lands me at tier 1, usually retaken: the haul must outvalue my piece.
- Sitting (`=`) keeps height. On an enemy 2-tower I become a tier-3 piece pinning two; on a single, a tier-2 mount.
- My 2-tower is a mount (any drop on it is tier 3 at once) but also a seat for enemy tier-2+ pieces. Front every open file/diagonal leading to it with a single or a full tower.
- Each tier adds 1 reach, Marshal included: a tier-3 Marshal moves and captures 3 along open lines.
- Tier-3 jumpers are unblockable. From rank r: C hits r+3..r+5, K hits r+2..r+4 on its file; A hits file 0/±1 at r+2, 0/±2 at r+3, probably 0/±3 at r+4.
- Same-file duel: whoever loads first wins; a loaded turret stops the facing 2-tower loading.
- Drops reach my most advanced top piece's rank.
- Values: G 6, L 5, A C J Y R 3, N K 2.5, S 2, F T 1.5, P 1. G L C K A double on a 3-tower and are best in hand. Pedestals cheap.

## Draft (towers bottom-first)
```
3   N     N    Y   .    [N,T]  .   R
2 [P,S]   P    P   .     .     .   .
1 [F,F] [P,J]  M   .   [S,J]   .   .
    a     b    c   d     e     f   g
```
1 `M*c1` 2 `P*b2` 3 `P*c2` 4 `N*e3` 5 `F*a1` 6 `F*a1` 7 `P*b1` 8 `J*b1` 9 `N*a3` 10 `N*b3` 11 `P*a2` 12 `S*a2` 13 `S*e1` 14 `J*e1` 15 `R*g3` 16 `Y*c3` 17 `T*e3`, then `done`.
Hand: G L C K A A Y R.

- Skip 17 if an enemy tier-2+ top bears on e3 (c on e7, g/l line, tier-3 anything).
- Guards that retake sitters: a3, b3 by S a2; b2, c2 by J b1; c3, e3, g3 by J e1 (keep d2, e2, f2 empty). b3 shuts diagonal h9–a2; c3 shuts i9–a1; e3 shuts i7–c1.
- After every enemy G/L placement trace its lines to c1 and my 2-towers; block with a single immediately.
- **First player:** my `done` gives them unlimited free placements, so place all 17 first. Re-scan before move 1; if anything tier-2+ bears on e3, play `C*e3` at once.
- **Second player:** I alone end the draft. Finish 17 even after their `done`. Then, if C on e3 (hits e6–e8) would hit a tower of theirs and no tier-3 piece of theirs hits back, place it before `done`.
- **Flat draft:** M c1, P b2, P c2, N e3, F a1, P b1, N a3, N b3, P a2, S e1, R g3, Y c3. In play: `c1b2=`, `F*a1`, `b2a1=`, `J*b1`, `S*a2`, `J*e1`.

## Opening
1. `c1b2=` (tier 2), then `b2a1=` (tier 3). If unlisted, a line is open: block it first. Nothing else goes on b2.
2. Turret: `C*e3` gives [N,T,C] hitting e6, e7, e8. On another file: guarded single to rank 3–4, drop R, then shell (K wants rank 4–5). Never leave a 2-tower where an enemy tier-2+ top reaches it: load at once or don't build.
3. Use it, in this order:
   - Capture a tower holding G, L, C, K or A, or any 3-tower.
   - Sit on a 2-tower no enemy tier-3 piece (or mount plus hand shell) hits: tier-3 outpost, deep frontier.
   - Sit on a single no enemy tier-2+ top attacks, then crown it with G/L/K/A.
   - Runner: `g3g5`, `g5g7=` onto a single, `G*g7`; same attacker test for g5 and g7.
   - Otherwise stay loaded (it forbids their stacking there) and build a second turret on their Marshal's file.

## Defence
- Sitter on my single: retake at once with the tier-2 guard.
- Enemy piece on ranks 4–6: capture while single (N a3/b3 cover a4, a5, b4, b5, c4; Y covers b4, d4). At height 2, load the mount that hits it: a2 (K a4–a6, C a5–a7); b1 (C b4–b6, K b4–b5); e1 (C e4–e6, K e4–e5, A c4/e4/g4, b5/e5/h5).
- Squares that can check a1: a3–a6, b3, c4, d5. No enemy 2-tower may stand there.
- Keep C or K in hand while they hold a shell. Never park G/L on a tower a loaded turret or open line hits.
- Loaded turret aiming at my tower: capture it from tier 3; else move my top piece away with a threat.
- Check on a1: capture the checker; else hop to b1 or a2, whichever is off the line. Marshal never captures onto tier 1 next to enemy pieces.

## Mate
- Only tier ≥ his tower height checks. Flights: every square within his tier's reach along open lines. Empty square: anything covers. His single: tier 2+. His 2-tower: tier 3.
- Pattern: a tier-3 C/K on each file his throne and perches occupy; last move is a drop-check onto my mount. First confirm no tier-3 enemy (his Marshal within 3 included) captures the checker.
- No safe move loses: pin his pieces by sitting.

## Clock
Outpost in ranks 7–9 by my move 40. Never repeat when ahead. If behind: hold the fortress, kill bases, draw.

## Every move
1. Can I mate by drop-check? Is my Marshal's line or perch at risk?
2. Threats: for each enemy top at tier t, which of my towers of height ≤ t does it reach? For each enemy 2-tower plus hand shell, what would it hit? Any open line to my 2-towers?
3. Gains: profitable captures, safe sits, enemy 2-towers I can out-load.
4. Else build: climb, mount, shell, second turret.
5. Before moving: landing tier, who retakes, and what the move unblocks (d2/e2/f2 guard lines, a3/b3/c3 blockers).
</playbook>