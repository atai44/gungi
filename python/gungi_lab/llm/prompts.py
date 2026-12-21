"""Prompt construction for the LLM player.

The position is always shown from the mover's point of view: the mover's pieces are UPPERCASE and
move up the board (towards rank 9), whatever colour it actually plays. For Black the board is
rotated by 180 degrees and move strings are translated both ways, so notes learned as one colour
apply unchanged to the other.
"""
from __future__ import annotations

import re

import gungi_engine as ge

LETTERS = ge.ROLE_LETTERS
NAMES = dict(zip(LETTERS, ge.ROLE_NAMES))

MODE_NOTES = {
    "intro": "Towers hold at most 2 pieces. The Marshal may not stack onto other pieces. "
             "Cannon, Musketeer, Archer and Tactician are not used.",
    "beginner": "Towers hold at most 2 pieces. The Marshal may not stack onto other pieces. "
                "Cannon, Musketeer and Tactician are not used. The game starts from a fixed setup "
                "(no draft); each side also has a few pieces in hand to drop.",
    "intermediate": "Towers hold at most 2 pieces. The Marshal may stack. All pieces are used. "
                    "The game starts with a draft.",
    "advanced": "Towers hold at most 3 pieces. The Marshal may stack. All pieces are used. "
                "The game starts with a draft.",
}

RULES = """\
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
"""

OUTPUT_RULES = """\
HOW TO ANSWER
Think it through briefly (threats against your Marshal, captures available to either side, then
your plan). Then finish with exactly these two lines:
PLAN: <one sentence, at most 25 words, saying what the move is for>
MOVE: <one move copied exactly from the legal move list>
"""

SQUARE = re.compile(r"[a-i][1-9]")


def rotate_square(sq: str) -> str:
    return "abcdefghi"[8 - (ord(sq[0]) - 97)] + str(10 - int(sq[1]))


def rotate_move(mv: str) -> str:
    """Translates a move string between the real board and the 180-degree rotated view."""
    return SQUARE.sub(lambda m: rotate_square(m.group(0)), mv)


def to_view(mv: str, color: str) -> str:
    return rotate_move(mv) if color == "black" else mv


from_view = to_view  # the rotation is its own inverse


def view_towers(game, color: str) -> dict[str, str]:
    """Towers from `color`'s point of view: own pieces uppercase, squares rotated for Black."""
    out = {}
    for sq, tower in game.towers().items():
        if color == "black":
            out[rotate_square(sq)] = tower.swapcase()
        else:
            out[sq] = tower
    return out


def render_board(towers: dict[str, str]) -> str:
    lines = ["      a     b     c     d     e     f     g     h     i"]
    for rank in range(9, 0, -1):
        cells = [towers.get(f"{f}{rank}", ".") for f in "abcdefghi"]
        lines.append(f"  {rank} " + "".join(f"{c:^6}" for c in cells) + f" {rank}")
    lines.append("      a     b     c     d     e     f     g     h     i")
    return "\n".join(lines)


def describe_hand(hand: dict[str, int]) -> str:
    if not hand:
        return "(empty)"
    return ", ".join(f"{letter} {NAMES[letter]} x{n}" for letter, n in hand.items())


def group_moves(moves: list[str], towers: dict[str, str], tags: set[str] | None = None) -> str:
    """Legal moves grouped by origin square / dropped piece, to keep the list compact.

    Moves in `tags` are shown with a trailing `!` (used by the diagnostic prompts).
    """
    board: dict[str, list[str]] = {}
    drops: dict[str, list[str]] = {}
    other: list[str] = []
    tags = tags or set()
    for mv in moves:
        mark = "!" if mv in tags else ""
        if mv == "done":
            other.append(mv)
        elif "*" in mv:
            drops.setdefault(mv[0], []).append(mv[2:] + mark)
        else:
            board.setdefault(mv[:2], []).append(mv + mark)
    lines = []
    for sq in sorted(board, key=lambda s: (-int(s[1]), s[0])):
        top = towers[sq][-1]
        tier = len(towers[sq])
        lines.append(f"  {top} on {sq} (tier {tier}): " + " ".join(board[sq]))
    # Pieces that can be dropped on exactly the same squares share one line.
    by_squares: dict[tuple[str, ...], list[str]] = {}
    for letter, squares in drops.items():
        by_squares.setdefault(tuple(squares), []).append(letter)
    for squares, letters in by_squares.items():
        which = "/".join(letters)
        lines.append(f"  drop {which} (write e.g. {letters[0]}*{squares[0]}; a square holding your own piece "
                     f"means stacking on it): " + " ".join(squares))
    if other:
        lines.append("  " + " ".join(other))
    return "\n".join(lines)


