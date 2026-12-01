//! Command-line helpers.
//!
//! `gungi_cli trace <mode> <games> <seed> <max_ply>`: plays random games and prints one JSON line
//! per position with its legal moves, for differential testing against other implementations.
//! `gungi_cli perft <mode> <depth>`: counts move sequences from the initial position.

use gungi_engine::game::Game;
use gungi_engine::movegen::{apply, legal_moves, Move};
use gungi_engine::notation::{move_to_string, to_fen};
use gungi_engine::rng::Rng;
use gungi_engine::types::*;

fn perft(pos: &Position, depth: u32) -> u64 {
    if depth == 0 {
        return 1;
    }
    let moves = legal_moves(pos);
    if depth == 1 {
        return moves.len() as u64;
    }
    let mut n = 0;
    for mv in moves {
        let mut next = pos.clone();
        apply(&mut next, mv);
        n += perft(&next, depth - 1);
    }
    n
}

fn main() {
    let args: Vec<String> = std::env::args().collect();
    match args.get(1).map(|s| s.as_str()) {
        Some("trace") => {
            let mode = Mode::from_name(&args[2]).expect("mode");
            let games: u32 = args[3].parse().unwrap();
            let seed: u64 = args[4].parse().unwrap();
            let max_ply: u32 = args[5].parse().unwrap();
            let mut rng = Rng::new(seed);
            for g in 0..games {
                let mut game = Game::new(mode, 0);
                let mut ply = 0;
                while !game.is_over() && ply < max_ply {
                    let pos = game.pos.clone();
                    let moves: Vec<Move> = game.legal_moves().to_vec();
                    let mut names: Vec<String> = moves.iter().map(|&m| move_to_string(&pos, m)).collect();
                    let pick = if moves.contains(&Move::Done) && rng.f32() < 0.08 {
                        Move::Done
                    } else {
                        moves[rng.below(moves.len())]
                    };
                    let played = move_to_string(&pos, pick);
                    names.sort();
                    println!(
                        "{{\"game\":{},\"ply\":{},\"fen\":\"{}\",\"moves\":[{}],\"played\":\"{}\"}}",
                        g,
                        ply,
                        to_fen(&pos),
                        names.iter().map(|n| format!("\"{n}\"")).collect::<Vec<_>>().join(","),
                        played
                    );
                    game.play_unchecked(pick);
                    ply += 1;
                }
                let (winner, reason) = match game.outcome() {
                    Some(o) => (
                        o.winner.map(|c| c.letter().to_string()).unwrap_or("-".into()),
                        o.reason.name(),
                    ),
                    None => ("?".into(), "unfinished"),
                };
                println!(
                    "{{\"game\":{},\"end\":true,\"fen\":\"{}\",\"winner\":\"{}\",\"reason\":\"{}\"}}",
                    g,
                    to_fen(&game.pos),
                    winner,
                    reason
                );
            }
        }
        Some("perft") => {
            let mode = Mode::from_name(&args[2]).expect("mode");
            let depth: u32 = args[3].parse().unwrap();
            let pos = Position::initial(mode);
            let t = std::time::Instant::now();
            let n = perft(&pos, depth);
            let dt = t.elapsed().as_secs_f64();
            println!("perft({depth}) = {n}  ({:.2}s, {:.0} nodes/s)", dt, n as f64 / dt);
        }
        Some("match") => {
            // match <mode> <agentA> <agentB> <games> <max_plies> <seed>
            use gungi_engine::agents::AgentSpec;
            use gungi_engine::pool::builtin_match;
            let mode = Mode::from_name(&args[2]).expect("mode");
            let a = AgentSpec::parse(&args[3]).unwrap();
            let b = AgentSpec::parse(&args[4]).unwrap();
            let games: usize = args[5].parse().unwrap();
            let max_plies: u32 = args[6].parse().unwrap();
            let seed: u64 = args[7].parse().unwrap();
            let t = std::time::Instant::now();
            let recs = builtin_match(a, b, games, mode, max_plies, seed);
            let (mut wa, mut wb, mut d, mut plies) = (0, 0, 0, 0u64);
            let mut reasons = std::collections::BTreeMap::new();
            for r in &recs {
                plies += r.plies as u64;
                *reasons.entry(r.reason).or_insert(0) += 1;
                match r.winner {
                    None => d += 1,
                    Some(c) => {
                        if (c == Color::White) == r.a_is_white {
                            wa += 1
                        } else {
                            wb += 1
                        }
                    }
                }
            }
            println!(
                "{} vs {}: +{} -{} ={}  avg plies {:.0}  {:?}  {:.1}s",
                args[3], args[4], wa, wb, d, plies as f64 / games as f64, reasons, t.elapsed().as_secs_f64()
            );
        }
        _ => eprintln!("usage: gungi_cli trace <mode> <games> <seed> <max_ply> | perft <mode> <depth>"),
    }
}
