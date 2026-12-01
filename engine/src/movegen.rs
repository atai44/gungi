//! Move generation and application. See RULES.md for the specification.

use crate::types::*;

#[derive(Copy, Clone, Debug, PartialEq, Eq, Hash, PartialOrd, Ord)]
pub enum Action {
    /// To an empty square.
    Move,
    /// Onto a tower without capturing (tsuke).
    Stack,
    /// Remove every enemy piece of the destination tower.
    Capture,
}

#[derive(Copy, Clone, Debug, PartialEq, Eq, Hash, PartialOrd, Ord)]
pub enum Move {
    Board { from: u8, to: u8, action: Action, betray: bool },
    /// Place a piece from hand (arata), also used for draft placements.
    Drop { role: Role, to: u8, betray: bool },
    /// Declare the draft finished.
    Done,
}

#[derive(Copy, Clone)]
pub enum Rule {
    /// Any distance up to `base + tier - 1` (to the edge if `base == 0`), blocked by any piece.
    Slide { dx: i8, dy: i8, base: u8 },
    /// Straight forward, landing at distance `min ..= base + tier - 1`, passing over towers
    /// no taller than the mover.
    Jump { min: u8, base: u8 },
    /// Archer's forward-diagonal shots onto (±k, k + 1) for k = 1..=tier.
    Volley,
}

const fn s(dx: i8, dy: i8, base: u8) -> Rule {
    Rule::Slide { dx, dy, base }
}

// Directions from the mover's point of view: dy > 0 is forward.
const R_MARSHAL: [Rule; 8] = [
    s(0, 1, 1), s(0, -1, 1), s(1, 0, 1), s(-1, 0, 1), s(1, 1, 1), s(-1, 1, 1), s(1, -1, 1), s(-1, -1, 1),
];
const R_GENERAL: [Rule; 8] = [
    s(0, 1, 0), s(0, -1, 0), s(1, 0, 0), s(-1, 0, 0), s(1, 1, 1), s(-1, 1, 1), s(1, -1, 1), s(-1, -1, 1),
];
const R_LIEUTENANT: [Rule; 8] = [
    s(1, 1, 0), s(-1, 1, 0), s(1, -1, 0), s(-1, -1, 0), s(0, 1, 1), s(0, -1, 1), s(1, 0, 1), s(-1, 0, 1),
];
const R_MAJOR: [Rule; 6] = [s(0, 1, 1), s(1, 1, 1), s(-1, 1, 1), s(1, 0, 1), s(-1, 0, 1), s(0, -1, 1)];
const R_SAMURAI: [Rule; 4] = [s(0, 1, 1), s(1, 1, 1), s(-1, 1, 1), s(0, -1, 1)];
const R_LANCER: [Rule; 4] = [s(0, 1, 2), s(1, 1, 1), s(-1, 1, 1), s(0, -1, 1)];
const R_RIDER: [Rule; 4] = [s(0, 1, 2), s(0, -1, 2), s(1, 0, 1), s(-1, 0, 1)];
const R_SPY: [Rule; 4] = [s(1, 1, 2), s(-1, 1, 2), s(1, -1, 2), s(-1, -1, 2)];
const R_FORTRESS: [Rule; 5] = [s(0, 1, 1), s(1, 0, 1), s(-1, 0, 1), s(1, -1, 1), s(-1, -1, 1)];
const R_SOLDIER: [Rule; 2] = [s(0, 1, 1), s(0, -1, 1)];
const R_CANNON: [Rule; 4] = [Rule::Jump { min: 3, base: 3 }, s(1, 0, 1), s(-1, 0, 1), s(0, -1, 1)];
const R_ARCHER: [Rule; 3] = [Rule::Jump { min: 2, base: 2 }, Rule::Volley, s(0, -1, 1)];
const R_MUSKETEER: [Rule; 3] = [Rule::Jump { min: 2, base: 2 }, s(1, -1, 1), s(-1, -1, 1)];
const R_TACTICIAN: [Rule; 3] = [s(1, 1, 1), s(-1, 1, 1), s(0, -1, 1)];

pub fn rules(role: Role) -> &'static [Rule] {
    match role {
        Role::Marshal => &R_MARSHAL,
        Role::General => &R_GENERAL,
        Role::Lieutenant => &R_LIEUTENANT,
        Role::Major => &R_MAJOR,
        Role::Samurai => &R_SAMURAI,
        Role::Lancer => &R_LANCER,
        Role::Rider => &R_RIDER,
        Role::Spy => &R_SPY,
        Role::Fortress => &R_FORTRESS,
        Role::Soldier => &R_SOLDIER,
        Role::Cannon => &R_CANNON,
        Role::Archer => &R_ARCHER,
        Role::Musketeer => &R_MUSKETEER,
        Role::Tactician => &R_TACTICIAN,
    }
}

