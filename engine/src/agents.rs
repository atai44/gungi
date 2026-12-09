//! Built-in reference agents: a fixed "ladder" used as a common yardstick for rating learners.
//!
//! - `random`: uniform over legal moves.
//! - `ab:<depth>`: alpha-beta search to a fixed depth over a hand-written material evaluation.
//!   Depth 1 is a greedy one-ply player. A small random tie-break (`noise`, in evaluation
//!   points) keeps repeated games from being identical.

use crate::game::Game;
use crate::movegen::{apply, is_marshal_attacked, pseudo_legal_moves, Action, Move};
use crate::rng::Rng;
use crate::types::*;

#[derive(Copy, Clone, Debug, PartialEq)]
pub enum AgentSpec {
    Random,
    /// `eps`: probability of playing a uniformly random legal move instead of searching.
    /// `solid`: draft a fixed, defended formation instead of placing pieces at random.
    AlphaBeta { depth: u32, noise: f32, eps: f32, solid: bool },
}

impl AgentSpec {
    /// "random", "ab:2", "ab:3:0.25" (depth, optional epsilon: share of random moves).
    /// "abs:..." is the same searcher with the solid draft.
    pub fn parse(text: &str) -> Result<AgentSpec, String> {
        let parts: Vec<&str> = text.split(':').collect();
        match parts[0] {
            "random" => Ok(AgentSpec::Random),
            "ab" | "abs" => {
                let depth = parts.get(1).and_then(|d| d.parse().ok()).ok_or("ab needs a depth, e.g. ab:2")?;
                let eps = match parts.get(2) {
                    Some(n) => n.parse().map_err(|_| "bad epsilon")?,
                    None => 0.0,
                };
                Ok(AgentSpec::AlphaBeta { depth, noise: 0.3, eps, solid: parts[0] == "abs" })
            }
            other => Err(format!("unknown agent {other}")),
        }
    }
}

/// Rough piece values (marshal handled as win/loss).
pub const VALUES: [f32; N_ROLES] = [0.0, 9.0, 8.0, 5.0, 4.0, 4.0, 4.0, 4.0, 3.0, 1.5, 5.0, 4.0, 4.0, 3.0];
const WIN: f32 = 10_000.0;

/// Material evaluation from `me`'s point of view.
pub fn evaluate(pos: &Position, me: Color) -> f32 {
    let mut score = [0.0f32; 2];
    for s in 0..N_SQ {
        let t = &pos.board[s];
        let h = t.height();
        for (level, &p) in t.pieces().iter().enumerate() {
            let v = VALUES[p.role().idx()];
            let c = p.color().idx();
            if level + 1 == h {
                // Top pieces are active; height adds reach, advancement adds pressure.
                score[c] += v + 0.25 * (h as f32 - 1.0) + 0.03 * relative_rank(s, p.color()) as f32;
            } else {
                // Covered pieces cannot move until uncovered.
                score[c] += 0.6 * v;
            }
        }
    }
    for c in 0..2 {
        for r in 0..N_ROLES {
            score[c] += 0.8 * VALUES[r] * pos.hands[c][r] as f32;
        }
    }
    score[me.idx()] - score[me.opp().idx()]
}

/// Plain piece count by value: every piece counts in full wherever it is (board, covered or in
/// hand). Used as a second opinion that gives no credit for pins, height or development.
pub fn evaluate_material(pos: &Position, me: Color) -> f32 {
    let mut score = [0.0f32; 2];
    for t in pos.board.iter() {
        for &p in t.pieces() {
            score[p.color().idx()] += VALUES[p.role().idx()];
        }
    }
    for c in 0..2 {
        for r in 0..N_ROLES {
            score[c] += VALUES[r] * pos.hands[c][r] as f32;
        }
    }
    score[me.idx()] - score[me.opp().idx()]
}

struct Search {
    nodes: u64,
    buf: Vec<Vec<Move>>,
    /// Evaluate leaves with `evaluate_material` instead of `evaluate`.
    material_only: bool,
    /// Resolve captures at the leaves (quiescence) instead of evaluating statically. Used by the
    /// analysis oracle; the ladder agents keep the plain search they were calibrated with.
    quiesce: bool,
}

const QUIESCE_PLIES: u32 = 6;

fn order_key(pos: &Position, mv: Move) -> i32 {
    match mv {
        Move::Board { to, action: Action::Capture, .. } => {
            let mut gain = 0.0;
            for &p in pos.board[to as usize].pieces() {
                if p.color() != pos.turn {
                    gain += if p.role() == Role::Marshal { 1000.0 } else { VALUES[p.role().idx()] };
                }
            }
            -(1000 + (gain * 10.0) as i32)
        }
        Move::Board { .. } => -10,
        Move::Drop { .. } => 0,
        Move::Done => 5,
    }
}

impl Search {
    #[inline]
    fn eval(&self, pos: &Position, me: Color) -> f32 {
        if self.material_only {
            evaluate_material(pos, me)
        } else {
            evaluate(pos, me)
        }
    }

