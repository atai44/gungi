//! Many games played side by side so network evaluations can be batched.
//!
//! Protocol (driven from Python):
//!   loop {
//!       n = pool.collect(states)        // advance every game until it needs the network
//!       if n == 0 { break }             // all games finished
//!       (logits, values) = net(states[..n]) routed by pool.pending_models()
//!       pool.feed(logits, values)
//!       records = pool.take_finished()
//!   }

use crate::agents::{choose_move, AgentSpec};
use crate::encode::{N_ACTIONS, STATE_SIZE};
use crate::game::Game;
use crate::mcts::{MctsConfig, Step, Tree};
use crate::notation::{move_to_string, to_fen};
use crate::rng::Rng;
use crate::types::*;
use rayon::prelude::*;
use std::sync::atomic::{AtomicUsize, Ordering};

#[derive(Copy, Clone, Debug)]
pub enum PlayerSpec {
    /// MCTS guided by network `model` with `sims` simulations per move.
    Net { model: u8, sims: u32 },
    Builtin(AgentSpec),
}

#[derive(Clone, Debug)]
pub struct PoolConfig {
    pub mode: Mode,
    pub max_plies: u32,
    pub parallel: usize,
    pub total_games: usize,
    /// Player A and player B.
    pub players: [PlayerSpec; 2],
    /// A plays White in even games and Black in odd games (otherwise always White).
    pub alternate_colors: bool,
    /// Self-play mode: root noise, playout-cap randomisation and training samples.
    pub selfplay: bool,
    /// Self-play only: simulations for "fast" moves, which are not recorded.
    pub sims_fast: u32,
    /// Self-play only: probability that a move gets a full search (and is recorded).
    pub p_full: f32,
    /// Moves are sampled with `temperature` while fewer than this many play-phase moves were made.
    pub temp_plies: u32,
    pub temperature: f32,
    pub mcts: MctsConfig,
    pub seed: u64,
}

#[derive(Clone, Debug)]
pub struct Sample {
    pub fen: String,
    pub rep: u32,
    pub play_ply: u32,
    pub turn: Color,
    pub actions: Vec<u32>,
    pub probs: Vec<f32>,
    /// Search value of the root for the side to move.
    pub q: f32,
    /// Final game result for the side to move (filled in when the game ends).
    pub z: f32,
}

#[derive(Clone, Debug)]
pub struct GameRecord {
    pub index: usize,
    pub a_is_white: bool,
    pub winner: Option<Color>,
    pub reason: &'static str,
    pub plies: u32,
    pub play_plies: u32,
    pub moves: Vec<String>,
    pub samples: Vec<Sample>,
}

struct Slot {
    game: Game,
    tree: Option<Tree>,
    budget: u32,
    full: bool,
    samples: Vec<Sample>,
    moves: Vec<String>,
    index: usize,
    a_is_white: bool,
    rng: Rng,
    active: bool,
    pending: bool,
    pending_model: u8,
    finished: Vec<GameRecord>,
}

pub struct Pool {
    cfg: PoolConfig,
    slots: Vec<Slot>,
    next_index: AtomicUsize,
    /// Slots waiting for an evaluation, in batch order.
    order: Vec<usize>,
    pub games_finished: usize,
}

impl Slot {
    fn start(&mut self, cfg: &PoolConfig, index: usize) {
        self.game = Game::new(cfg.mode, cfg.max_plies);
        self.tree = None;
        self.samples.clear();
        self.moves.clear();
        self.index = index;
        self.a_is_white = !cfg.alternate_colors || index % 2 == 0;
        self.rng = Rng::new(cfg.seed ^ (index as u64).wrapping_mul(0x9e3779b97f4a7c15));
        self.active = true;
        self.pending = false;
    }

