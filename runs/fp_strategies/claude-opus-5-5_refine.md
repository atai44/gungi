## What I corrected

**Rule and fact errors**
- **f2 Fortress defenders were wrong.** The draft listed defenders that cannot reach f2. The real defenders are the g2 Rider (sideways) and the f3 Major General (1 backward).
- **c1 is not covered by any piece.** Only the Marshal guards it, and a Marshal that recaptures there drops to tier 1. I now mark c1 as unguarded.
- **"Eviction leaves only tier ≤2 moves" is false.** A tier-3 Marshal moves up to 3 squares and can climb any own 2-tower in that reach. The defender can also make a fresh pad with one drop. So jumper batteries are harassment, not a forced win, while the enemy still holds pieces. Material and draining their hand come first.
- **Tier matters more than piece type.** A Soldier on a 3-tower captures 3-towers. Captures always land low and get recaptured, so cheap tall attackers are the efficient ones.

**Tactical holes found by playing the opponent**
- **The scripted battery `f3f4`, `N*f4`, `C*f4` loses material.** After `N*f4`, an enemy Archer dropped onto their d7 piece (tier 2, shot (+2,−3)) captures my [J,N] for one Archer. Pads must be built where the enemy has no tier-2 shooter aimed, or skip the 2-tower stage.
- **Timing rule for enemy pads.** An enemy pad grows single → 2-tower → 3-tower. I get exactly one move after the 2-tower appears. So I must aim a tier-2 attacker when the single arrives.
  - Example: a Lancer rush to d5. After it lands, `Y*f3` (tier-2 Spy seeing e4, d5, c6) kills the pad as soon as it becomes a 2-tower.
- **Intruders are emergencies.** An enemy piece stacked on my single is tier 2. It also moves their drop zone deep into my camp, so next move they drop on it to reach tier 3. I must capture it with tier ≥2 at once.
- **One-drop tier-3 answers.** I added fixed answers from the keep, such as `G*d2` and `L*d2`.

**Verified unchanged**
- The two-move climb (`e1e2=`, `e2d1=`) and the c1↔d1 shuttle.
- Both danger maps.
- Both mate patterns.
- The mirrored formation.
- The enemy-vector table.

<playbook>
# Gungi playbook (3-high towers, Marshal stacks, draft)
Towers are written bottom→top. Tier of a top piece = height of its tower. I move up.

## 1. Rules that decide games
- **Capturing or stacking needs my tier ≥ the target's height.**
  - A capture removes every enemy piece in that tower.
  - The capturer lands at height 1, unless my own pieces sit underneath. So it usually gets recaptured.
  - Trade value = enemy pieces in the tower − my capturer.
- **Stacking keeps height and pins** the enemy piece below. A move to an empty square lands at tier 1.
- **Tier decides reach, not type.** A cheap piece (P, N, S) on a 3-tower can capture 3-towers. Bury P, S and N; keep G, L, C, A, K in hand.
- **Drops** go to an empty square or onto my own top piece (never the Marshal, never a full tower). They reach only up to my most advanced top piece. Two drops on a single make a tier-3 piece.
- **Enemy pieces on my ranks 3–4 move their drop zone deep into my camp.** Kill them immediately.
- **Blocking:** any piece blocks a slide. Tier-3 C, K and A cannot be blocked. A tier-3 Marshal slides up to 3 squares.

## 2. Draft (stop and check if a placement is refused)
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
15. `done`

- **Resulting position:**
  - Rank 1: c1 [P,S], d1 [P,P], e1 M.
  - Rank 2: b2 R, c2 F, d2 [P,J], e2 S, f2 F, g2 R.
  - Rank 3: f3 J, g3 N.
  - Hand: G L N N Y Y C A A K T.
- **Guards:**
  - b2 ← c2, c1; c2 ← b2, c1, d2; d2 ← c2, c1, M.
  - e2 ← f2, d2; f2 ← g2, f3; g2 ← f2, g3.
  - f3 ← f2, e2; g3 ← g2, f3.
  - c1 is guarded only by the Marshal. Don't rely on it.
- **If stacking is refused in the draft:**
  - Place M e1, P d1, P d2, P c1, S e2, F c2, F f2, R b2, R g2, J f3, N g3, then `done`.
  - In play: `P*d1`, climb, then `J*d2`, then `S*c1`.
- **Mirror** (when enemy 2-towers stand on rank 7, files c–e):
  - f1 [P,P], g1 [P,S], f2 [P,J], e2 S, g2 F, d2 F, h2 R, c2 R, d3 J, c3 N.
  - Climb with `e1e2=`, `e2f1=`.
