# Gungi Playbook (advanced variant: 3-high towers, Marshal may stack, draft start)

## 0. Conventions and things to confirm in the first game

- **Coordinates are from my side.** Rank 1 is my back rank and I move toward rank 9. Enemy "forward" is down. To mirror any enemy formation into my view, swap files a↔i, b↔h, c↔g, d↔f (e stays), and map rank r to rank 10−r.
- **Tower notation in this playbook is bottom→top.** For example, d1 [P,P,M] is a Marshal on two Soldiers. "Height" is the number of pieces in a tower. A top piece's **tier** equals the height of its tower.
- **Assumptions to confirm from the legal-move list:**
  1. Whether draft placements can go on my own pieces (stacking during the draft). Plan A below assumes yes; Plan B covers no.
  2. That the first drafter moves first in play.
  3. That multi-step moves (Rider 2F, Lancer 2F, Spy 2-diagonal) slide and are blocked like other sliding moves.
  4. That a tier-3 Archer adds (0,+4) and (±3,+4).
  5. That a drop onto my own piece is written like `N*f4`.
  6. **Betrayal (`^`)** semantics are unclear. After the first betrayal by either side, compare the hands to see where the swapped pieces went. Until then, treat betrayal as "capture that keeps the tower height".

---

## 1. What the tower rules really mean

**Height is both armour and weapon.** A piece on a height-h tower can capture or stack only on towers of height ≤ h. It can be captured only by enemy pieces of tier ≥ h.

What can and cannot be attacked:
- **Tier-1 pieces cannot touch any 2-tower.** Early on, when nearly everything is tier 1, any 2-tower is untouchable.
- **The top of a 3-tower** can only be captured by tier-3 pieces. Nobody can stack on it because it is full, so it also cannot be betrayed.
- **Buried pieces** cannot be attacked one at a time. When a tower is captured, every piece of the victim's colour in it dies, including the middle ones.
  - So my own 3-tower is "three pieces in one basket" against an enemy tier-3 attacker.
- **Nothing ever stacks on a Marshal**, so the Marshal is always a top piece. A Marshal at height h can only be attacked by enemy pieces of tier ≥ h.
  - A tier-3 Marshal can only be checked by tier-3 enemy pieces.

**Capturing spends height.**
- The capturer lands on a tower that holds only its own side's leftover pieces, so it is usually at height 1 afterwards. A tier-3 G that takes a defended single is simply traded off.
- **Exception:** if the captured tower holds my buried pieces, I land on top of them and keep height. Recapturing an enemy piece that stacked on my piece is "free height".

**Stacking keeps or gains height.**
- Stacking on an enemy piece pins it and raises me by one. The cost: if they capture my top, their piece is freed and their capturer lands high.
- Rule: **capture for material, stack for height.** Next to a low Marshal, stacking is usually the stronger choice.

**Drops are the cheap way to gain tier.**
- A drop onto my own top piece needs no tier and gives an instant +1 height.
- A **pad** is my own 2-tower. Dropping G, L or a jumper on a pad creates a tier-3 piece in one move, anywhere within my drop zone.
- When a tier-3 top piece moves away, the pad stays behind and can be reused.

**Drop zone.**
- I may drop up to the rank of my most advanced top piece. One safe advanced piece opens that entire rank for drops.
- Killing the enemy's most advanced piece shrinks their drop zone.
- A pad is always inside my own drop zone, because its top piece sits on that rank.

**Jumpers (Archer A, Cannon C, Musketeer K)** pass over towers no taller than their tier.
- At tier 3 they are unblockable. Nothing is taller than 3.
- Interposing with drops stops sliding pieces but never a tier-3 jumper and never a contact (adjacent) attacker.

**The intruder problem.**
- An enemy piece that stacks on one of my singles becomes tier 2 and is immune to all my tier-1 pieces.
- Answer it by capturing with a tier-2+ piece (I land on my own buried piece, at height 2).
- Or drop onto an adjacent own piece to create a tier-2 attacker, then take it.

