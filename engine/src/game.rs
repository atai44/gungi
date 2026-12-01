//! A game in progress: position, history, repetition and outcome.

use crate::movegen::{apply, legal_moves, Move};
use crate::types::*;

pub const REPETITION_LIMIT: u32 = 4;

#[derive(Copy, Clone, Debug, PartialEq, Eq)]
pub enum Reason {
    /// The marshal was captured.
    Capture,
    /// The side to move has no move that keeps its marshal safe.
    Mate,
    /// Same position (board, hands, side to move) for the fourth time.
    Repetition,
    /// Only the two marshals remain, not adjacent, hands empty.
    Insufficient,
    /// Not a rulebook rule: games are cut after `max_plies` play-phase moves.
    PlyLimit,
}

impl Reason {
    pub fn name(self) -> &'static str {
        match self {
            Reason::Capture => "capture",
            Reason::Mate => "mate",
            Reason::Repetition => "repetition",
            Reason::Insufficient => "insufficient",
            Reason::PlyLimit => "ply_limit",
        }
    }
}

#[derive(Copy, Clone, Debug, PartialEq, Eq)]
pub struct Outcome {
    pub winner: Option<Color>,
    pub reason: Reason,
}

#[derive(Clone, Debug)]
pub struct Game {
    pub pos: Position,
    /// Repetition keys of every play-phase position reached so far (including the current one).
    keys: Vec<u64>,
    /// Total moves made (draft placements and declarations included).
    pub ply: u32,
    /// Moves made in the play phase.
    pub play_ply: u32,
    /// 0 = unlimited.
    pub max_plies: u32,
    outcome: Option<Outcome>,
    legal: Option<Vec<Move>>,
}

pub fn is_insufficient_material(pos: &Position) -> bool {
    if pos.phase != Phase::Play || pos.hand_size(Color::White) != 0 || pos.hand_size(Color::Black) != 0 {
        return false;
    }
    for t in pos.board.iter() {
        for &p in t.pieces() {
            if p.role() != Role::Marshal {
                return false;
            }
        }
    }
    match (pos.find_marshal(Color::White), pos.find_marshal(Color::Black)) {
        (Some(w), Some(b)) => {
            let touch = (file_of(w) - file_of(b)).abs() <= 1 && (rank_of(w) - rank_of(b)).abs() <= 1;
            !touch
        }
        _ => true,
    }
}

/// Soft score for games cut by the move limit, from `me`'s point of view: half a win at most,
/// growing with the difference in pieces still in the game (board + hand). This is an optional
/// training aid (not a rule): it gives self-play a learning signal when most games are drawn.
pub fn piece_balance_value(pos: &Position, me: Color) -> f32 {
    let mut count = [0i32; 2];
    for t in pos.board.iter() {
        for &p in t.pieces() {
            count[p.color().idx()] += 1;
        }
    }
    for c in 0..2 {
        count[c] += pos.hands[c].iter().map(|&x| x as i32).sum::<i32>();
    }
    let diff = (count[me.idx()] - count[me.opp().idx()]) as f32;
    0.5 * (diff / 4.0).tanh()
}

/// Outcome of a position, given how many times it has occurred (1 = first time) and the number of
/// play-phase moves made. When the game goes on, the legal moves are returned as well.
pub fn status_of(pos: &Position, rep_count: u32, play_ply: u32, max_plies: u32) -> (Option<Outcome>, Vec<Move>) {
    if pos.phase != Phase::Play {
        return (None, legal_moves(pos));
    }
    // The draft does not check marshal safety, so the first player may capture right away.
    if pos.find_marshal(pos.turn).is_none() {
        return (Some(Outcome { winner: Some(pos.turn.opp()), reason: Reason::Capture }), Vec::new());
    }
    if rep_count >= REPETITION_LIMIT {
        return (Some(Outcome { winner: None, reason: Reason::Repetition }), Vec::new());
    }
    if is_insufficient_material(pos) {
        return (Some(Outcome { winner: None, reason: Reason::Insufficient }), Vec::new());
    }
    let moves = legal_moves(pos);
    if moves.is_empty() {
        return (Some(Outcome { winner: Some(pos.turn.opp()), reason: Reason::Mate }), moves);
    }
    if max_plies > 0 && play_ply >= max_plies {
        return (Some(Outcome { winner: None, reason: Reason::PlyLimit }), Vec::new());
    }
    (None, moves)
}

impl Game {
    pub fn new(mode: Mode, max_plies: u32) -> Game {
        Game::from_position(Position::initial(mode), max_plies)
    }

    pub fn from_position(pos: Position, max_plies: u32) -> Game {
        let mut g = Game { pos, keys: Vec::new(), ply: 0, play_ply: 0, max_plies, outcome: None, legal: None };
        g.record();
        g.evaluate();
        g
    }

    pub fn outcome(&self) -> Option<Outcome> {
        self.outcome
    }

    pub fn is_over(&self) -> bool {
        self.outcome.is_some()
    }

    /// How many times the current position has occurred (1 = first time). 0 during the draft.
    pub fn repetition_count(&self) -> u32 {
        if self.pos.phase != Phase::Play {
            return 0;
        }
        let key = self.pos.repetition_key();
        self.keys.iter().filter(|&&k| k == key).count() as u32
    }

    pub fn legal_moves(&mut self) -> &[Move] {
        if self.outcome.is_some() {
            return &[];
        }
        if self.legal.is_none() {
            self.legal = Some(legal_moves(&self.pos));
        }
        self.legal.as_deref().unwrap()
    }

    /// Plays a move known to be legal (callers validate against `legal_moves`).
    pub fn play_unchecked(&mut self, mv: Move) {
        debug_assert!(self.outcome.is_none());
        let was_play = self.pos.phase == Phase::Play;
        apply(&mut self.pos, mv);
        self.ply += 1;
        if was_play {
            self.play_ply += 1;
        }
        self.legal = None;
        self.record();
        self.evaluate();
    }

    pub fn play(&mut self, mv: Move) -> Result<(), String> {
        if self.outcome.is_some() {
            return Err("game is over".into());
        }
        if !self.legal_moves().contains(&mv) {
            return Err(format!("illegal move {:?}", mv));
        }
        self.play_unchecked(mv);
        Ok(())
    }

    fn record(&mut self) {
        if self.pos.phase == Phase::Play {
            self.keys.push(self.pos.repetition_key());
        }
    }

    fn evaluate(&mut self) {
        if self.pos.phase != Phase::Play {
            return;
        }
        let (outcome, legal) = status_of(&self.pos, self.repetition_count(), self.play_ply, self.max_plies);
        self.outcome = outcome;
        if outcome.is_none() {
            self.legal = Some(legal);
        }
    }

    /// Repetition keys of the play-phase positions so far (for search code that tracks history itself).
    pub fn keys(&self) -> &[u64] {
        &self.keys
    }

    /// Result from `color`'s point of view: +1 win, -1 loss, 0 draw. None while in progress.
    pub fn result_for(&self, color: Color) -> Option<f32> {
        self.outcome.map(|o| match o.winner {
            None => 0.0,
            Some(w) if w == color => 1.0,
            Some(_) => -1.0,
        })
    }
}