    /// Negamax over pseudo-legal moves; losing the marshal is the terminal condition, so mates
    /// ("no safe move") are found one ply later as forced marshal captures.
    fn negamax(&mut self, pos: &Position, depth: u32, mut alpha: f32, beta: f32, ply: u32) -> f32 {
        self.nodes += 1;
        let me = pos.turn;
        if pos.phase == Phase::Play {
            if pos.find_marshal(me).is_none() {
                return -(WIN - ply as f32);
            }
            if is_marshal_attacked(pos, me.opp()) {
                // The side to move captures the marshal.
                return WIN - ply as f32 - 1.0;
            }
        }
        if depth == 0 {
            if self.quiesce && pos.phase == Phase::Play {
                return self.quiescence(pos, alpha, beta, ply, QUIESCE_PLIES);
            }
            return self.eval(pos, me);
        }
        let mut moves = std::mem::take(&mut self.buf[ply as usize]);
        moves.clear();
        pseudo_legal_moves(pos, &mut moves);
        moves.sort_by_key(|&m| order_key(pos, m));
        let mut best = -(WIN - ply as f32);
        for &mv in moves.iter() {
            let mut next = pos.clone();
            apply(&mut next, mv);
            let v = if next.turn == me {
                self.negamax(&next, depth - 1, alpha, beta, ply + 1)
            } else {
                -self.negamax(&next, depth - 1, -beta, -alpha, ply + 1)
            };
            if v > best {
                best = v;
            }
            if best > alpha {
                alpha = best;
            }
            if alpha >= beta {
                break;
            }
        }
        self.buf[ply as usize] = moves;
        best
    }
}

impl Search {
    /// Capture-only search with stand-pat, so a line is not judged in the middle of an exchange.
    fn quiescence(&mut self, pos: &Position, mut alpha: f32, beta: f32, ply: u32, left: u32) -> f32 {
        self.nodes += 1;
        let me = pos.turn;
        if pos.find_marshal(me).is_none() {
            return -(WIN - ply as f32);
        }
        if is_marshal_attacked(pos, me.opp()) {
            return WIN - ply as f32 - 1.0;
        }
        let stand = self.eval(pos, me);
        if left == 0 || stand >= beta {
            return stand;
        }
        if stand > alpha {
            alpha = stand;
        }
        let mut moves = Vec::with_capacity(64);
        pseudo_legal_moves(pos, &mut moves);
        moves.retain(|m| matches!(m, Move::Board { action: Action::Capture, .. }));
        moves.sort_by_key(|&m| order_key(pos, m));
        let mut best = stand;
        for &mv in moves.iter() {
            let mut next = pos.clone();
            apply(&mut next, mv);
            let v = -self.quiescence(&next, -beta, -alpha, ply + 1, left - 1);
            if v > best {
                best = v;
            }
            if best > alpha {
                alpha = best;
            }
            if alpha >= beta {
                break;
            }
        }
        best
    }
}

/// Draft placement heuristic shared by the alpha-beta agents (search is pointless in the draft):
/// marshal on the back rank, then random non-stacking placements; after 15 pieces are placed,
/// stops with probability 0.15 per turn.
fn draft_move(game: &mut Game, rng: &mut Rng) -> Move {
    let pos = game.pos.clone();
    let me = pos.turn;
    let legal = game.legal_moves().to_vec();
    let placed = 25 - pos.hand_size(me);
    if legal.contains(&Move::Done) && placed >= 15 && rng.f32() < 0.15 {
        return Move::Done;
    }
    let good: Vec<Move> = legal
        .iter()
        .copied()
        .filter(|&m| match m {
            Move::Drop { role, to, .. } => {
                let to = to as usize;
                let rr = relative_rank(to, me);
                if role == Role::Marshal {
                    rr == 0 && (2..=6).contains(&file_of(to))
                } else {
                    pos.board[to].h == 0
                }
            }
            _ => false,
        })
        .collect();
    if !good.is_empty() {
        return good[rng.below(good.len())];
    }
    let drops: Vec<Move> = legal.iter().copied().filter(|m| matches!(m, Move::Drop { .. })).collect();
    if !drops.is_empty() {
        return drops[rng.below(drops.len())];
    }
    legal[rng.below(legal.len())]
}

/// The solid draft formation, as (file, relative rank, role) from the drafting side's point of
/// view, grouped by priority: the Marshal, the squares next to it, the front screen, the wings.
/// Every line into the Marshal is blocked next to it, and d1/f1 stay empty as flight squares
/// (a boxed-in Marshal is mated by any check). 19 pieces; 6 stay in hand.
const SOLID_TIERS: [&[(i32, i32, Role)]; 4] = [
    &[(4, 0, Role::Marshal)],
    &[(4, 1, Role::Major), (3, 1, Role::Fortress), (5, 1, Role::Fortress), (2, 0, Role::General), (6, 0, Role::Lieutenant)],
    &[(4, 2, Role::Soldier), (3, 2, Role::Samurai), (5, 2, Role::Samurai), (2, 2, Role::Soldier), (6, 2, Role::Soldier)],
    &[
        (2, 1, Role::Lancer),
        (6, 1, Role::Lancer),
        (1, 1, Role::Archer),
        (7, 1, Role::Archer),
        (1, 0, Role::Spy),
        (7, 0, Role::Spy),
        (0, 2, Role::Rider),
        (8, 2, Role::Rider),
    ],
];