/// Squares the top piece on `from` can reach geometrically, before checking what it may do there.
pub fn reachable(pos: &Position, from: usize, out: &mut Vec<u8>) {
    let tower = &pos.board[from];
    let piece = tower.top();
    if piece.is_none() {
        return;
    }
    let tier = tower.height() as i32;
    let sign = piece.color().sign();
    let (f0, r0) = (file_of(from), rank_of(from));
    let at = |dx: i32, dy: i32| -> Option<usize> {
        let (f, r) = (f0 + dx * sign, r0 + dy * sign);
        if on_board(f, r) {
            Some(sq(f, r))
        } else {
            None
        }
    };
    for rule in rules(piece.role()) {
        match *rule {
            Rule::Slide { dx, dy, base } => {
                let max = if base == 0 { 8 } else { base as i32 + tier - 1 };
                for d in 1..=max {
                    let Some(t) = at(dx as i32 * d, dy as i32 * d) else { break };
                    out.push(t as u8);
                    if pos.board[t].h > 0 {
                        break;
                    }
                }
            }
            Rule::Jump { min, base } => {
                let max = base as i32 + tier - 1;
                for d in 1..=max {
                    let Some(t) = at(0, d) else { break };
                    if d >= min as i32 {
                        out.push(t as u8);
                    }
                    if pos.board[t].height() as i32 > tier {
                        break;
                    }
                }
            }
            Rule::Volley => {
                for k in 1..=tier {
                    for side in [-1, 1] {
                        let Some(t) = at(side * k, k + 1) else { continue };
                        if volley_clear(pos, &at, side, k, tier) {
                            out.push(t as u8);
                        }
                    }
                }
            }
        }
    }
}

/// The arrow flies in a straight line from (0,0) to (side*k, k+1); the squares it crosses are
/// (side*(j-1), j) and (side*j, j) for j = 1..=k. None may be taller than the archer's tier.
#[inline]
fn volley_clear(
    pos: &Position,
    at: &impl Fn(i32, i32) -> Option<usize>,
    side: i32,
    k: i32,
    tier: i32,
) -> bool {
    for j in 1..=k {
        for dx in [side * (j - 1), side * j] {
            match at(dx, j) {
                Some(c) => {
                    if pos.board[c].height() as i32 > tier {
                        return false;
                    }
                }
                None => return false,
            }
        }
    }
    true
}

/// Whether the top piece on `from` geometrically reaches `target` (same result as `reachable`
/// containing `target`, without generating every square).
pub fn reaches(pos: &Position, from: usize, target: usize) -> bool {
    let tower = &pos.board[from];
    let piece = tower.top();
    if piece.is_none() || from == target {
        return false;
    }
    let tier = tower.height() as i32;
    let sign = piece.color().sign();
    let (f0, r0) = (file_of(from), rank_of(from));
    // Offset in the mover's frame.
    let dx = (file_of(target) - f0) * sign;
    let dy = (rank_of(target) - r0) * sign;
    let at = |ox: i32, oy: i32| -> Option<usize> {
        let (f, r) = (f0 + ox * sign, r0 + oy * sign);
        if on_board(f, r) {
            Some(sq(f, r))
        } else {
            None
        }
    };
    for rule in rules(piece.role()) {
        match *rule {
            Rule::Slide { dx: ux, dy: uy, base } => {
                let (ux, uy) = (ux as i32, uy as i32);
                let max = if base == 0 { 8 } else { base as i32 + tier - 1 };
                // Is (dx, dy) = k * (ux, uy) with 1 <= k <= max?
                let k = dx.abs().max(dy.abs());
                if k < 1 || k > max || dx != ux * k || dy != uy * k {
                    continue;
                }
                let mut clear = true;
                for d in 1..k {
                    let c = at(ux * d, uy * d).unwrap();
                    if pos.board[c].h > 0 {
                        clear = false;
                        break;
                    }
                }
                if clear {
                    return true;
                }
            }
            Rule::Jump { min, base } => {
                let max = base as i32 + tier - 1;
                if dx != 0 || dy < min as i32 || dy > max {
                    continue;
                }
                let mut clear = true;
                for d in 1..dy {
                    let c = at(0, d).unwrap();
                    if pos.board[c].height() as i32 > tier {
                        clear = false;
                        break;
                    }
                }
                if clear {
                    return true;
                }
            }
            Rule::Volley => {
                let k = dx.abs();
                if k < 1 || k > tier || dy != k + 1 {
                    continue;
                }
                if volley_clear(pos, &at, dx.signum(), k, tier) {
                    return true;
                }
            }
        }
    }
    false
}