- **As first drafter:** place all 14, then `done`.
- **As second drafter:** my `done` ends the draft. Finish all 14 first. Confirm their first move cannot win one of my top pieces, then say `done`.

## 3. Opening (same whether I move first or second)
1. `e1e2=`, then `e2d1=`. The Marshal is now tier 3. If an enemy tier-2+ piece sees e2, block e3 first.
2. **Watchtowers:** `Y*f3` gives a tier-2 Spy covering e4, d5, c6 and g4, h5, i6. `N*g3` gives a tier-2 Lancer covering g4–g6.
3. **Snipers:** later, drop G or L on a watchtower to get a tier-3 sniper the moment a target appears.
4. **Shuttle:** `d1c1=` and back keeps the Marshal at tier 3.

**One-drop tier-3 answers:**
- `G*d2`: kills C or K pads on the d-file.
- `L*d2`: covers c3, b4, a5 and e3, f4, g5, h6 (archer pads).
- `G*c2`: tier-2 G on the c-file.
- Always use the cheapest capture available.

## 4. Defence
**Only enemy tier-3 pieces can hurt a tier-3 Marshal.**

**Danger squares (enemy tier-3 piece standing there):**

| My Marshal on | Cannon | Musketeer | Archer |
|---|---|---|---|
| d1 | d4–d6 | d3–d5 | d3, c3, e3, d4, b4, f4, d5, a5, g5 |
| c1 | c4–c6 | c3–c5 | c3, b3, d3, c4, a4, e4, c5, f5 |

**Other threats:**
- An enemy that stacks on my c1 or d2 becomes tier 3 next to the Marshal. The Marshal captures it and lands on my own pieces, staying tier 3.
- Tier-3 sliders: interpose with a drop.

**Timing rule:**
- When an enemy single lands on a danger square (or one move from it), aim a tier-2+ attacker at it now.
- Capture any 2-tower there on my very next move. Never let one survive while they hold C, K or A.

**When a jumper checks me:** shuttle, then kill the pad with a tier-3 drop.

**Intruder on my single:** capture it this move with tier ≥2.

## 5. Offence
**Battery squares against the enemy Marshal at (x,y), for my tier-3 piece:**
- Cannon: (x, y−3 … y−5).
- Musketeer: (x, y−2 … y−4).
- Archer: (x,y−2), (x±1,y−2), (x,y−3), (x±2,y−3), (x,y−4), (x±3,y−4). The tier-3 archer shots are assumed; check them in the legal-move list.

**Building pads:**
- Only build where no enemy tier-2+ piece is aimed, including archer shots such as (±2,−3).
- Best of all, make a 3-tower in a single move: a tier-2 piece stacks onto my own 2-tower.

**Win order:**
1. Win material: tall cheap attackers against their towers, capturing 3-towers, forks.
2. Drain their hand. While they hold pieces, they can drop to make new pads.
3. Then evict the Marshal with two batteries and mate.

**Mating a tier ≤2 Marshal:**
- Give a contact check from height ≥ its tier.
- Prefer stacking onto their 2-tower next to the Marshal.
- Cover the escape squares and the squares it could climb.
- Example: m e9, d9 [p,f], f9 [p,s]; my R on f7 at tier 2, G e5, L g5. `f7f9=` is mate.
- Second example: m a9, p b9; my R on b7 at tier 2, G h8. `b7b9=` is mate. Capturing instead (`b7b9x`) fails: the Marshal takes the Rider.

## 6. Every move
1. **Snapshot:**
   - Both Marshals' tiers.
   - The enemy hand: C, K, A, G, L, and any types that match my towers (for their Tactician).
   - Their most advanced rank (their drop zone).
2. **Do I have** a check, a mate, or a free tower to take?
3. **Their best reply:**
   - Which of my top pieces can they take with tier ≥ height?
   - Is each one recapturable at height 1?
   - Is there an enemy single or 2-tower on my danger squares, or on my rank ≤4?
   - Can they stack on one of my singles?
4. **Priority:** climb > kill pads and intruders > material > my battery > advancing.
5. **Sanity check:**
   - Is my landing square covered?
   - Did I lose tier for nothing?
   - Did I open a line to my keep?
6. **Always keep at least one piece in hand.** Avoid 4-fold repetition when ahead; seek it when losing (for example, shuttling against repeated checks).
7. **Check early, from the legal-move list:**
   - Do Riders, Lancers and Spies slide (blocked by pieces)?
   - Where do pieces go after a betrayal?
</playbook>