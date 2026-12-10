## Analysis

**Record.** abs:2 4/4, abs:3 1.5/4, abs:4 3/4. Moving second: W W L D W W. Moving first against abs:3/4: four draws.

**The loss (game 6, abs:3, moving second).** It was decided by moves 7–13.
- Their General stacked onto f8, giving it tier 2. It then went down the open f-file and stacked onto my Samurai on f3.
- I retreated my General and dropped a Soldier on e3. That Soldier became their next stacking square. A dropped Archer then made a tier-3 tower on e3 and took my General.
- The fix was available. Dropping a P, S or J onto my J on f2 makes a tier-2 piece that captures f3 at once.
- The playbook's "climb first, then kill it with tier 3" was wrong advice here. Tier 2 is enough to capture a height-2 tower.

**The recurring opening.** In 6 of 8 games against abs:3/4 their first drop was a Cannon onto one of their rank-7 pieces (c7, d7, f7, g7). That makes a tier-2 Cannon that jumps 3–4 squares onto my rank-3 piece on the same file. It stacked onto c3, d3, f3 or g3 and tied up my position for 20+ moves.
- The draft advice "rank 3: 3–4 cheap pieces" fed this.
- The fix is to leave rank 3 on files c–g empty.

**Their draft is almost fixed.**
- Always: m e9, j e8, f d8/f8, l and g on c9/g9, p c7/e7/g7, s d7/f7.
- When I move first they also place r a7/i7, a b8/h8, n c8/g8 and y b9/h9.

**The draws (5, 7, 8, 9, 11).** All followed the same pattern. I got ahead by moves 60–100, then lost pieces to a roaming tier-2/3 enemy General or Lieutenant, or to a mistaken "mate".
- **Game 8:** I checked with a Spy capture and thought it was mate, but their Marshal stacked onto my Spy. Later my General on height 2 next to their tier-2 Marshal was captured.
- **Game 5:** my Marshal left its tier-3 tower to capture, and an L raid followed.

**The wins.**
- **Games 1 and 3 (abs:2):** the General stack-walk on the e-file.
- **Game 4:** a General stack-walk.
- **Games 10 and 12 (abs:4):** Tactician betrayals next to their Marshal. These created my towers on ranks 7–8, so my drop range reached their back rank. I then dropped tier-3 pieces adjacent to their Marshal and mated with Lieutenant or Rider plus General.

**What I kept.** Climbing to tier 3, never unpinning near my Marshal, and Tactician betrayals.

<playbook>
OPPONENT FACTS
- Their draft is nearly fixed: m e9, j e8, f d8+f8, l/g on c9/g9, p c7 e7 g7, s d7 f7. If I move first they also place r a7/i7, a b8/h8, n c8/g8, y b9/h9.
- Their favourite opening drops a Cannon ONTO their rank-7 piece. That tier-2 Cannon jumps 3–4 down its file, landing on my rank 3 or 4, and stacks onto my piece there.
- They search 2–4 plies. A threat that needs 2 of my moves gets defended by abs:3/4.

CORE MECHANICS
- A piece can capture or stack only if its tier ≥ the target tower's height.
- So a height-2 intruder dies to ANY tier-2 piece of mine. A tier-2 piece is made by dropping a piece onto my piece next to the intruder.
- The enemy Marshal can stack onto my pieces: tier 1 onto height 1, tier 2 onto height 2. It then pins my piece and gains tier.
- Capturing a pinning tower frees the pinned piece underneath (game 11).

DRAFT (place 8–10 pieces, then say done)
- Back rank and climb tower:
  - e1: M.
  - d1: F then P (height 2).
  - d2: P (climb step).
- Rank 2:
  - f2: S or J.
  - c2: L.
  - G on the enemy Marshal's file. If that is the e-file, G goes on e2.
- RANK 3 ON FILES c–g STAYS EMPTY. That empty rank kills their Cannon raid.
  - At most one or two pieces on b3/h3, and only if defended.