/// What a piece of height `tier` may do on `to`. Returns (can_move, can_capture, can_stack).
#[inline]
pub fn actions_on(pos: &Position, mover: Piece, tier: usize, to: usize) -> (bool, bool, bool) {
    let tower = &pos.board[to];
    let top = tower.top();
    if top.is_none() {
        return (true, false, false);
    }
    if tower.height() > tier {
        return (false, false, false);
    }
    if top.role() == Role::Marshal {
        return (false, top.color() != mover.color(), false);
    }
    let can_stack = tower.height() + 1 <= pos.mode.max_height()
        && (mover.role() != Role::Marshal || pos.mode.marshal_stacks());
    if top.color() == mover.color() {
        (false, false, can_stack)
    } else {
        (false, true, can_stack)
    }
}

/// Betrayal swaps every enemy piece of the tower or none: possible when the tower holds at least
/// one enemy piece and `hand` has a matching piece for each of them.
pub fn can_betray(tower: &Tower, color: Color, hand: &[u8; N_ROLES]) -> bool {
    let mut need = [0u8; N_ROLES];
    let mut any = false;
    for &p in tower.pieces() {
        if p.color() != color {
            need[p.role().idx()] += 1;
            any = true;
        }
    }
    any && (0..N_ROLES).all(|r| hand[r] >= need[r])
}

/// Whether `color`'s marshal could be captured if `color`'s opponent were to move now.
pub fn is_marshal_attacked(pos: &Position, color: Color) -> bool {
    let Some(target) = pos.find_marshal(color) else { return false };
    let need = pos.board[target].height();
    for s in 0..N_SQ {
        let tower = &pos.board[s];
        let top = tower.top();
        if top.is_none() || top.color() == color {
            continue;
        }
        // Capturing needs the attacker's tier to be at least the target tower's height.
        if tower.height() < need {
            continue;
        }
        if reaches(pos, s, target) {
            return true;
        }
    }
    false
}

fn can_drop_on(pos: &Position, color: Color, s: usize) -> bool {
    let tower = &pos.board[s];
    let top = tower.top();
    if top.is_none() {
        return true;
    }
    top.color() == color && top.role() != Role::Marshal && tower.height() + 1 <= pos.mode.max_height()
}

/// The furthest relative rank holding one of `color`'s pieces on top of a tower, or -1.
pub fn drop_frontier(pos: &Position, color: Color) -> i32 {
    let mut frontier = -1;
    for s in 0..N_SQ {
        let top = pos.board[s].top();
        if !top.is_none() && top.color() == color {
            frontier = frontier.max(relative_rank(s, color));
        }
    }
    frontier
}

fn drop_moves(pos: &Position, out: &mut Vec<Move>) {
    let color = pos.turn;
    let hand = &pos.hands[color.idx()];
    let drafting = pos.phase == Phase::Draft;
    let marshal_placed = hand[Role::Marshal.idx()] == 0;
    let limit = if drafting { 2 } else { drop_frontier(pos, color) };
    if hand.iter().all(|&c| c == 0) {
        return;
    }
    let mut targets = [0u8; N_SQ];
    let mut n = 0;
    for s in 0..N_SQ {
        if relative_rank(s, color) <= limit && can_drop_on(pos, color, s) {
            targets[n] = s as u8;
            n += 1;
        }
    }
    let targets = &targets[..n];
    if drafting && !marshal_placed {
        for &to in targets {
            out.push(Move::Drop { role: Role::Marshal, to, betray: false });
        }
        return;
    }
    for role in ROLES {
        if hand[role.idx()] == 0 {
            continue;
        }
        for &to in targets {
            out.push(Move::Drop { role, to, betray: false });
            if role == Role::Tactician && !drafting {
                let mut remaining = *hand;
                remaining[Role::Tactician.idx()] -= 1;
                if can_betray(&pos.board[to as usize], color, &remaining) {
                    out.push(Move::Drop { role, to, betray: true });
                }
            }
        }
    }
}

fn board_moves_from(pos: &Position, from: usize, reach: &mut Vec<u8>, out: &mut Vec<Move>) {
    let tower = &pos.board[from];
    let piece = tower.top();
    reach.clear();
    reachable(pos, from, reach);
    for &to in reach.iter() {
        let (mv, cap, stack) = actions_on(pos, piece, tower.height(), to as usize);
        let from = from as u8;
        if mv {
            out.push(Move::Board { from, to, action: Action::Move, betray: false });
        }
        if cap {
            out.push(Move::Board { from, to, action: Action::Capture, betray: false });
        }
        if stack {
            out.push(Move::Board { from, to, action: Action::Stack, betray: false });
            if piece.role() == Role::Tactician
                && can_betray(&pos.board[to as usize], piece.color(), &pos.hands[piece.color().idx()])
            {
                out.push(Move::Board { from, to, action: Action::Stack, betray: true });
            }
        }
    }
}

