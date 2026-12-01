//! Neural-network encodings: state planes and a fixed action index space.
//!
//! Everything is expressed from the side to move's point of view: for Black the board is rotated
//! by 180 degrees (square s -> 80 - s), so "forward" is always towards higher ranks.

use crate::movegen::{Action, Move};
use crate::types::*;

pub const N_PLANES: usize = 151;
pub const STATE_SIZE: usize = N_PLANES * N_SQ;

/// 8 queen directions x 8 distances + 6 archer shots.
pub const N_DIR_PLANES: usize = 70;
/// Slot 0: move / stack on own / capture. Slot 1: stack on an enemy top. Slot 2: stack with betrayal.
pub const N_BOARD_PLANES: usize = 3 * N_DIR_PLANES;
/// 14 roles + tactician drop with betrayal.
pub const N_DROP_PLANES: usize = 15;
pub const N_POLICY_PLANES: usize = N_BOARD_PLANES + N_DROP_PLANES;
pub const ACTION_DONE: usize = N_POLICY_PLANES * N_SQ;
pub const N_ACTIONS: usize = ACTION_DONE + 1;

#[inline]
pub fn orient(s: usize, me: Color) -> usize {
    match me {
        Color::White => s,
        Color::Black => 80 - s,
    }
}

/// Writes `STATE_SIZE` floats (planes x 81, plane-major).
///
/// `rep_count`: times the position has occurred (1 = first). `play_ply`/`max_plies`: progress
/// towards the ply limit (0 = no limit).
pub fn encode_state(pos: &Position, rep_count: u32, play_ply: u32, max_plies: u32, out: &mut [f32]) {
    debug_assert_eq!(out.len(), STATE_SIZE);
    out.fill(0.0);
    let me = pos.turn;
    for s in 0..N_SQ {
        let t = &pos.board[s];
        if t.h == 0 {
            continue;
        }
        let o = orient(s, me);
        for (level, &p) in t.pieces().iter().enumerate() {
            let side = if p.color() == me { 0 } else { 1 };
            out[(level * 28 + side * 14 + p.role().idx()) * N_SQ + o] = 1.0;
        }
        let top = t.top();
        let side = if top.color() == me { 0 } else { 1 };
        out[(84 + side * 14 + top.role().idx()) * N_SQ + o] = 1.0;
        out[(112 + t.height() - 1) * N_SQ + o] = 1.0;
    }
    let mut fill = |plane: usize, v: f32| {
        if v != 0.0 {
            out[plane * N_SQ..(plane + 1) * N_SQ].fill(v);
        }
    };
    for (side, color) in [me, me.opp()].into_iter().enumerate() {
        for r in 0..N_ROLES {
            fill(115 + side * 14 + r, pos.hands[color.idx()][r] as f32 / 4.0);
        }
    }
    let b = |x: bool| if x { 1.0 } else { 0.0 };
    fill(143, b(pos.phase == Phase::Draft));
    fill(144, b(pos.phase == Phase::Draft && pos.draft_done[me.idx()]));
    fill(145, b(pos.phase == Phase::Draft && pos.draft_done[me.opp().idx()]));
    fill(146, b(pos.mode.max_height() == 3));
    fill(147, b(pos.mode.marshal_stacks()));
    fill(148, if max_plies > 0 { (play_ply as f32 / max_plies as f32).min(1.0) } else { 0.0 });
    fill(149, rep_count.saturating_sub(1).min(3) as f32 / 3.0);
    fill(150, b(pos.first_player == me));
}

/// Direction plane (0..70) for an offset in the mover's frame, or None if no piece moves that way.
#[inline]
pub fn dir_plane(dx: i32, dy: i32) -> Option<usize> {
    if dx == 0 && dy == 0 {
        return None;
    }
    if dx == 0 || dy == 0 || dx.abs() == dy.abs() {
        let dist = dx.abs().max(dy.abs()) as usize;
        let dir = match (dx.signum(), dy.signum()) {
            (0, 1) => 0,
            (1, 1) => 1,
            (1, 0) => 2,
            (1, -1) => 3,
            (0, -1) => 4,
            (-1, -1) => 5,
            (-1, 0) => 6,
            (-1, 1) => 7,
            _ => unreachable!(),
        };
        return Some(dir * 8 + dist - 1);
    }
    let k = dx.abs();
    if (1..=3).contains(&k) && dy == k + 1 {
        return Some(64 + (k as usize - 1) * 2 + if dx > 0 { 1 } else { 0 });
    }
    None
}

/// Index of a move in the fixed action space, from the mover's point of view.
pub fn action_index(pos: &Position, mv: Move) -> usize {
    let me = pos.turn;
    match mv {
        Move::Done => ACTION_DONE,
        Move::Drop { role, to, betray } => {
            let plane = N_BOARD_PLANES + if betray { 14 } else { role.idx() };
            plane * N_SQ + orient(to as usize, me)
        }
        Move::Board { from, to, action, betray } => {
            let f = orient(from as usize, me);
            let t = orient(to as usize, me);
            let p = dir_plane(file_of(t) - file_of(f), rank_of(t) - rank_of(f)).expect("unmappable move");
            let slot = if betray {
                2
            } else if action == Action::Stack {
                let top = pos.board[to as usize].top();
                if top.color() == me {
                    0
                } else {
                    1
                }
            } else {
                0
            };
            (slot * N_DIR_PLANES + p) * N_SQ + f
        }
    }
}

/// Permutation of the action space under a left-right mirror of the board (the game is
/// symmetric under it), for data augmentation: `mirror[a]` is the mirrored action.
pub fn mirror_actions() -> Vec<u32> {
    let mirror_sq = |s: usize| sq(8 - file_of(s), rank_of(s));
    let mirror_dir = |p: usize| -> usize {
        if p < 64 {
            let (dir, dist) = (p / 8, p % 8);
            ((8 - dir) % 8) * 8 + dist
        } else {
            p ^ 1
        }
    };
    let mut table = vec![0u32; N_ACTIONS];
    for plane in 0..N_POLICY_PLANES {
        let mplane = if plane < N_BOARD_PLANES {
            (plane / N_DIR_PLANES) * N_DIR_PLANES + mirror_dir(plane % N_DIR_PLANES)
        } else {
            plane
        };
        for s in 0..N_SQ {
            table[plane * N_SQ + s] = (mplane * N_SQ + mirror_sq(s)) as u32;
        }
    }
    table[ACTION_DONE] = ACTION_DONE as u32;
    table
}
