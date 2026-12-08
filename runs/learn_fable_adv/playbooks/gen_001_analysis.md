## Analysis

**Losses (one pattern in all six)**
- **G2 (ab:2):** decided in the draft. The L took a loose Rider on move 1, and I spent 15 moves dropping pieces beside it while it hopped away. The G then came down the open d-file, stacked on my d3 Soldier and then on my own General beside a tier-1 Marshal: mate.
- **G7 (ab:3):** `c3c4` on move 1 put a piece on the G's file. The G then climbed towers I had built with drops (d3, d2, f2) to tier 3: mate.
- **G9 (ab:4):** the G stacked on b3 on move 1 and walked b2-c2-d2-e2. My Marshal was safe on a 3-tower at d3 until I captured with it and stepped down; I was mated a few moves later.
- **G10 (ab:4):** lost in 7 moves. The L stacked on d3, I moved the tier-2 J that guarded e2, and the L stacked on e2: mate.
- **G11 (ab:4):** an L dive bled material for 60 moves, then my Marshal roamed at tier 1 and was mated.
- **G12 (ab:4):** the G stacked on g3 on move 1. My Marshal was untouchable on a 3-tower at b3 for 25 moves; I stepped down voluntarily and was mated next move.

**Wins and draws**
- **G4:** won in 28 moves by using their method: my G stacked on the pawn in front of their Marshal.
- **G8:** the Marshal went onto a 3-tower early, and drops that created tier-3 capturers killed the intruders.
- **G1:** ab:2 hung pieces; I won, but it took 181 moves.
- **G3:** armoured stacks plus drops gave a crushing attack, but aimless checks let their Marshal stack up and escape: drawn at the move limit.
- **G6:** far ahead, but their Marshal sat at tier 3 on top of my own pieces and I never built a tier-3 attacker: draw.
- **G5:** `d3d4` gave the G a landing pad; I saved a draw by repetition.

**Playbook advice:** the old playbook was empty, so there was nothing to keep or drop. The 0/4 against ab:4 points at the wide rank-3 line of single pieces I drafted every game. The new draft is my own untested design, built from the tier rule and these patterns.

<playbook>
**FACTS THAT DECIDED EVERY GAME**
- Tower strings read bottom→top (`FfM` = Marshal on top, tier 3). A piece may capture or stack only onto towers of height ≤ its own tier. This also binds my own MOVES (a tier-1 piece cannot climb my 2-tower); DROPS have no such limit.
- So tier-1 pieces cannot touch a 2-tower. A 3-tower is full, and only tier-3 pieces capture it.
- All 6 losses: enemy G/L slid down an open line in moves 1-3 and STACKED (=) on a height-1 piece of mine (armoured, tier 2). It hopped tower to tower and landed beside my tier-1 Marshal, which cannot capture a taller tower: mate.
- Threatening an intruder never worked: it moves on with tempo. Lone pieces dropped beside it became its steps. Only an immediate capture counts.
- A Marshal on a 3-tower was never in danger. I was mated right after stepping down (G9, G12) or roaming at tier 1 (G11).
- Early pushes (d3d4, c3c4, e3e4) handed the G a landing pad three times.

**DRAFT: place exactly these 10, then `done` (first or second)**
M*e1, P*e2, P*e2, N*d2, G*d2, N*f2, L*f2, P*d1, J*d1, P*f1, done.
All 2-towers (immune to tier-1 pieces) except f1, the Marshal's step. 15 pieces stay in hand: uncapturable and droppable.

**FIRST THREE MOVES** (interrupt only for a free, safe capture)
1. e1f1= (tier 2). 2. f1e2= (tier 3). 3. J*f1 (re-top the step).
The Marshal then stays on e2. It leaves only when the enemy has no G/L and at most 3 pieces, or to capture a checking tower if it ends at tier ≥2 unattacked.

**HOME RULES**
- No height-1 piece of mine on ranks 1-4: home drops go ON TOP of my towers. When G or L leaves its tower, re-top the N underneath next quiet move (F, S or Y).
- An enemy piece on any tower (tier 2+) with a line to one of my 2-towers wins both pieces. Capture it now, or drop a third piece on the threatened tower.
- Intruder on an empty square: capture it if the exchange does not lose material; otherwise ignore it. No chasing, no lone blockers.

**ATTACK: do to them what they did to me** (G4 mate in 28; G3)
- Their Marshal sits at tier 1 on rank 9 among height-1 pieces.
- Dive: G up the d-file or L along a diagonal, STACK (=) on an enemy height-1 piece on rank 6-8 that no enemy tower-top piece reaches. It is armoured, and my drop zone now extends to that rank. If they later build a tier-2 attacker against it, move it.
- Smother: G on the square directly in front of their Marshal (stacked on the piece there, or guarded) attacks the Marshal and all five neighbours. It is mate unless a tier-2 enemy captures the G. Route: up a file, then along rank 8.
- Then drop the hand: on top of my armoured tower (tier 3) or on unattacked squares. Cover flight squares first. Check only if it mates or wins a piece; chasing checks let their Marshal stack up and escape (G3, G6).
- Never leave an unguarded tower of mine beside their Marshal: it stacks on top and reaches tier 3 (G6).
- Marshal already on a tower: only a piece of equal tier captures it. On a clear line to it, DROP two pieces on one square, then drop a slider on top (G/R/N on its file, L/Y on its diagonal) and capture. Keep 3 pieces in hand for this; moves cannot build it.
- vs ab:2: it hangs pieces. G forks with check and safe captures win material fast (G1).
- vs ab:3/4: never rely on a one-move threat.

**CLOCK**
Draw at 200 plies; two winning games ended drawn. Once ahead, stop collecting pawns: every move builds the smother or the tier-3 tower. If clearly behind, repeat positions for a draw (G5).

**CHECKLIST EVERY MOVE**
1. Is the Marshal on tier 3? If not, get it there first.
2. Is there a capture where my capturer has enough tier and ends safe or wins the exchange? Take the biggest (intruding G/L above all).
3. Trace every enemy G, L and tower-top piece. Does it reach a height-1 piece of mine, or (at tier 2+) a 2-tower? Fix it now with a top-up drop.
4. My intended move: is the destination attacked by a piece with enough tier? Does it leave a height-1 piece behind or open a line? If so, choose another.
5. Mate scan: can a G/L move or a drop attack their Marshal from a tower it cannot capture, with every flight covered? (It can stack onto any tower ≤ its tier.)
6. Otherwise advance the dive/drop plan. Never play a waiting pawn move.
</playbook>