/// Moves allowed by piece movement, ignoring whether they expose the mover's marshal.
pub fn pseudo_legal_moves(pos: &Position, out: &mut Vec<Move>) {
    drop_moves(pos, out);
    if pos.phase == Phase::Draft {
        if pos.hands[pos.turn.idx()][Role::Marshal.idx()] == 0 {
            out.push(Move::Done);
        }
        return;
    }
    let mut reach = Vec::with_capacity(32);
    for s in 0..N_SQ {
        let top = pos.board[s].top();
        if !top.is_none() && top.color() == pos.turn {
            board_moves_from(pos, s, &mut reach, out);
        }
    }
}

/// Applies a move without validating it.
pub fn apply(pos: &mut Position, mv: Move) {
    let color = pos.turn;
    let ci = color.idx();

    fn land(pos: &mut Position, to: usize, piece: Piece, betray: bool) {
        let color = piece.color();
        if betray {
            let h = pos.board[to].height();
            for l in 0..h {
                let p = pos.board[to].p[l];
                if p.color() != color {
                    pos.hands[color.idx()][p.role().idx()] -= 1;
                    pos.board[to].p[l] = Piece::new(p.role(), color);
                }
            }
        }
        pos.board[to].push(piece);
    }

    match mv {
        Move::Board { from, to, action, betray } => {
            let (from, to) = (from as usize, to as usize);
            let piece = pos.board[from].pop();
            match action {
                Action::Move => {
                    pos.board[to] = Tower::EMPTY;
                    pos.board[to].push(piece);
                }
                Action::Capture => {
                    let old = pos.board[to];
                    let mut t = Tower::EMPTY;
                    for &p in old.pieces() {
                        if p.color() == color {
                            t.push(p);
                        }
                    }
                    t.push(piece);
                    pos.board[to] = t;
                }
                Action::Stack => land(pos, to, piece, betray),
            }
        }
        Move::Drop { role, to, betray } => {
            pos.hands[ci][role.idx()] -= 1;
            land(pos, to as usize, Piece::new(role, color), betray);
        }
        Move::Done => {
            pos.draft_done[ci] = true;
        }
    }

    if pos.phase == Phase::Play {
        pos.turn = color.opp();
        return;
    }
    if pos.hand_size(color) == 0 {
        pos.draft_done[ci] = true;
    }
    let second = pos.first_player.opp();
    let finished = if pos.free_draft {
        pos.draft_done[0] && pos.draft_done[1]
    } else {
        pos.draft_done[second.idx()]
    };
    if finished {
        pos.phase = Phase::Play;
        pos.draft_done = [true, true];
        pos.turn = pos.first_player;
        return;
    }
    if !pos.draft_done[color.opp().idx()] {
        pos.turn = color.opp();
    }
}

fn keeps_marshal_safe(pos: &Position, mv: Move, enemy_marshal: bool) -> bool {
    let color = pos.turn;
    let mut next = pos.clone();
    apply(&mut next, mv);
    (enemy_marshal && next.find_marshal(color.opp()).is_none()) || !is_marshal_attacked(&next, color)
}

/// Reference implementation: every pseudo-legal move is tried and checked.
pub fn legal_moves_naive(pos: &Position) -> Vec<Move> {
    let mut moves = Vec::with_capacity(128);
    pseudo_legal_moves(pos, &mut moves);
    if pos.phase == Phase::Draft {
        return moves;
    }
    let enemy_marshal = pos.find_marshal(pos.turn.opp()).is_some();
    moves.retain(|&mv| keeps_marshal_safe(pos, mv, enemy_marshal));
    moves
}

/// Pseudo-legal moves that do not leave the mover's marshal capturable. Capturing the enemy
/// marshal is always allowed (it ends the game).
///
/// Same result as `legal_moves_naive`, but skips the safety check for drops when the marshal is
/// not currently attacked: a drop only adds a blocker or raises a tower, and neither can open a
/// line (slides are blocked by any piece, jumps by taller towers), so it cannot expose the marshal.
pub fn legal_moves(pos: &Position) -> Vec<Move> {
    let mut moves = Vec::with_capacity(128);
    pseudo_legal_moves(pos, &mut moves);
    if pos.phase == Phase::Draft {
        return moves;
    }
    let color = pos.turn;
    let enemy_marshal = pos.find_marshal(color.opp()).is_some();
    let in_check = is_marshal_attacked(pos, color);
    moves.retain(|&mv| match mv {
        Move::Drop { .. } if !in_check => true,
        _ => keeps_marshal_safe(pos, mv, enemy_marshal),
    });
    moves
}
