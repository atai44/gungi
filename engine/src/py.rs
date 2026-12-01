//! Python bindings (module `gungi_engine`).

use crate::agents::{choose_move, AgentSpec};
use crate::encode::{action_index, encode_state, mirror_actions, N_ACTIONS, N_PLANES, STATE_SIZE};
use crate::game::Game as RGame;
use crate::mcts::MctsConfig;
use crate::notation::{move_to_string, parse_fen, render, to_fen};
use crate::pool::{builtin_match, GameRecord, PlayerSpec, Pool as RPool, PoolConfig};
use crate::rng::Rng;
use crate::types::*;
use numpy::{PyArray1, PyReadonlyArray1, PyReadonlyArray2, PyReadwriteArray2};
use pyo3::exceptions::PyValueError;
use pyo3::prelude::*;
use pyo3::types::{PyDict, PyList};

fn err(msg: impl Into<String>) -> PyErr {
    PyValueError::new_err(msg.into())
}

fn parse_mode(mode: &str) -> PyResult<Mode> {
    Mode::from_name(mode).ok_or_else(|| err(format!("unknown mode {mode}")))
}

fn color_name(c: Color) -> &'static str {
    match c {
        Color::White => "white",
        Color::Black => "black",
    }
}

/// A game in progress.
#[pyclass(name = "Game")]
struct PyGame {
    g: RGame,
    moves: Vec<String>,
}

#[pymethods]
impl PyGame {
    #[new]
    #[pyo3(signature = (mode="advanced", max_plies=0))]
    fn new(mode: &str, max_plies: u32) -> PyResult<Self> {
        Ok(PyGame { g: RGame::new(parse_mode(mode)?, max_plies), moves: Vec::new() })
    }

    #[staticmethod]
    #[pyo3(signature = (fen, max_plies=0))]
    fn from_fen(fen: &str, max_plies: u32) -> PyResult<Self> {
        let pos = parse_fen(fen).map_err(err)?;
        Ok(PyGame { g: RGame::from_position(pos, max_plies), moves: Vec::new() })
    }

    fn copy(&self) -> Self {
        PyGame { g: self.g.clone(), moves: self.moves.clone() }
    }

    fn fen(&self) -> String {
        to_fen(&self.g.pos)
    }

    fn render(&self) -> String {
        render(&self.g.pos)
    }