---

## 2. Marshal safety and how mates actually happen

To check a Marshal of tier t, the attacker needs tier ≥ t. The defender's answers are:
- capture the checker (needs tier ≥ the checker's height);
- interpose against slides only (drops can do this);
- move the Marshal, including climbing onto an own tower of height ≤ its tier.

**Safety ranking, best to worst:**
1. Tier-3 Marshal with an adjacent spare 2-tower (twin keep) and a keeper.
2. Tier-3 Marshal on a single tower.
3. Tier-2 Marshal.
4. Tier-1 Marshal.
5. Tier-1 Marshal standing next to its own 2-towers. This is the worst case: it cannot climb them (1 < 2), and the enemy can stack on them to make a tier-3 checker.

**What threatens a tier-3 Marshal:**
- Sliding G or L checks from tier 3. These are interposable with drops, so they are harmless while the defender holds pieces in hand.
- Real dangers:
  - an adjacent tier-3 piece;
  - a **tier-3 jumper**.
- **Battery squares** for a Marshal at (x,y), from the attacker's side:
  - Cannon: same file, 3–5 squares ahead of it.
  - Musketeer: same file, 2–4 ahead.
  - Archer: (x,±2), (x±1,±2), (x,±3), (x±2,±3), (x,±4), (x±3,±4), counted toward the Marshal.
- **Danger map for my Marshal on d1:** d3, d4, d5, d6, c3, e3, b4, f4, a5, g5.
- **Danger map on c1:** c3, c4, c5, c6, b3, d3, a4, e4, f5.
- **Squares that hit both d1 and c1:** c3 and d3 (archer).
- Any enemy 2-tower on one of these squares, while they hold C, K or A in hand, is an emergency. One drop turns it into an unblockable check.

**Mate pattern 1 – "Lid" (verified).**
- Position:
  - Enemy: m e9 (tier 1), d9 [p,f], f9 [p,s].
  - Mine: f7 [x,R] (R tier 2), G e5, L g5.
  - Empty: d8, e8, f8, e6, e7, f6.
- Move `f7f9=`:
  - R at tier 2 has forward reach 3; f8 is empty.
  - f9 has height 2 ≤ 2 and is not full, so the stack is legal.
  - R is now tier 3 on [p,s,R]. Its sideways reach 3 hits e9: check.
- Why it is mate:
  - The Marshal (tier 1) cannot take a height-3 piece.
  - There is nothing to interpose against an adjacent attacker.
  - d9 has height 2, so the Marshal cannot climb it.
  - d8 is covered by L (g5-f6-e7-d8), e8 by G (e6, e7 empty), f8 by R moving back.
- Mate unless the enemy has a tier-3 piece that can reach f9.
- Lesson: an enemy's own 2-tower next to their unclimbed Marshal is my launch pad.

**Mate pattern 2 – "Stack, don't capture" (verified).**
- Position:
  - Enemy: m a9 (tier 1), p b9; a8 and b8 empty.
  - Mine: b7 [x,R] (tier 2), G h8 with c8–g8 empty.
- Move `b7b9=`: R is now tier 2 on [p,R], and its sideways reach 2 checks a9.
- Why it is mate:
  - The Marshal cannot take a height-2 piece.
  - a8 and b8 are covered by G along rank 8; b8 is also covered by R.
  - There is no own piece next to the Marshal to climb.
- Contrast: `b7b9x` leaves R at height 1 on an unprotected square, so the Marshal simply takes it.

**Cracking a tier-3 keep: eviction by double battery.**
- A tier-3 C/K/A on a battery square forces the Marshal off its tower.
- If it shuttles to a spare pad, a second jumper battery covering that pad (with the first still covering the old tower) leaves only moves that drop it to tier ≤ 2.
- Then use patterns 1 and 2.

**Stalemate also wins.** If the enemy has no legal move that keeps their Marshal safe, they lose. Late in the game, with their hand empty and pieces boxed in, this can happen without a check.
- I always keep at least one piece in hand so I always have a quiet drop.

---

## 3. Piece values (rough, Soldier = 1)

| Piece | On board, tier 1 | On top of a 3-tower | In hand | Notes |
|---|---|---|---|---|
| G | 9 | 11 | 10 | Best tier-3 sniper. Drop it on a pad. |
| L | 7 | 9 | 8 | Anti-battery sniper from f3/g3 at tier 3. |
| Y Spy | 4 | 6 | 4 | Reach 4 diagonally at tier 3. |
| J | 4 | 6 | 4 | Best keeper at tier 2. |
| R Rider | 3.5 | 5 | 3.5 | 2F sliding, good for advancing. |
| N Lancer | 3 | 4.5 | 3 | Pad fodder and frontier advancer. |
| F Fortress | 3 | 4.5 | 3 | Defender. |
| S Samurai | 2.5 | 4 | 2.5 | Climb step. |
| A Archer | 2.5 | 6 | 4 | Unblockable at tier 3. |
| C Cannon | 2 | 6 | 4 | Tier 3 from 3–5 squares away: the fortress breaker. |
| K Musketeer | 1.5 | 4 | 3 | Tier-3 battery from 2–4 away. |
| T Tactician | 2 | 3.5 | 3 | Betrayal needs matching pieces in hand. |
| P Soldier | 1 | 3 | 1.5 | Ideal tower base. |

- Any buried piece is worth about 1 as fuel, so bury P, S and N, never G, L or jumpers.
- When capturing a tower, add up all enemy pieces in it.
- **Keep G, L, C, A, A and K in hand from the draft.** They gain most from being dropped onto pads, and pieces in hand can never be captured.

---

## 4. Draft plan

**Formation "Twin Keep", my view, 14 placements.**
```
     a  b  c    d    e  f  g  h  i
 3   .  .  .    .    .  J  N  .  .
 2   .  R  F   [P,J] S  F  R  .  .
 1   .  .  [P,S][P,P] M  .  .  .  .
```

**Order** (Marshal first; castle pieces first; flexible front pieces last so I can react):
1. M e1
2. P d1
3. P d1
4. S e2
5. P d2
6. J d2
7. F c2
8. P c1
9. S c1
10. F f2
11. R b2
12. R g2
13. J f3
14. N g3
15. Then `done`.

**Hand: G, L, N, N, Y, Y, C, A, A, K, T (11).**

**Every piece is defended.**

| Piece | Defended by |
|---|---|
| b2 R | c2 F, c1 S (tier 2, forward-diagonal) |
| c2 F | b2 R, c1 S, d2 J |
| d2 tower | c2 F, c1 S, M |
| e2 S | f2 F, d2 J (tier-2 sideways), M |
| f2 F | e2 S? no — e2 S has no sideways move; defended by g2 R and, once M has left e2, e2 is irrelevant here; also by d2 J? no — see note |
| g2 R | f2 F |
| f3 J | f2 F, e2 S |
| g3 N | g2 R, f3 J |

Note on f2 F: its defenders are g2 R (sideways) and, after the Marshal's climb, the Marshal is not adjacent. Keep g2 R in place while f2 F stands there, or treat f2 F as singly defended.

**Lines into the Marshal are blocked:**
- e1: blocked by e2, d2 and f2.
- After the climb, d1: blocked by c2, d2 and e2.
- I keep no singles on danger squares.

**Mirror.** If the enemy's tier-3 sliders or pads aim at my left side, build the mirror:
- f1 [P,P], g1 [P,S], f2 [P,J], e2 S, g2 F, d2 F, h2 R, c2 R, d3 J, c3 N.
- Climb with `e1e2=`, `e2f1=`.

**Plan B (draft stacking not allowed), 11 placements.**
- Place: M e1, P d1, P d2, P c1, S e2, F c2, F f2, R b2, R g2, J f3, N g3.
- Hand: P, J, S plus G, L, N, N, Y, Y, C, A, A, K, T.
- In play:
  1. `P*d1`
  2. `e1e2=`
  3. `e2d1=`
  4. `J*d2` (keeper)
  5. `S*c1` (escape pad), when time allows

**When to say done.**
- Place about 14 pieces (11 under Plan B). Pieces in hand are safe and flexible, and the empty middle ranks make draft tempo less valuable.
- **As first player:** say `done` once the formation is complete. Before that, check that the opponent's placements have not created a free capture for them.
- **As second player:** my `done` ends the draft at once.
  - End it as soon as my formation is complete.
  - Before ending, verify that with the first player to move, none of my top pieces can be won.
  - Check that no enemy tier-2+ G stares down the e-file (it would make `e1e2=` illegal).
  - Check that no enemy tier-3 piece faces one of my towers on an open line.
  - If the first player said done early, finish my formation, adapt to their castle side, then say done.

**Deviations.**
- Never put a single on an open line to an enemy tier-3 G or L unless it is defended.
- If the enemy places jumpers or G/L on the board, they are easier to target than if held in hand.

---

## 5. Opening play

**Moves 1–2: climb.**
- `e1e2=`: M (tier 1) stacks on the height-1 S and becomes tier 2.
- `e2d1=`: diagonal step onto d1 [P,P] (height 2 ≤ tier 2); the Marshal is now tier 3.
- Now only tier-3 enemy pieces can check it.
- If an enemy tier-2+ G sees e2 along an open e-file, first put a blocker on e3 (for example `N*e3`; the d2 keeper covers e3), then climb.

**The keep after the climb:**
- The Marshal can shuttle `d1c1=` and back, staying at tier 3, because each vacated tower stays a 2-tower.
- The d2 J keeper (tier 2) covers d3, d4, c3, b4, e3 and f4. That includes both double-hit archer squares, c3 and d3.
- If the enemy stacks on c1 or d2, my Marshal recaptures by landing on my own pieces, so it stays tall.

**Moves 3+: battery on the enemy keep.** Against a mirrored enemy keep (their m on f9, pad g9, keeper f8):
1. `f3f4`: the J becomes my frontier on rank 4. Before playing it, confirm that no enemy piece of any tier can reach f4.
2. `N*f4` (drop zone is rank 4): f4 becomes [J,N], immune to tier-1 pieces.
3. `C*f4`: [J,N,C]. The Cannon jumps 3/4/5 to f7, f8 and f9, over towers no taller than 3. This is an unblockable check on f9.
   - Expected reply: their Marshal shuttles to g9.
   - Keep the Cannon in place. It now forbids a return to f9 and also hits f8.
4. `g3g5` (Lancer 2F; g4 and g5 must be empty).
5. `Y*g5`, then `K*g5` or `A*g5`.
   - Musketeer at tier 3 jumps 2–4 to g7, g8, g9; an Archer at tier 3 hits g9 via (0,+4).
   - The Marshal can stay on neither tower and falls to tier ≤ 2. Then mate with patterns 1 and 2, stacking on their own 2-towers.

**Meeting the same ideas.**
- **Enemy pieces near my keep:** any enemy top piece landing on my danger map gets captured if possible.
  - If it is a 2-tower and they hold a jumper, it must go now.
- **Enemy cannon pad aimed at d1** (on their 4th rank, my d6 or c6) that I can't reach:
  - Accept the first check and shuttle to c1.
  - Then kill the battery with a tier-3 slider, which wins three pieces:
    - `Y*g3`, `L*g3` gives an L that sees f4-e5-d6.
    - `Y*f3`, `L*f3` gives an L that sees e4-d5-c6 and also d3/c3 sideways.
- **Enemy tier-3 G/L shots:** every piece of mine stays defended. Their capture then lands at height 1 and costs them the G or L.
- **Enemy stacking on my singles:** capture with a tier-2+ piece, or drop onto an adjacent own piece to gain tier, then capture.
- **Racing:** being first to start the battery matters. A defender who spends a move shuttling loses a tempo each time.
  - If the enemy is ahead in the race, intercept their pad (attack it while it is height 1 or 2) rather than racing blindly.

---

## 6. Middlegame rules of thumb

**Do:**
- Count the enemy's hand every move:
  - C, K and A in hand mean potential unblockable batteries;
  - G and L in hand mean potential tier-3 snipers.
- Prefer stacking on enemy pieces in their camp to build pads, using their pieces as my tower base.
- Use a tier-3 G on rank 4–6 as a sweeper. It kills enemy pads on that rank, which is where their batteries must stand.
- Trade when I'm ahead. Captured pieces never return.

**Don't:**
- Step a tier-3 piece off its tower casually; it lands at tier 1.
- Let my tier-3 Marshal capture. It usually lands at tier 1, unless it lands on my own pieces.
- Create a tier-3 piece on a line an enemy tier-3 piece already sees, when they move next. Whoever moves first wins the whole tower.
- Spend my jumpers cheaply. They are my only way through a tier-3 keep.

---

## 7. Converting before the 200-move limit

1. Keep my twin keep intact, with at least one piece in hand at all times.
2. Win material with tier-3 snipers and forks. Remove enemy tier-3 pieces and their advanced frontier pieces.
3. By about ply 100, start the double battery on their keep, with the Marshal's file and the shuttle square covered by different jumpers.
4. Once their Marshal is at tier ≤ 2, deliver a contact check from a tower at least as tall as the Marshal. Cover its empty escape squares (any tier) and its climb squares (tier ≥ 2).
5. When winning, avoid 4-fold repetition. When losing, aim for it, for example by shuttling c1↔d1 against repeated checks.

---

## 8. Per-move checklist

1. **Snapshot:** both Marshals' tiers, the enemy hand (jumpers, G, L), the enemy's most advanced rank, and the number of legal moves I have (few moves means danger).
2. **Mate or eviction:** is there a contact check of height ≥ their Marshal's tier, or a tier-3 jumper on a battery square, with escapes and climbs covered?
3. **Their next move:**
   - Can they put a tier-3 jumper or a contact piece on my danger map?
   - Which of my tops can they capture? Remember their tier must be ≥ my height, their moves are mirrored downward, sliders need a clear path, and jumpers are blocked only by taller towers.
   - Is each of those tops defended at the height the capturer would land on?
   - Can they stack on one of my singles?
4. **Material:** look for free tops and good trades, counting whole towers.
5. **Plan priority:** climb > keep repair > anti-battery > own battery > tier-3 sniper on a pad > frontier advance.
6. **Sanity check:**
   - Is my moved piece covered where it lands?
   - Did I open a line to my keep?
   - Did I give up tier for nothing?

**Enemy move vectors, in my coordinates (dy is negative going toward me):**

| Piece | Moves at tier t |
|---|---|
| P | (0,±1), reach t |
| S | (0,−1), (±1,−1), (0,+1) |
| J | (0,−1), (±1,−1), (±1,0), (0,+1) |
| F | (0,−1), (±1,0), (±1,+1) |
| N | down 2+(t−1); (±1,−1) reach t; (0,+1) reach t |
| R | (0,±1) reach 2+(t−1); (±1,0) reach t |
| Y | diagonals, reach 2+(t−1) |
| T | (±1,−1), (0,+1) |
| K | jumps down 2..1+t; (±1,+1) reach t |
| C | jumps down 3..2+t; (±1,0) and (0,+1) reach t |
| A | jumps (0,−2), (±1,−2); at tier 2 adds (0,−3), (±2,−3); at tier 3 adds (0,−4), (±3,−4); (0,+1) reach t |
| G | orthogonal unlimited, diagonal reach t |
| L | diagonal unlimited, orthogonal reach t |
| M | all 8 directions, reach t |