def state_text(game, history_view: list[tuple[str, str]], max_history: int = 12, extra: list[str] | None = None,
               tags: set[str] | None = None, include_moves: bool = True) -> str:
    """Describes the current position for the side to move.

    `history_view`: (who, move) pairs with who in {"you", "enemy"}, already in the mover's view.
    """
    color = game.turn
    enemy = "black" if color == "white" else "white"
    towers = view_towers(game, color)
    moves = [to_view(m, color) for m in game.legal_moves()]
    mine = {sq: t for sq, t in towers.items() if t[-1].isupper()}
    theirs = {sq: t for sq, t in towers.items() if t[-1].islower()}

    def listing(group: dict[str, str]) -> str:
        parts = []
        for sq in sorted(group, key=lambda s: (-int(s[1]), s[0])):
            t = group[sq]
            parts.append(f"{sq}:{t}" if len(t) == 1 else f"{sq}:({t})")
        return " ".join(parts) if parts else "(none)"

    lines = []
    fields = game.fen().split(" ")
    first = "white" if fields[5] == "w" else "black"
    order = "FIRST" if color == first else "SECOND"
    if game.phase == "draft":
        lines.append(f"PHASE: draft (placing pieces in your first three ranks). You are the {order} player.")
        if enemy[0] in fields[4][1:]:
            lines.append("The enemy has declared done; you keep placing until you say `done`.")
        elif order == "SECOND":
            lines.append("If you say `done` the draft ends immediately for both sides.")
        else:
            lines.append("If you say `done` the enemy may keep placing; if the enemy says `done` first, the draft "
                         "ends at once and you place nothing more.")
    else:
        limit = f" of at most {game.max_plies}" if game.max_plies else ""
        lines.append(f"PHASE: play, move {game.play_ply + 1}{limit}. You are the {order} player.")
    lines.append("")
    lines.append("BOARD (you UPPERCASE moving up; enemy lowercase moving down; towers written bottom-to-top,")
    lines.append("the LAST letter is the top piece and the only one that can move):")
    lines.append(render_board(towers))
    lines.append("")
    lines.append(f"Your towers:  {listing(mine)}")
    lines.append(f"Enemy towers: {listing(theirs)}")
    lines.append(f"Your hand:  {describe_hand(game.hand(color))}")
    lines.append(f"Enemy hand: {describe_hand(game.hand(enemy))}")
    if game.phase == "play":
        lines.append(f"Your Marshal is currently {'UNDER ATTACK' if game.marshal_attacked(color) else 'not attacked'}.")
        rep = game.repetition_count()
        if rep >= 2:
            lines.append(f"This exact position has now occurred {rep} times (4 = draw).")
    if history_view:
        recent = history_view[-max_history:]
        lines.append("Recent moves (oldest first): " + ", ".join(f"{who} {mv}" for who, mv in recent))
    if extra:
        lines.append("")
        lines += extra
    if include_moves:
        lines.append("")
        lines.append(f"LEGAL MOVES ({len(moves)}):")
        lines.append(group_moves(moves, towers, tags))
    return "\n".join(lines)


def system_prompt(mode: str, playbook: str,
                  heading: str = "YOUR PLAYBOOK (notes you wrote after earlier games; use them):") -> str:
    book = playbook.strip() or "(empty - no notes yet)"
    return (
        "You are playing the board game Gungi. Play to win.\n\n"
        + RULES
        + f"\nThis game's variant ({mode}): {MODE_NOTES[mode]}\n\n"
        + heading + "\n"
        + book
        + "\n\n"
        + OUTPUT_RULES
    )


MOVE_LINE = re.compile(r"MOVE:\s*`?([A-Za-z0-9*=^x]+)`?", re.IGNORECASE)


def parse_reply(text: str, legal_view: list[str]) -> str | None:
    """Extracts the chosen move (in view coordinates) if it is legal."""
    found = MOVE_LINE.findall(text)
    for cand in reversed(found):
        if cand in legal_view:
            return cand
        # Tolerate case slips such as "j*e3".
        for mv in legal_view:
            if mv.lower() == cand.lower():
                return mv
    return None


REFLECT_SYSTEM = """\
You are improving your own play at the board game Gungi by studying games you just played against
yourself. You keep a PLAYBOOK: compact notes that will be shown to you (and nothing else from these
games) before every future move. Write the playbook so that it changes your decisions at the board.

{rules}
This game's variant ({mode}): {mode_note}

Guidelines for the playbook
- At most {max_words} words. Dense, concrete, actionable: opening plans, piece values and typical
  uses, tactical patterns (how Marshals actually get caught), defensive checks to run every move,
  how to convert an advantage into a win, mistakes you made and how to avoid them.
- Prefer rules of thumb tied to what the position looks like over vague advice.
- Keep what proved useful in the previous playbook, fix what proved wrong, drop what did not matter.
- Coordinates are always from the mover's point of view (your pieces move up towards rank 9).
"""

REFLECT_USER = """\
CURRENT PLAYBOOK (generation {gen}):
{playbook}

GAMES JUST PLAYED WITH THIS PLAYBOOK
{games}

First write a short analysis (what decided each game, which playbook advice helped or hurt, what
you would do differently). Then output the complete revised playbook between the lines
<playbook> and </playbook>.
"""