    fn finalize(&mut self, adjudicate: bool) {
        let outcome = self.game.outcome().expect("finalize on unfinished game");
        let mut samples = std::mem::take(&mut self.samples);
        let soft = adjudicate
            && matches!(outcome.reason, crate::game::Reason::PlyLimit | crate::game::Reason::Repetition);
        for s in samples.iter_mut() {
            s.z = match outcome.winner {
                None if soft => crate::game::piece_balance_value(&self.game.pos, s.turn),
                None => 0.0,
                Some(w) if w == s.turn => 1.0,
                Some(_) => -1.0,
            };
        }
        self.finished.push(GameRecord {
            index: self.index,
            a_is_white: self.a_is_white,
            winner: outcome.winner,
            reason: outcome.reason.name(),
            plies: self.game.ply,
            play_plies: self.game.play_ply,
            moves: std::mem::take(&mut self.moves),
            samples,
        });
    }

    fn play(&mut self, mv: crate::movegen::Move) {
        self.moves.push(move_to_string(&self.game.pos, mv));
        self.game.play_unchecked(mv);
    }

    /// Advances until the slot needs a network evaluation or has nothing left to do.
    fn advance(&mut self, cfg: &PoolConfig, next_index: &AtomicUsize) {
        loop {
            if !self.active || self.pending {
                return;
            }
            if self.game.is_over() {
                self.finalize(cfg.selfplay && cfg.mcts.adjudicate);
                let index = next_index.fetch_add(1, Ordering::Relaxed);
                if index < cfg.total_games {
                    self.start(cfg, index);
                } else {
                    self.active = false;
                }
                continue;
            }
            let a_to_move = (self.game.pos.turn == Color::White) == self.a_is_white;
            let player = cfg.players[if a_to_move { 0 } else { 1 }];
            match player {
                PlayerSpec::Builtin(spec) => {
                    let (mv, _) = choose_move(&mut self.game, &spec, &mut self.rng);
                    self.play(mv);
                }
                PlayerSpec::Net { model, sims } => {
                    if self.tree.is_none() {
                        self.full = !cfg.selfplay || cfg.p_full >= 1.0 || self.rng.f32() < cfg.p_full;
                        self.budget = if self.full { sims } else { cfg.sims_fast }.max(2);
                        self.tree = Some(Tree::new(&self.game, cfg.mcts));
                    }
                    let tree = self.tree.as_mut().unwrap();
                    match tree.advance(self.budget) {
                        Step::NeedEval => {
                            self.pending = true;
                            self.pending_model = model;
                            return;
                        }
                        Step::Done => {
                            let temperature =
                                if self.game.play_ply < cfg.temp_plies { cfg.temperature } else { 0.0 };
                            let mv = tree.pick(temperature, &mut self.rng);
                            if cfg.selfplay && self.full {
                                let edges = tree.root_edges();
                                let total: u32 = edges.iter().map(|e| e.n).sum();
                                if total > 0 {
                                    let mut actions = Vec::new();
                                    let mut probs = Vec::new();
                                    for e in edges {
                                        if e.n > 0 {
                                            actions.push(e.action);
                                            probs.push(e.n as f32 / total as f32);
                                        }
                                    }
                                    self.samples.push(Sample {
                                        fen: to_fen(&self.game.pos),
                                        rep: self.game.repetition_count(),
                                        play_ply: self.game.play_ply,
                                        turn: self.game.pos.turn,
                                        actions,
                                        probs,
                                        q: tree.root_value(),
                                        z: 0.0,
                                    });
                                }
                            }
                            self.tree = None;
                            self.play(mv);
                        }
                    }
                }
            }
        }
    }
}

impl Pool {
    pub fn new(cfg: PoolConfig) -> Pool {
        let parallel = cfg.parallel.min(cfg.total_games).max(1);
        let mut slots = Vec::with_capacity(parallel);
        for i in 0..parallel {
            let mut slot = Slot {
                game: Game::new(cfg.mode, cfg.max_plies),
                tree: None,
                budget: 0,
                full: false,
                samples: Vec::new(),
                moves: Vec::new(),
                index: 0,
                a_is_white: true,
                rng: Rng::new(0),
                active: false,
                pending: false,
                pending_model: 0,
                finished: Vec::new(),
            };
            slot.start(&cfg, i);
            slots.push(slot);
        }
        Pool { cfg, slots, next_index: AtomicUsize::new(parallel), order: Vec::new(), games_finished: 0 }
    }

