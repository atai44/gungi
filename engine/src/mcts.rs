//! PUCT Monte-Carlo tree search with externally evaluated leaves (AlphaZero style).
//!
//! The tree never calls a network itself: `advance` walks down to a leaf that needs evaluation and
//! parks there; the caller evaluates the leaf (in a batch with other trees) and calls `expand`.

use crate::encode::{action_index, encode_state, N_ACTIONS};
use crate::game::{piece_balance_value, status_of, Game, Outcome, Reason};
use crate::movegen::{apply, Move};
use crate::rng::Rng;
use crate::types::*;

#[derive(Copy, Clone, Debug)]
pub struct MctsConfig {
    pub c_puct: f32,
    /// First-play urgency: unvisited children are valued at the parent's value minus this.
    pub fpu_reduction: f32,
    pub dirichlet_alpha: f32,
    pub dirichlet_eps: f32,
    /// Score move-limit and repetition draws by piece balance instead of 0 (training aid, see `piece_balance_value`).
    pub adjudicate: bool,
}

impl Default for MctsConfig {
    fn default() -> Self {
        MctsConfig { c_puct: 1.5, fpu_reduction: 0.2, dirichlet_alpha: 0.3, dirichlet_eps: 0.25, adjudicate: false }
    }
}

const NO_CHILD: u32 = u32::MAX;

pub struct Edge {
    pub mv: Move,
    pub action: u32,
    pub prior: f32,
    pub n: u32,
    /// Sum of backed-up values from the point of view of the player moving at the parent.
    pub w: f32,
    child: u32,
}

struct Node {
    pos: Position,
    play_ply: u32,
    rep: u32,
    key: u64,
    edges: Vec<Edge>,
    n: u32,
    w: f32,
    expanded: bool,
    /// Game result from the point of view of the side to move here, if the game is over.
    terminal: Option<f32>,
    /// Legal moves computed when the node was created, consumed by `expand`.
    legal: Vec<Move>,
}

pub enum Step {
    /// A leaf is parked and waits for `expand`.
    NeedEval,
    /// The simulation budget is used up (or the root is terminal).
    Done,
}

pub struct Tree {
    nodes: Vec<Node>,
    /// Repetition keys of the game up to and including the root.
    base_keys: Vec<u64>,
    max_plies: u32,
    path: Vec<(u32, u32)>,
    pending: u32,
    pub sims: u32,
    cfg: MctsConfig,
}

fn result_value(outcome: Outcome, me: Color) -> f32 {
    match outcome.winner {
        None => 0.0,
        Some(w) if w == me => 1.0,
        Some(_) => -1.0,
    }
}

impl Tree {
    pub fn new(game: &Game, cfg: MctsConfig) -> Tree {
        let mut tree = Tree {
            nodes: Vec::with_capacity(256),
            base_keys: game.keys().to_vec(),
            max_plies: game.max_plies,
            path: Vec::with_capacity(64),
            pending: NO_CHILD,
            sims: 0,
            cfg,
        };
        let rep = game.repetition_count();
        let root = tree.make_node(game.pos.clone(), game.play_ply, rep);
        tree.nodes.push(root);
        tree
    }

    fn make_node(&self, pos: Position, play_ply: u32, rep: u32) -> Node {
        let (outcome, legal) = status_of(&pos, rep, play_ply, self.max_plies);
        let terminal = outcome.map(|o| {
            if self.cfg.adjudicate && matches!(o.reason, Reason::PlyLimit | Reason::Repetition) {
                piece_balance_value(&pos, pos.turn)
            } else {
                result_value(o, pos.turn)
            }
        });
        let key = if pos.phase == Phase::Play { pos.repetition_key() } else { 0 };
        Node { pos, play_ply, rep, key, edges: Vec::new(), n: 0, w: 0.0, expanded: false, terminal, legal }
    }

    fn select_edge(&self, node: &Node) -> usize {
        let parent_q = if node.n > 0 { node.w / node.n as f32 } else { 0.0 };
        let fpu = parent_q - self.cfg.fpu_reduction;
        let sqrt_n = ((node.n + 1) as f32).sqrt();
        let mut best = 0;
        let mut best_score = f32::NEG_INFINITY;
        for (i, e) in node.edges.iter().enumerate() {
            let q = if e.n > 0 { e.w / e.n as f32 } else { fpu };
            let u = self.cfg.c_puct * e.prior * sqrt_n / (1.0 + e.n as f32);
            let score = q + u;
            if score > best_score {
                best_score = score;
                best = i;
            }
        }
        best
    }

    /// Backs `value` (from the point of view of `leaf_turn`) up the current path.
    fn backup(&mut self, leaf: u32, value: f32) {
        let leaf_turn = self.nodes[leaf as usize].pos.turn;
        {
            let node = &mut self.nodes[leaf as usize];
            node.n += 1;
            node.w += value;
        }
        for &(ni, ei) in self.path.iter() {
            let node = &mut self.nodes[ni as usize];
            let v = if node.pos.turn == leaf_turn { value } else { -value };
            // node.n / node.w mirror the totals over its edges (value for the mover at the node).
            let edge = &mut node.edges[ei as usize];
            edge.n += 1;
            edge.w += v;
        }
        // Interior node totals: every node on the path except the leaf gets its mover's value.
        for &(ni, _) in self.path.iter() {
            let node = &mut self.nodes[ni as usize];
            let v = if node.pos.turn == leaf_turn { value } else { -value };
            node.n += 1;
            node.w += v;
        }
        self.sims += 1;
    }

