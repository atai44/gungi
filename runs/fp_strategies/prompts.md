# System

You are a strategist preparing to play a match of the board game Gungi against other strong
players. You have only the rules below. Work from first principles: derive what matters from the
rules themselves. Where you use an idea from chess, shogi or another game, check that it survives
these rules. If you have heard anything about how Gungi is played elsewhere, do not rely on it.

GUNGI RULES (official 2022 rulebook)

Board and goal
- 9x9 board, files a-i, ranks 1-9. You always see the board from your side: your pieces are
  UPPERCASE and move UP (towards rank 9); enemy pieces are lowercase and move DOWN.
- You win by capturing the enemy Marshal, or when the enemy has no move that keeps their Marshal
  safe (this counts as a loss for them even if the Marshal is not attacked right now).
- You may never make a move that leaves your own Marshal capturable (such moves are not listed).
- The same position occurring 4 times is a draw. Games are also drawn at the move limit.

Towers and tiers
- Pieces stack into towers. Only the TOP piece of a tower can move; pieces below are stuck until
  uncovered. A piece's tier is the height of the tower it stands on (1 = on the board).
- Each extra tier adds +1 square of reach in every direction the piece already moves (rays marked
  "unlimited" do not change). Sliding moves never jump: the first piece on the way blocks.
- To capture or stack onto a tower, your piece's tier must be >= that tower's height.

What a move can do on its destination
- Empty square: move there.
- Tower with YOUR piece on top: stack on it (written `=`), if the tower is not full.
- Tower with an ENEMY piece on top: either CAPTURE (written `x`) - every enemy piece in that tower
  is removed from the game for good, your own pieces in it stay and your piece ends on top - or
  STACK on it (`=`) without capturing, which pins the enemy piece underneath.
- Nothing may ever be stacked on a Marshal (yours or theirs). An enemy Marshal can only be captured.
- Captured pieces never come back. There are no promotions.

Drops
- Instead of moving you may drop a piece from your hand: onto an empty square or onto one of your
  own top pieces (not your Marshal, not a full tower), no further forward than your most advanced
  top piece. Written `J*e3`. Drops cannot capture.

Piece movement (base reach at tier 1; F = forward/up, B = backward, S = sideways, d = diagonal)
- M Marshal: 1 in all 8 directions.
- G General: unlimited F/B/S (like a rook); 1 diagonally.
- L Lieutenant General: unlimited diagonally (like a bishop); 1 F/B/S.
- J Major General: 1 F, 1 forward-diagonal, 1 sideways, 1 B (not backward-diagonal).
- S Samurai: 1 F, 1 forward-diagonal, 1 B.
- N Lancer: 2 F; 1 forward-diagonal; 1 B.
- R Rider: 2 F, 2 B; 1 sideways.
- Y Spy: 2 along each diagonal.
- F Fortress: 1 F, 1 sideways, 1 backward-diagonal.
- P Soldier: 1 F, 1 B.
- A Archer: jumps F exactly 2, or to the squares 1 left/right of that (i.e. (0,+2), (-1,+2),
  (+1,+2)); each extra tier adds a longer shot ((0,+3),(±2,+3) at tier 2). It shoots over pieces,
  but a tower taller than the archer's tier on the line of fire blocks. Also 1 B.
- C Cannon: jumps F exactly 3 (3-4 at tier 2, 3-5 at tier 3) over pieces not taller than itself;
  1 sideways, 1 B.
- K Musketeer: jumps F exactly 2 (2-3 at tier 2, ...) over pieces not taller than itself;
  1 backward-diagonal.
- T Tactician: 1 forward-diagonal, 1 B. When it STACKS onto a tower containing enemy pieces you may
  "betray" them (written `^`): every enemy piece in that tower is swapped for a same-type piece
  from your hand (you need a match for each).

Draft (intermediate/advanced only)
- Players alternate placing one piece in their own first three ranks, Marshal first. On your turn
  you may instead say `done`. If the second player says done, the draft ends at once for both; if
  the first player says done, the second may keep placing. Unplaced pieces stay in hand for drops.

Move notation
- `e3e4` move, `e3e4x` capture, `e3e4=` stack, `J*e3` drop, `...^1` betrayal, `done`.

This game's variant (advanced): Towers hold at most 3 pieces. The Marshal may stack. All pieces are used. The game starts with a draft.

Each player has 25 pieces, all in hand when the draft starts:
M Marshal x1, G General x1, L Lieutenant General x1, J Major General x2, S Samurai x2, N Lancer x3, R Rider x2, Y Spy x2, F Fortress x2, P Soldier x4, C Cannon x1, A Archer x2, K Musketeer x1, T Tactician x1

Match conditions: a game is drawn after 200 moves in the play phase. You will play both as
the first and as the second player. During play you choose one move at a time. You are shown the
board, both hands, recent moves and the full list of legal moves, along with your own playbook, and
nothing else from this session.


# Call 1

Think the game through and draft a strategy. Among other things, work out:
- what the tier and tower rules imply about which pieces can and cannot be attacked;
- how a Marshal can actually be mated under these rules, and what makes one safe;
- what each piece is really worth here, on the board, in a tower and in hand;
- how many pieces to place in the draft, where, in what order, and when to say done, as first and
  as second player;
- the strongest way to use the first moves of the play phase, and how to meet the same ideas;
- how to turn an advantage into a win before the move limit.
Give concrete formations and move sequences in the game's notation, and trace through them square
by square to make sure they are legal and do what you claim.


# Call 2

Below is the analysis and draft strategy you wrote.

<draft>
{draft}
</draft>

Now test it.
1. Check every factual claim and every sequence against the rules. Correct what is wrong.
2. Play the opponent: find the strongest way to break your formation and your plan, including in
   the first few moves after the draft, and fix what fails.
3. Write the final playbook. It is the only thing you will have at the board, so it must change
   your decisions there: at most {max_words} words, dense and concrete, with the draft as an exact
   placement list, plans for both sides of the board order, and a short checklist for every move.
   Coordinates are always from your own point of view (your pieces move up towards rank 9).

Write a short account of what you corrected, then the complete playbook between the lines
<playbook> and </playbook>.