    #[getter]
    fn turn(&self) -> &'static str {
        color_name(self.g.pos.turn)
    }

    #[getter]
    fn phase(&self) -> &'static str {
        match self.g.pos.phase {
            Phase::Draft => "draft",
            Phase::Play => "play",
        }
    }

    #[getter]
    fn mode(&self) -> &'static str {
        self.g.pos.mode.name()
    }

    #[getter]
    fn ply(&self) -> u32 {
        self.g.ply
    }

    #[getter]
    fn play_ply(&self) -> u32 {
        self.g.play_ply
    }

    #[getter]
    fn max_plies(&self) -> u32 {
        self.g.max_plies
    }

    fn repetition_count(&self) -> u32 {
        self.g.repetition_count()
    }

    fn is_over(&self) -> bool {
        self.g.is_over()
    }

    /// None while in progress, otherwise (winner | None, reason).
    fn outcome(&self) -> Option<(Option<&'static str>, &'static str)> {
        self.g.outcome().map(|o| (o.winner.map(color_name), o.reason.name()))
    }

    fn legal_moves(&mut self) -> Vec<String> {
        let pos = self.g.pos.clone();
        self.g.legal_moves().iter().map(|&m| move_to_string(&pos, m)).collect()
    }

    fn play(&mut self, mv: &str) -> PyResult<()> {
        if self.g.is_over() {
            return Err(err("game is over"));
        }
        let pos = self.g.pos.clone();
        let found = self.g.legal_moves().iter().copied().find(|&m| move_to_string(&pos, m) == mv);
        match found {
            Some(m) => {
                self.moves.push(mv.to_string());
                self.g.play_unchecked(m);
                Ok(())
            }
            None => Err(err(format!("illegal move {mv}"))),
        }
    }

    /// Moves played so far through this object.
    fn history(&self) -> Vec<String> {
        self.moves.clone()
    }

    /// Towers as {square: "letters bottom to top"} (uppercase White, lowercase Black).
    fn towers<'py>(&self, py: Python<'py>) -> PyResult<Bound<'py, PyDict>> {
        let d = PyDict::new(py);
        for s in 0..N_SQ {
            let t = &self.g.pos.board[s];
            if t.h > 0 {
                let text: String = t.pieces().iter().map(|p| p.letter()).collect();
                d.set_item(square_name(s), text)?;
            }
        }
        Ok(d)
    }

    /// Hand of `color` as {role letter: count}.
    fn hand<'py>(&self, py: Python<'py>, color: &str) -> PyResult<Bound<'py, PyDict>> {
        let c = match color {
            "white" => Color::White,
            "black" => Color::Black,
            _ => return Err(err("color must be white or black")),
        };
        let d = PyDict::new(py);
        for r in ROLES {
            let n = self.g.pos.hands[c.idx()][r.idx()];
            if n > 0 {
                d.set_item(r.letter().to_string(), n)?;
            }
        }
        Ok(d)
    }

    /// Whether `color`'s marshal could be captured if the opponent were to move now.
    fn marshal_attacked(&self, color: &str) -> bool {
        let c = if color == "white" { Color::White } else { Color::Black };
        crate::movegen::is_marshal_attacked(&self.g.pos, c)
    }

    /// Move chosen by a built-in agent ("random", "ab:2", "ab:3:0.2", ...) for the side to move.
    fn agent_move(&mut self, py: Python<'_>, spec: &str, seed: u64) -> PyResult<String> {
        if self.g.is_over() {
            return Err(err("game is over"));
        }
        let spec = AgentSpec::parse(spec).map_err(err)?;
        let pos = self.g.pos.clone();
        let g = &mut self.g;
        let mv = py.detach(|| {
            let mut rng = Rng::new(seed);
            choose_move(g, &spec, &mut rng).0
        });
        Ok(move_to_string(&pos, mv))
    }

    /// Alpha-beta score of every legal move at `depth` (>= 1), with captures resolved at the
    /// leaves unless `quiesce` is false, as (move, score) pairs from the mover's point of view.
    /// `material_only` grades with a plain piece count (no credit for pins, height or development).
    /// Scores are from the
    /// mover's point of view; forced wins/losses are about +-10000.
    #[pyo3(signature = (depth, quiesce=true, material_only=false))]
    fn analyze(
        &mut self,
        py: Python<'_>,
        depth: u32,
        quiesce: bool,
        material_only: bool,
    ) -> PyResult<Vec<(String, f32)>> {
        if self.g.is_over() || depth == 0 {
            return Err(err("game is over or depth is 0"));
        }
        let pos = self.g.pos.clone();
        let g = &mut self.g;
        let scored = py.detach(|| crate::agents::score_moves(g, depth, quiesce, material_only));
        Ok(scored.into_iter().map(|(m, v)| (move_to_string(&pos, m), v)).collect())
    }

    /// Network input for the current position: float32 array of N_PLANES * 81.
    fn encode<'py>(&self, py: Python<'py>) -> Bound<'py, PyArray1<f32>> {
        let mut buf = vec![0f32; STATE_SIZE];
        encode_state(&self.g.pos, self.g.repetition_count(), self.g.play_ply, self.g.max_plies, &mut buf);
        PyArray1::from_vec(py, buf)
    }

    /// Action-space indices of the legal moves, aligned with `legal_moves()`.
    fn legal_actions(&mut self) -> Vec<u32> {
        let pos = self.g.pos.clone();
        self.g.legal_moves().iter().map(|&m| action_index(&pos, m) as u32).collect()
    }
}

