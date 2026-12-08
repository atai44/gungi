## Analysis

**Record with the generation-1 playbook:** ab:2 4/4, ab:3 2/4 (one win, two draws, one loss), ab:4 3/4. Raising the Marshal to tier 3 worked: it was never mated early in any game this generation. Both losses came late and slowly, after I had bled material.

**Game 8 (lost to ab:3).** The cause was material bleed near the enemy Marshal. From move 44 on I put pieces next to it with no defender: Rider f9d9, then the Archer on d7, the Musketeer on e8 and the Spy on g7. The Marshal came forward and ate them one by one. After that, an enemy General stacked to tier 3 on i3 and attacked along rank 1. A tier-3 piece can capture my height-3 Marshal tower. At move 110 I then stepped the Marshal down (d1c1), which broke the "never step down" rule, and it was hunted until mate at move 129. The game was decided between moves 44 and 80.

**Game 11 (lost to ab:4).** I was far ahead after two betrayals (moves 11 and 15). Between moves 47 and 74 I gave it all back:
- K*a5 checked the Marshal, but the Musketeer was later taken.
- c3b4 lost the Major General.
- d1a5= lost the Archer.
- The enemy Marshal walked to c5 and captured three pieces.

I then shuttled the Marshal d1↔f1 for about 100 moves. The opponent dropped Soldiers and brought every piece over, until my Marshal had no safe move left. My Soldier was blocked, my Spy was pinned and my hand was empty, which counts as mate. Lesson: shuttling with no spare mobile pieces and no hand pieces loses to ab:4.

**Draws (games 5 and 7 vs ab:3).** I had winning chances in both. Each time my General gave repeated lone stack-checks (c9, e7, e9, c9 and d8, g8, d8). These only drove the Marshal around, and in game 7 I lost the General doing it. There was never a second attacker to complete a net.

**What won:**
- A General or Lieutenant stack-walk down the enemy Marshal's file or diagonal on move 1–4 (games 1, 3, 4 and 9).
- An opening capture down an open file (game 6).
- In the long wins (games 9, 10, 12): an advanced tower lets me drop deep. Drops of Spy/Archer/Rider/Cannon onto my own towers make tier-3 checkers. Tactician betrayals win material.
- Small drafts of 6–8 pieces, with a big hand, won games 6 and 10.

**Advice that helped:** climbing to tier 3; the stack-walk; betrayals; the intruder-defence technique.

**Advice that hurt or was missing:**
- "A tier-3 Marshal is immune" is false against enemy tier-3 pieces.
- "Shuttle for a draw" lost game 11.
- There was no warning that the enemy Marshal is an attacker.

<playbook>
CORE MECHANICS
- A tower of height 2+ is immune to tier-1 pieces and blocks their slides.
- A piece that stacks (`=`) becomes tier 2+. Stacking is the main weapon for both sides.
- Tier 3 is the maximum. An enemy piece on top of a height-3 tower (tier 3) CAN capture my height-3 Marshal tower.
- Having no safe move is a loss, even if the Marshal is not attacked.

MY MARSHAL
- Move 1: if an enemy G/L (on board or in hand) has an open line to a piece within 2 squares of my Marshal, stack the Marshal onto an adjacent own piece now.
- Otherwise reach tier 3 by move 2–3 on a rank-1 cheap tower, e.g. e1→d1= onto the F+P tower at d1.
- Never step the Marshal down voluntarily. It stays on ranks 1–3. It moves only to escape, to capture an adjacent intruder, or to climb. (Exception: the final mating move.)
- Threats to a tier-3 Marshal:
  - any enemy piece standing at tier 3, especially a G/L with an open rank, file or diagonal to it;
  - being frozen.
- Against these:
  - keep one height-3 tower or a recapturing piece next to the Marshal;
  - keep 2+ own pieces that can move freely;
  - keep 2+ cheap pieces in hand for emergency blocks and towers.
- Shuttling between two towers (d1↔f1) is fine only while I still have spare mobile pieces and hand pieces, and no enemy tier-3 piece is near. Otherwise use quiet moves to rebuild height-3 towers around the Marshal.

ENEMY MARSHAL EATS (cost 2 games' worth of material)
- The bots walk their Marshal out and capture any undefended piece next to it.
- Never leave a piece adjacent to the enemy Marshal (or to any enemy tier-2+ piece) unless it is defended. Defended means one of my pieces attacks that square and could capture there after the exchange.
- A lone check from an undefended or dropped piece just loses that piece.
- Do not count on "if they take, I recapture" unless my recapturing piece's tier is ≥ the height of the capturer's tower after it lands. The bot sees 4 plies.
- Never offer "bait" pieces. Every bait I offered was simply taken.
- When the enemy Marshal leaves rank 8–9, it is a target. Build a net around it, not lone checks.

DRAFT
- Rank 1: M e1, and an F+P tower on d1 (or f1) to climb onto.
- Rank 2: G (and L) placed with open lines forward.
- Rank 3: 3–5 cheap pieces (P/S/N), each one defended by another piece.
- If I move first in play: put my G on the enemy Marshal's file, or my L on its diagonal. If the line is open or ends in a single enemy piece, capture or stack on move 1. A single piece in front of the Marshal is a stack-walk target: G c2c7=, then c8= is mate.
- For each enemy L or G placement, find the first piece of mine on its lines. Defend that piece, or move it off the line. (Game 12: L b9xh3 on move 1.)
- Place only 8–12 pieces, then say done. A big hand wins: games 6 and 10 were won with 6–8 placed.
- Always keep in hand: Tactician, Spy x2, Archer, Cannon/Rider, and 2–3 cheap pieces.

DEFENDING INTRUDERS
- Do not chase a tier-2 intruder with tier-1 pieces.
- Drop a cheap piece onto my piece next to the intruder (height 2), then drop or stack a Spy/Cannon/Archer on top. That tier-3 piece captures the whole intruder tower.
- Do not move a front piece that blocks an enemy slider's line.
- Watch enemy Cannon/Musketeer drops on ranks 6–7: they jump onto my ranks 3–4.

HOW I WIN
1. Stack-walk a G (best), L, Rider or Cannon onto enemy pieces toward their Marshal. At tier 2 it is immune to their tier-1 pieces.
2. Each advanced tower extends my drop range. Drop a Spy/Archer/Rider/Cannon onto my own advanced tower to make a tier-3 checker. Defend every tower that sits next to their Marshal.
3. Tactician `^` onto a tower where I pinned an enemy piece: free material plus height. Betray whenever it is legal and safe.
4. Before giving check:
   - list the Marshal's escape squares;
   - check only if my pieces cover all of them, or if the check wins material.
   - Repeated lone stack-checks drew two games. Bring a second attacker first.
5. When ahead, simplify by capturing with tall pieces only. Do not hand material back with loose forward moves.

CHECKLIST BEFORE EVERY MOVE
1. Can I mate, or win material safely?
2. List every enemy capture available after my move, including captures by their Marshal and their tier-2/3 pieces. Is anything of mine left undefended?
3. Enemy tier-3 pieces and G/L lines: can any reach my Marshal's tower within 2 moves? If yes, block with a tall tower or prepare a recapture.
4. Is my Marshal still tier 3 with a free move available? Do I still have at least 2 mobile pieces and at least 2 pieces in hand?
5. If my move is a check, is the checker defended and are the escape squares covered?
6. Prefer moves that build height or stack onto enemy pieces over pawn pushes or shuffles.
</playbook>