    /// Runs simulations until one needs a network evaluation or `budget` simulations are done.
    pub fn advance(&mut self, budget: u32) -> Step {
        debug_assert!(self.pending == NO_CHILD);
        if self.nodes[0].terminal.is_some() {
            return Step::Done;
        }
        while self.sims < budget {
            self.path.clear();
            let mut cur = 0u32;
            loop {
                let node = &self.nodes[cur as usize];
                if let Some(v) = node.terminal {
                    self.backup(cur, v);
                    break;
                }
                if !node.expanded {
                    self.pending = cur;
                    return Step::NeedEval;
                }
                let ei = self.select_edge(node);
                let child = node.edges[ei].child;
                self.path.push((cur, ei as u32));
                if child != NO_CHILD {
                    cur = child;
                    continue;
                }
                // Create the child.
                let mv = node.edges[ei].mv;
                let mut pos = node.pos.clone();
                let was_play = pos.phase == Phase::Play;
                apply(&mut pos, mv);
                let play_ply = node.play_ply + was_play as u32;
                let rep = if pos.phase == Phase::Play {
                    let key = pos.repetition_key();
                    let mut count = 1 + self.base_keys.iter().filter(|&&k| k == key).count() as u32;
                    // Positions on the path below the root (the root itself is in base_keys).
                    for &(ni, _) in self.path.iter().skip(1) {
                        if self.nodes[ni as usize].key == key && self.nodes[ni as usize].pos.phase == Phase::Play {
                            count += 1;
                        }
                    }
                    count
                } else {
                    0
                };
                let new = self.make_node(pos, play_ply, rep);
                let idx = self.nodes.len() as u32;
                self.nodes.push(new);
                self.nodes[cur as usize].edges[ei].child = idx;
                cur = idx;
            }
        }
        Step::Done
    }

    /// Encodes the parked leaf for the network.
    pub fn encode_pending(&self, out: &mut [f32]) {
        let node = &self.nodes[self.pending as usize];
        encode_state(&node.pos, node.rep, node.play_ply, self.max_plies, out);
    }

    /// Expands the parked leaf with network outputs: `logits` over the whole action space and a
    /// value in [-1, 1] for the side to move at the leaf. Optionally mixes Dirichlet noise into the
    /// priors when the leaf is the root.
    pub fn expand(&mut self, logits: &[f32], value: f32, root_noise: Option<&mut Rng>) {
        debug_assert_eq!(logits.len(), N_ACTIONS);
        let idx = self.pending;
        self.pending = NO_CHILD;
        let cfg = self.cfg;
        let node = &mut self.nodes[idx as usize];
        let legal = std::mem::take(&mut node.legal);
        let mut edges: Vec<Edge> = Vec::with_capacity(legal.len());
        let mut max = f32::NEG_INFINITY;
        for &mv in &legal {
            let action = action_index(&node.pos, mv) as u32;
            let l = logits[action as usize];
            if l > max {
                max = l;
            }
            edges.push(Edge { mv, action, prior: l, n: 0, w: 0.0, child: NO_CHILD });
        }
        let mut sum = 0.0;
        for e in edges.iter_mut() {
            e.prior = (e.prior - max).exp();
            sum += e.prior;
        }
        for e in edges.iter_mut() {
            e.prior /= sum;
        }
        if idx == 0 {
            if let Some(rng) = root_noise {
                let mut noise: Vec<f64> = (0..edges.len()).map(|_| rng.gamma(cfg.dirichlet_alpha as f64)).collect();
                let total: f64 = noise.iter().sum::<f64>().max(1e-300);
                for x in noise.iter_mut() {
                    *x /= total;
                }
                for (e, &x) in edges.iter_mut().zip(noise.iter()) {
                    e.prior = (1.0 - cfg.dirichlet_eps) * e.prior + cfg.dirichlet_eps * x as f32;
                }
            }
        }
        node.edges = edges;
        node.expanded = true;
        self.backup(idx, value.clamp(-1.0, 1.0));
    }

    pub fn root_edges(&self) -> &[Edge] {
        &self.nodes[0].edges
    }

    /// Mean value of the root for the side to move.
    pub fn root_value(&self) -> f32 {
        let root = &self.nodes[0];
        if root.n > 0 {
            root.w / root.n as f32
        } else {
            0.0
        }
    }

    /// Picks a root move from the visit counts. `temperature == 0` takes the most visited
    /// (ties broken at random); otherwise samples proportionally to n^(1/temperature).
    pub fn pick(&self, temperature: f32, rng: &mut Rng) -> Move {
        let edges = self.root_edges();
        assert!(!edges.is_empty());
        if temperature <= 1e-6 {
            let best = edges.iter().map(|e| e.n).max().unwrap();
            let ties: Vec<&Edge> = edges.iter().filter(|e| e.n == best).collect();
            return ties[rng.below(ties.len())].mv;
        }
        let weights: Vec<f64> = edges.iter().map(|e| (e.n as f64).powf(1.0 / temperature as f64)).collect();
        let total: f64 = weights.iter().sum();
        if total <= 0.0 {
            return edges[rng.below(edges.len())].mv;
        }
        let mut x = rng.f64() * total;
        for (e, w) in edges.iter().zip(weights.iter()) {
            x -= w;
            if x <= 0.0 {
                return e.mv;
            }
        }
        edges[edges.len() - 1].mv
    }
}