- Keep in hand: T, C, Y×2, A×2, R×2, and 3+ cheap pieces (P/S/J/N/F) for drop-stacks.

OPENING
- vs abs:2, moving first: G e2e7= then e7e8= (mate, games 1 and 3).
- vs abs:3/4, whichever side moves first: move 1 is e1d2=, move 2 is d2d1=. No raid before tier 3 (game 9 lost the G that way).
- Before any G stack-walk, look for tier-2 enemy pieces (Cannons stacked on rank 7) that could capture my tier-2 G.

INTRUDER RULE (game 6 loss)
- If an enemy piece lands in my half at tier 2, kill it THIS move:
  1. Drop P, S or J onto my piece directly behind it (or beside it, for J). That makes a tier-2 capturer.
  2. Or capture with a T (tier ≥ that tower's height) that stacks onto the tower with `^`, if I hold a same-type piece in hand. I usually have C and A.
- Never answer an intruder by retreating, or by dropping a tier-1 blocker. A blocker is just its next stacking step.
- An enemy General or Lieutenant at tier 2+ in my half is emergency #1. Trade anything except my General to kill it.

MY MARSHAL
- At tier 3 on d1 it stays put. Never step it off its tower to capture (game 5).
- If checked, escape by stacking onto an adjacent own piece.
- Keep a height-2 own tower beside it, and keep 2+ cheap pieces in hand.
- Danger squares:
  - on the same file as an enemy Cannon: 3–4 squares in front of a tier-2 Cannon (3 for tier 1, 3–5 for tier 3);
  - any square where an enemy piece can stack onto my tower and reach tier 3 next to my Marshal.

MATERIAL SAFETY
- A piece of mine next to their Marshal (or next to any enemy tier-k piece) is safe only if:
  - its tower is taller than that piece's tier; or
  - it is defended by a piece of tier ≥ (its tower height + 1). That is the tier needed to capture their Marshal or piece once it has stacked onto mine.
- No lone checks with cheap pieces.
- Keep my General.
- "They take, I retake" only counts if my retaker's tier ≥ the new tower height.

HOW I WIN
1. **Betrayal ladder (games 10 and 12).** Stack my T, or a stack-walking piece, onto enemy pieces in their camp, especially on rank 7/8 next to their Marshal. Betray whenever legal and safe.
2. **Drop range.** Any of my towers on rank 7/8 lets me drop up to that rank. Drop A, Y, N or R onto that tower to make a tier-3 checker adjacent to their Marshal. Their tier-1 Marshal cannot touch it.
3. **Mate test before every check.** List every escape square of their Marshal. Then test each:
   - **Capture:** every adjacent piece of mine of height ≤ their Marshal's tier can be captured. Covered only if one of my pieces could then take their Marshal there.
   - **Stack:** after their Marshal stacks onto a piece of mine of height h, my defender must have tier ≥ h+1.
   - Mate only when every escape and every capture/stack is covered. Game 8 failed this twice.
4. **Clock.** By my 40th move I should have a tower on rank 7+. If I am ahead at move ~100:
   - stop grabbing pieces;
   - put every piece into height-2+ towers, in mutually defending pairs;
   - advance tier-3 pieces toward their Marshal, covering escapes before checking.

CHECKLIST BEFORE EVERY MOVE
1. Do I have a mate (run the mate test), a Marshal capture, a safe betrayal, or a free capture by a tall piece?
2. Is there an enemy tier-2+ piece in my half? Kill it now (INTRUDER RULE).
3. Is my Marshal at tier 3? If not, climb.
4. For every enemy reply, check:
   - captures, including by their Marshal;
   - stacks onto my pieces;
   - Cannon/Musketeer jump landings;
   - drops onto their own pieces that create a tier-2 attacker.
   Does any of these leave a piece loose, or put a tier-3 enemy next to my Marshal?
5. Does my move unpin something, open d2/f2 or the e-file, or move my Marshal off its tower?
6. Prefer moves that add height, pin, or extend my drop range. No shuffles while ahead.
</playbook>