fn solid_square(file: i32, rank: i32, mirror: bool, me: Color) -> usize {
    let f = if mirror { 8 - file } else { file };
    let s = sq(f, rank);
    match me {
        Color::White => s,
        Color::Black => 80 - s,
    }
}

/// Places the next piece of the solid formation; says done once the formation is complete. The
/// formation is used as is or mirrored left-right (chosen at random, then read back from the
/// board), and pieces of equal priority come in random order.
fn solid_draft_move(game: &mut Game, rng: &mut Rng) -> Move {
    let pos = game.pos.clone();
    let me = pos.turn;
    let legal = game.legal_moves().to_vec();
    let own = |s: usize, role: Role| pos.board[s].top() == Piece::new(role, me);
    let count = |mirror: bool| {
        SOLID_TIERS.iter().flat_map(|t| t.iter()).filter(|&&(f, r, role)| own(solid_square(f, r, mirror, me), role)).count()
    };
    let (plain, mirrored) = (count(false), count(true));
    let mirror = if plain == mirrored { rng.f32() < 0.5 } else { mirrored > plain };
    for tier in SOLID_TIERS.iter() {
        let open: Vec<Move> = tier
            .iter()
            .filter_map(|&(f, r, role)| {
                let s = solid_square(f, r, mirror, me);
                let mv = Move::Drop { role, to: s as u8, betray: false };
                (!own(s, role) && legal.contains(&mv)).then_some(mv)
            })
            .collect();
        if !open.is_empty() {
            return open[rng.below(open.len())];
        }
    }
    if legal.contains(&Move::Done) {
        return Move::Done;
    }
    legal[rng.below(legal.len())]
}

/// Exact alpha-beta score (material points, from the mover's point of view) of every legal move
/// at the given search depth, optionally resolving captures at the leaves. Wins/losses are
/// reported as about +-10000.
pub fn score_moves(game: &mut Game, depth: u32, quiesce: bool, material_only: bool) -> Vec<(Move, f32)> {
    let legal = game.legal_moves().to_vec();
    let pos = game.pos.clone();
    let me = pos.turn;
    let mut search = Search { nodes: 0, buf: vec![Vec::new(); depth as usize + 2], material_only, quiesce };
    legal
        .into_iter()
        .map(|mv| {
            let mut next = pos.clone();
            apply(&mut next, mv);
            let v = if next.turn == me {
                search.negamax(&next, depth - 1, f32::NEG_INFINITY, f32::INFINITY, 1)
            } else {
                -search.negamax(&next, depth - 1, f32::NEG_INFINITY, f32::INFINITY, 1)
            };
            (mv, v)
        })
        .collect()
}

/// Chooses a move for the side to move. Returns (move, nodes searched).
pub fn choose_move(game: &mut Game, spec: &AgentSpec, rng: &mut Rng) -> (Move, u64) {
    let legal = game.legal_moves().to_vec();
    assert!(!legal.is_empty(), "no legal moves");
    match *spec {
        AgentSpec::Random => (legal[rng.below(legal.len())], 0),
        AgentSpec::AlphaBeta { depth, noise, eps, solid } => {
            if game.pos.phase == Phase::Draft {
                return (if solid { solid_draft_move(game, rng) } else { draft_move(game, rng) }, 0);
            }
            if eps > 0.0 && rng.f32() < eps {
                return (legal[rng.below(legal.len())], 0);
            }
            let pos = game.pos.clone();
            let me = pos.turn;
            let mut search =
                Search { nodes: 0, buf: vec![Vec::new(); depth as usize + 2], material_only: false, quiesce: false };
            let mut moves = legal;
            moves.sort_by_key(|&m| order_key(&pos, m));
            let mut best = f32::NEG_INFINITY;
            let mut scored: Vec<(Move, f32)> = Vec::with_capacity(moves.len());
            for &mv in &moves {
                let mut next = pos.clone();
                apply(&mut next, mv);
                // Window opened by `noise` below the best so far, so every move within `noise`
                // of the best gets an exact score.
                let alpha = best - noise;
                let v = if next.turn == me {
                    search.negamax(&next, depth - 1, alpha, f32::INFINITY, 1)
                } else {
                    -search.negamax(&next, depth - 1, f32::NEG_INFINITY, -alpha, 1)
                };
                scored.push((mv, v));
                if v > best {
                    best = v;
                }
            }
            let mut pick = scored[0].0;
            let mut pick_score = f32::NEG_INFINITY;
            for &(mv, v) in &scored {
                if v >= best - noise {
                    let jittered = v + noise * rng.f32();
                    if jittered > pick_score {
                        pick_score = jittered;
                        pick = mv;
                    }
                }
            }
            (pick, search.nodes)
        }
    }
}