fn record_to_dict<'py>(py: Python<'py>, r: &GameRecord) -> PyResult<Bound<'py, PyDict>> {
    let d = PyDict::new(py);
    d.set_item("index", r.index)?;
    d.set_item("a_is_white", r.a_is_white)?;
    d.set_item("winner", r.winner.map(color_name))?;
    // Result for player A: 1 win, 0.5 draw, 0 loss.
    let score = match r.winner {
        None => 0.5,
        Some(c) => {
            if (c == Color::White) == r.a_is_white {
                1.0
            } else {
                0.0
            }
        }
    };
    d.set_item("score_a", score)?;
    d.set_item("reason", r.reason)?;
    d.set_item("plies", r.plies)?;
    d.set_item("play_plies", r.play_plies)?;
    d.set_item("moves", r.moves.clone())?;
    let samples = PyList::empty(py);
    for s in &r.samples {
        let t = (
            s.fen.clone(),
            s.rep,
            s.play_ply,
            PyArray1::from_slice(py, &s.actions),
            PyArray1::from_slice(py, &s.probs),
            s.z,
            s.q,
        );
        samples.append(t)?;
    }
    d.set_item("samples", samples)?;
    Ok(d)
}

fn parse_player(spec: &str) -> PyResult<PlayerSpec> {
    // "net:<model>:<sims>" or a built-in agent spec.
    if let Some(rest) = spec.strip_prefix("net:") {
        let parts: Vec<&str> = rest.split(':').collect();
        if parts.len() != 2 {
            return Err(err("net player is net:<model>:<sims>"));
        }
        let model: u8 = parts[0].parse().map_err(|_| err("bad model id"))?;
        let sims: u32 = parts[1].parse().map_err(|_| err("bad sims"))?;
        return Ok(PlayerSpec::Net { model, sims });
    }
    Ok(PlayerSpec::Builtin(AgentSpec::parse(spec).map_err(err)?))
}

/// Games played side by side with batched network evaluation. See `gungi_lab.az`.
#[pyclass(name = "Pool")]
struct PyPool {
    pool: RPool,
}

#[pymethods]
impl PyPool {
    #[new]
    #[pyo3(signature = (mode, player_a, player_b, total_games, parallel, max_plies=300, selfplay=false,
        sims_fast=32, p_full=1.0, temp_plies=0, temperature=1.0, c_puct=1.5, fpu_reduction=0.2,
        dirichlet_alpha=0.3, dirichlet_eps=0.25, alternate_colors=true, seed=0, adjudicate=false))]
    #[allow(clippy::too_many_arguments)]
    fn new(
        mode: &str,
        player_a: &str,
        player_b: &str,
        total_games: usize,
        parallel: usize,
        max_plies: u32,
        selfplay: bool,
        sims_fast: u32,
        p_full: f32,
        temp_plies: u32,
        temperature: f32,
        c_puct: f32,
        fpu_reduction: f32,
        dirichlet_alpha: f32,
        dirichlet_eps: f32,
        alternate_colors: bool,
        seed: u64,
        adjudicate: bool,
    ) -> PyResult<Self> {
        let cfg = PoolConfig {
            mode: parse_mode(mode)?,
            max_plies,
            parallel,
            total_games,
            players: [parse_player(player_a)?, parse_player(player_b)?],
            alternate_colors,
            selfplay,
            sims_fast,
            p_full,
            temp_plies,
            temperature,
            mcts: MctsConfig { c_puct, fpu_reduction, dirichlet_alpha, dirichlet_eps, adjudicate: adjudicate && selfplay },
            seed,
        };
        Ok(PyPool { pool: RPool::new(cfg) })
    }

    #[getter]
    fn parallel(&self) -> usize {
        self.pool.parallel()
    }

    #[getter]
    fn games_finished(&self) -> usize {
        self.pool.games_finished
    }

    /// Advances all games; writes encoded states into `states` (shape [parallel, N_PLANES*81],
    /// C-contiguous float32). Returns (batch size, model id per row).
    fn collect(&mut self, py: Python<'_>, mut states: PyReadwriteArray2<f32>) -> PyResult<(usize, Vec<u8>)> {
        let buf = states.as_slice_mut().map_err(|_| err("states must be C-contiguous"))?;
        if buf.len() < self.pool.parallel() * STATE_SIZE {
            return Err(err("states buffer too small"));
        }
        let pool = &mut self.pool;
        let n = py.detach(|| pool.collect(buf));
        Ok((n, self.pool.pending_models()))
    }

    /// Feeds network outputs for the last batch: logits [n, N_ACTIONS], values [n].
    fn feed(&mut self, py: Python<'_>, logits: PyReadonlyArray2<f32>, values: PyReadonlyArray1<f32>) -> PyResult<()> {
        let l = logits.as_slice().map_err(|_| err("logits must be C-contiguous"))?;
        let v = values.as_slice().map_err(|_| err("values must be contiguous"))?;
        let pool = &mut self.pool;
        py.detach(|| pool.feed(l, v));
        Ok(())
    }

    /// Finished games since the last call, as dicts.
    fn take_finished<'py>(&mut self, py: Python<'py>) -> PyResult<Bound<'py, PyList>> {
        let out = PyList::empty(py);
        for r in self.pool.take_finished() {
            out.append(record_to_dict(py, &r)?)?;
        }
        Ok(out)
    }
}

