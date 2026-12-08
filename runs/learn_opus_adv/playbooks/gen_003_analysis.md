**Analysis**

**Losses**

- **Game 6 (ab:3, I moved second).** The game was decided in moves 2–9. My Marshal never climbed. I spent four tempi chasing a tier-2 Archer with my Lieutenant General and Samurai. The Archer then stacked onto my e3 Lancer (f5e3=) and became a tier-3 checker. After that it was a Marshal hunt with no shelter.
- **Game 9 (ab:4, I moved first).**
  - Move 1 (e2e7=) was not mate. It also left an unclimbed Marshal on an open e-file.
  - Move 3 (e7f7=) took my General off their Cannon, which un-pinned it.
  - That Cannon then stacked onto my dropped J on e4 (e7e4=) and checked e1 at tier 2. I was mated soon after.
  - Only 6 pieces were placed, so nothing was guarding the Marshal.
- **Game 10 (ab:4, I moved second).**
  - Their Lieutenant General reached i5 and checked e1 along the empty f2/g3 diagonal.
  - I blocked with dropped pieces. It stacked onto each block in turn (tier 2, then 3) and mated.
  - The correct escape was e1e2=, stacking the Marshal onto my e2 Soldier. A tier-2 Marshal is immune to a tier-1 checker.
  - Root cause: the draft left both Marshal diagonals (d2, f2) empty.

**Draws: won positions thrown away**

- **Game 8.** I was well ahead, then lost material to their tier-2 General after loose drops (C*d8) and loose forward pieces.
- **Game 12.** I was crushing on material, but:
  - I traded my General early, on move 8.
  - Their Marshal walked out and STACKED onto my adjacent pieces (i5i4=, i4h3=, f8g7=), gaining tier and pinning them. Tier-1 "defenders" were useless against it.
  - Lone checks with J and N lost three pieces, and the game hit the 200-ply limit.

**Wins**

- 6 of 8 wins were a first-mover General stack-walk mate on the enemy Marshal's file in 1–3 moves (games 3, 5, 7, 11; also games 1 and 4).
- The bots leave the Marshal file thin, so a General placed on that file in the draft decides the game.

**What the old playbook got right and wrong**

- Helped: the tier-2/3 stack-walk, Tactician betrayal, and "never offer bait".
- Hurt:
  - "Place few pieces" — 6 placed in game 9 left me exposed.
  - Missing instruction to climb immediately as second mover.
  - Missing rule that the enemy Marshal climbs onto my pieces.
  - Missing rule about unpinning.
  - Blocking checks with drops instead of stacking the Marshal.

<playbook>
CORE MECHANICS
- A piece can capture or stack only if its tier ≥ the target tower's height. So a tier-1 Marshal cannot climb onto a height-2 tower. Climbing takes 2 steps.
- A tower of height 2+ is immune to tier-1 pieces. Tier 3 is the maximum.
- Moving my piece OFF an enemy piece it pins releases that enemy piece. Never unpin a Cannon, Archer, G or L near my Marshal's file (game 9 loss).
- The ENEMY MARSHAL CAN STACK onto my pieces. It then gains tier, pins my piece, and becomes immune to my tier-1 recaptures.

DRAFT (safe setup, place 9–11 pieces, then say done)
- e1: M.
- d1: F then P (a height-2 tower).
- d2: a cheap piece (climb step).
- f2: S or J (blocks the other diagonal).
- G: put it on the ENEMY MARSHAL'S FILE on rank 2, with my own pieces off that file.
  - If their Marshal is on the e-file, G goes on e2 and my climb step stays on d2.
- L: rank 2 with an open diagonal.
- Rank 3: 3–4 cheap pieces, each defended.
- Both Marshal diagonals (d2, f2) and the e-file must start blocked. Game 10 was lost to an L check through an empty f2.
- Keep in hand: T, Y×2, A, C or R, and 2–3 cheap pieces.

OPENING
- Moving FIRST: look for a mate or a Marshal capture with a G stack-walk. Typical lines are G f2f8= or f2f9x when the file is open or has one piece in front of the Marshal. This won 6 games.
  - If move 1 is not mate or decisive, CLIMB instead (e1d2=, then d2d1=). A non-mating early raid lost game 9.
- Moving SECOND: they have a big hand and drop attackers at once. Move 1 is e1d2=, move 2 is d2d1=. No other plans before tier 3, unless they hang their Marshal.
- If checked by a tier-1 piece: escape by STACKING the Marshal onto an adjacent own piece.
  - Do not block with a dropped piece. Their slider just stacks onto the block and gains tier (games 9 and 10).
- Never chase an early tier-2 intruder with tier-1 pieces (game 6). Climb first. Then kill it with a tier-3 tower: drop a cheap piece on my adjacent piece, then put a Y/A/C on top.

MY MARSHAL
- Once at tier 3 on d1, it stays there. It moves only to escape or to make a safe capture.
- Keep beside it:
  - one height-2+ own tower;
  - 2+ mobile pieces;
  - 2+ cheap pieces in hand.
- Dangers:
  - any enemy piece at tier 3;
  - an enemy piece that can STACK onto one of my towers next to my Marshal and reach tier 3;
  - enemy Cannon or Musketeer jumps landing on my Marshal's file. Don't drop pieces they can land on and stack onto.

MATERIAL SAFETY
- Never leave a piece adjacent to the enemy Marshal or to an enemy tier-2+ piece unless it is defended by a piece whose tier ≥ (that piece's tower height + 1). Their Marshal will stack onto it, and then I must still be able to take it.
- No lone checks with J, N, P, S or dropped pieces near their Marshal. Every one lost material in games 8 and 12.
- Keep my General. Don't trade it for theirs. It is my mating piece.
- No bait. "If they take, I recapture" only counts if my recapturer's tier ≥ the capturer's new tower height. The bot sees 4 plies.

HOW I WIN
1. G stack-walk on the Marshal's file. A tier-2 G is immune to tier-1 pieces. Stacking onto the piece in front of their Marshal is often mate.
2. Stack my pieces onto enemy pieces to pin them. Then Tactician `^` onto the pinned piece for free material plus height. Betray whenever legal and safe.
3. Advanced towers extend my drop range. Drop Y, A, C or R onto them to make tier-3 attackers.
4. Converting a material lead (draws at 200 plies in games 8 and 12):
   - By play move ~100, switch to mating.
   - Advance tier-3 pieces in PAIRS that defend each other.
   - Cover the Marshal's escape squares first, and check last.
   - Before any check, list every escape square, including stacking onto my pieces. Check only if all are covered or the checker is untouchable (tier ≥ 3, or not adjacent to their Marshal).
   - Capture loose pieces only with tall pieces. Never push loose pawns forward.

CHECKLIST BEFORE EVERY MOVE
1. Do I have a mate, a Marshal capture, or a safe material win?
2. Is my Marshal at tier 3? If not, is climbing the move right now?
3. For every enemy reply, check:
   - captures, including by their Marshal;
   - stacks onto my pieces, especially next to my Marshal;
   - drops onto empty squares, including Cannon/Musketeer landing squares.
   - Does any of these leave a piece of mine loose, or give them a tier-3 piece near my Marshal?
4. Does my move unpin an enemy piece or open a line (file, diagonal, Marshal diagonal d2/f2) to my Marshal?
5. If my move is a check: is the checker untouchable, and are all escape squares covered?
6. Prefer moves that add height or pin enemy pieces over shuffles. Near move 100+ with a lead, every move should tighten the net.
</playbook>