    /// Advances all games and writes one encoded state per waiting game into `states`
    /// (which must hold at least `parallel * STATE_SIZE` floats). Returns the batch size.
    pub fn collect(&mut self, states: &mut [f32]) -> usize {
        let cfg = &self.cfg;
        let next = &self.next_index;
        self.slots.par_iter_mut().for_each(|slot| slot.advance(cfg, next));
        self.order.clear();
        for (i, slot) in self.slots.iter().enumerate() {
            if slot.pending {
                self.order.push(i);
            }
        }
        let n = self.order.len();
        let slots = &self.slots;
        states[..n * STATE_SIZE]
            .par_chunks_mut(STATE_SIZE)
            .zip(self.order.par_iter())
            .for_each(|(chunk, &i)| slots[i].tree.as_ref().unwrap().encode_pending(chunk));
        n
    }

    /// Network id requested by each row of the last batch.
    pub fn pending_models(&self) -> Vec<u8> {
        self.order.iter().map(|&i| self.slots[i].pending_model).collect()
    }

    /// Feeds the network outputs for the last batch: `logits` is n x N_ACTIONS, `values` is n.
    pub fn feed(&mut self, logits: &[f32], values: &[f32]) {
        let n = self.order.len();
        assert_eq!(values.len(), n);
        assert_eq!(logits.len(), n * N_ACTIONS);
        let selfplay = self.cfg.selfplay;
        // Mark which slots are in the batch, then walk slots and batch rows together.
        let mut row_of = vec![usize::MAX; self.slots.len()];
        for (row, &i) in self.order.iter().enumerate() {
            row_of[i] = row;
        }
        self.slots.par_iter_mut().zip(row_of.par_iter()).for_each(|(slot, &row)| {
            if row == usize::MAX {
                return;
            }
            let noise = selfplay && slot.full;
            let Slot { tree, rng, .. } = slot;
            tree.as_mut().unwrap().expand(
                &logits[row * N_ACTIONS..(row + 1) * N_ACTIONS],
                values[row],
                if noise { Some(rng) } else { None },
            );
            slot.pending = false;
        });
        self.order.clear();
    }

    pub fn take_finished(&mut self) -> Vec<GameRecord> {
        let mut out = Vec::new();
        for slot in self.slots.iter_mut() {
            out.append(&mut slot.finished);
        }
        self.games_finished += out.len();
        out
    }

    pub fn parallel(&self) -> usize {
        self.slots.len()
    }
}

/// Plays `games` games between two built-in agents in parallel. Returns one record per game.
pub fn builtin_match(
    a: AgentSpec,
    b: AgentSpec,
    games: usize,
    mode: Mode,
    max_plies: u32,
    seed: u64,
) -> Vec<GameRecord> {
    (0..games)
        .into_par_iter()
        .map(|index| {
            let mut rng = Rng::new(seed ^ (index as u64).wrapping_mul(0x9e3779b97f4a7c15));
            let a_is_white = index % 2 == 0;
            let mut game = Game::new(mode, max_plies);
            let mut moves = Vec::new();
            while !game.is_over() {
                let a_to_move = (game.pos.turn == Color::White) == a_is_white;
                let spec = if a_to_move { a } else { b };
                let (mv, _) = choose_move(&mut game, &spec, &mut rng);
                moves.push(move_to_string(&game.pos, mv));
                game.play_unchecked(mv);
            }
            let outcome = game.outcome().unwrap();
            GameRecord {
                index,
                a_is_white,
                winner: outcome.winner,
                reason: outcome.reason.name(),
                plies: game.ply,
                play_plies: game.play_ply,
                moves,
                samples: Vec::new(),
            }
        })
        .collect()
}