/// Plays games between two built-in agents (in parallel). Returns one dict per game.
#[pyfunction]
#[pyo3(signature = (agent_a, agent_b, games, mode="beginner", max_plies=300, seed=0))]
fn play_builtin_match<'py>(
    py: Python<'py>,
    agent_a: &str,
    agent_b: &str,
    games: usize,
    mode: &str,
    max_plies: u32,
    seed: u64,
) -> PyResult<Bound<'py, PyList>> {
    let a = AgentSpec::parse(agent_a).map_err(err)?;
    let b = AgentSpec::parse(agent_b).map_err(err)?;
    let mode = parse_mode(mode)?;
    let recs = py.detach(|| builtin_match(a, b, games, mode, max_plies, seed));
    let out = PyList::empty(py);
    for r in &recs {
        out.append(record_to_dict(py, r)?)?;
    }
    Ok(out)
}

/// Encodes positions for training. `states` has shape [n, N_PLANES*81].
#[pyfunction]
fn encode_positions(
    py: Python<'_>,
    fens: Vec<String>,
    reps: Vec<u32>,
    play_plies: Vec<u32>,
    max_plies: u32,
    mut states: PyReadwriteArray2<f32>,
) -> PyResult<()> {
    use rayon::prelude::*;
    let n = fens.len();
    if reps.len() != n || play_plies.len() != n {
        return Err(err("length mismatch"));
    }
    let buf = states.as_slice_mut().map_err(|_| err("states must be C-contiguous"))?;
    if buf.len() < n * STATE_SIZE {
        return Err(err("states buffer too small"));
    }
    let result: Result<(), String> = py.detach(|| {
        buf[..n * STATE_SIZE].par_chunks_mut(STATE_SIZE).enumerate().try_for_each(|(i, chunk)| {
            let pos = parse_fen(&fens[i])?;
            encode_state(&pos, reps[i], play_plies[i], max_plies, chunk);
            Ok(())
        })
    });
    result.map_err(err)
}

/// Permutation of the action space under the left-right mirror symmetry.
#[pyfunction]
fn mirror_action_table<'py>(py: Python<'py>) -> Bound<'py, PyArray1<u32>> {
    PyArray1::from_vec(py, mirror_actions())
}

#[pymodule]
fn gungi_engine(m: &Bound<'_, PyModule>) -> PyResult<()> {
    m.add_class::<PyGame>()?;
    m.add_class::<PyPool>()?;
    m.add_function(wrap_pyfunction!(play_builtin_match, m)?)?;
    m.add_function(wrap_pyfunction!(encode_positions, m)?)?;
    m.add_function(wrap_pyfunction!(mirror_action_table, m)?)?;
    m.add("N_PLANES", N_PLANES)?;
    m.add("N_ACTIONS", N_ACTIONS)?;
    m.add("STATE_SIZE", STATE_SIZE)?;
    m.add("ROLE_LETTERS", ROLE_LETTERS.iter().collect::<String>())?;
    m.add("ROLE_NAMES", ROLE_NAMES.to_vec())?;
    Ok(())
}
