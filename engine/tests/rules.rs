//! Rule tests written from RULES.md (official 2022 rulebook + FAQ, as specified by ligungi).

use gungi_engine::game::{Game, Reason};
use gungi_engine::movegen::*;
use gungi_engine::notation::*;
use gungi_engine::rng::Rng;
use gungi_engine::types::*;
use std::collections::BTreeSet;

fn pos(fen: &str) -> Position {
    parse_fen(fen).unwrap_or_else(|e| panic!("bad fen {fen}: {e}"))
}

fn moves(fen: &str) -> BTreeSet<String> {
    let p = pos(fen);
    legal_moves(&p).into_iter().map(|m| move_to_string(&p, m)).collect()
}

/// All board-move strings starting on `from`.
fn from_sq(fen: &str, from: &str) -> BTreeSet<String> {
    moves(fen).into_iter().filter(|m| m.starts_with(from) && !m.contains('*')).collect()
}

fn set(items: &[&str]) -> BTreeSet<String> {
    items.iter().map(|s| s.to_string()).collect()
}

fn play(game: &mut Game, text: &str) {
    let p = game.pos.clone();
    let mv = game
        .legal_moves()
        .iter()
        .copied()
        .find(|&m| move_to_string(&p, m) == text)
        .unwrap_or_else(|| panic!("{text} is not legal in {}", to_fen(&p)));
    game.play_unchecked(mv);
}

// ---------- setups ----------

#[test]
fn initial_positions() {
    assert_eq!(
        to_fen(&Position::initial(Mode::Beginner)),
        "3lmg3/1ra1n1ay1/p1fspsf1p/9/9/9/P1FSPSF1P/1YA1N1AR1/3GML3 w 2J2NRYP2j2nryp beginner p w"
    );
    assert_eq!(
        to_fen(&Position::initial(Mode::Intro)),
        "3lmg3/1y2n2y1/p1fspsf1p/9/9/9/P1FSPSF1P/1Y2N2Y1/3GML3 w 2J2N2RP2j2n2rp intro p w"
    );
    assert_eq!(
        to_fen(&Position::initial(Mode::Advanced)),
        "9/9/9/9/9/9/9/9/9 w MGL2J2S3N2R2Y2F4PC2AKTmgl2j2s3n2r2y2f4pc2akt advanced d w"
    );
    // 25 pieces per player.
    assert_eq!(Position::initial(Mode::Advanced).hand_size(Color::White), 25);
}

#[test]
fn fen_roundtrip_with_towers() {
    let fen = "8m/9/3(pA)5/9/4(PsT)4/9/9/9/M8 b 2J2NP2j2np advanced p w";
    assert_eq!(to_fen(&pos(fen)), fen);
    let draft = "9/9/9/9/9/9/9/9/4M4 b GL2J2S3N2R2Y2F4PC2AKTmgl2j2s3n2r2y2f4pc2akt advanced dw w";
    assert_eq!(to_fen(&pos(draft)), draft);
}

// ---------- movement ----------

#[test]
fn tier_extends_finite_rays_only() {
    // Rider at tier 1: N,S up to 2; E,W 1.
    let t1 = from_sq("8m/9/9/9/4R4/9/9/9/M8 w - advanced p w", "e5");
    assert_eq!(t1, set(&["e5e6", "e5e7", "e5e4", "e5e3", "e5d5", "e5f5"]));
    // Rider at tier 3: 4 forward/backward, 3 sideways.
    let t3 = from_sq("8m/9/9/9/4(PPR)4/9/9/9/M8 w - advanced p w", "e5");
    assert_eq!(
        t3,
        set(&[
            "e5e6", "e5e7", "e5e8", "e5e9", "e5e4", "e5e3", "e5e2", "e5e1", "e5d5", "e5c5", "e5b5", "e5f5",
            "e5g5", "e5h5"
        ])
    );
    // Spy at tier 2: 3 squares diagonally.
    let spy = from_sq("8m/9/9/9/4(PY)4/9/9/9/M8 w - advanced p w", "e5");
    assert_eq!(spy.len(), 12);
    assert!(spy.contains("e5h8") && spy.contains("e5b2") && !spy.contains("e5i9"));
    // General: orthogonal rays are unlimited at any tier, diagonals grow with the tier.
    let g1 = from_sq("8m/9/9/9/4G4/9/9/9/M8 w - advanced p w", "e5");
    assert_eq!(g1.len(), 16 + 4);
    let g2 = from_sq("8m/9/9/9/4(PG)4/9/9/9/M8 w - advanced p w", "e5");
    assert_eq!(g2.len(), 16 + 8);
}

#[test]
fn black_moves_towards_rank_one() {
    // Black soldier: forward is down the board. Black lancer reaches 2 squares down.
    let fen = "8m/9/9/9/4n4/9/9/9/M8 b - advanced p w";
    assert_eq!(from_sq(fen, "e5"), set(&["e5e4", "e5e3", "e5d4", "e5f4", "e5e6"]));
    let fortress = "8m/9/9/9/4f4/9/9/9/M8 b - advanced p w";
    assert_eq!(from_sq(fortress, "e5"), set(&["e5e4", "e5d5", "e5f5", "e5d6", "e5f6"]));
}

#[test]
fn slides_do_not_jump() {
    // Lancer N range 2 with an own piece right in front: may stack on it, cannot pass it.
    let fen = "8m/9/9/9/9/4P4/4N4/9/M8 w - advanced p w";
    let got = from_sq(fen, "e3");
    assert!(got.contains("e3e4=") && !got.contains("e3e5"));
}

#[test]
fn cannon_and_musketeer_jump_forward_only() {
    // Cannon tier 1: lands exactly 3 forward, over anything not taller than itself.
    let fen = "8m/9/9/9/4p4/4P4/4C4/9/M8 w - advanced p w";
    assert_eq!(from_sq(fen, "e3"), set(&["e3e6", "e3d3", "e3f3", "e3e2"]));
    // A tower of 2 on the way blocks a tier 1 cannon.
    let blocked = "8m/9/9/9/4(pp)4/9/4C4/9/M8 w - advanced p w";
    assert_eq!(from_sq(blocked, "e3"), set(&["e3d3", "e3f3", "e3e2"]));
    // Cannon tier 2 lands 3 or 4 forward and its sideways/backward steps grow to 2.
    let t2 = from_sq("8m/9/9/9/9/9/4(PC)4/9/M8 w - advanced p w", "e3");
    assert_eq!(t2, set(&["e3e6", "e3e7", "e3d3", "e3c3", "e3f3", "e3g3", "e3e2", "e3e1"]));
    // Musketeer tier 1: 2 forward (jumping), 1 diagonally backward.
    let musk = "8m/9/9/9/9/4p4/4K4/9/M8 w - advanced p w";
    assert_eq!(from_sq(musk, "e3"), set(&["e3e5", "e3d2", "e3f2"]));
}

#[test]
fn archer_shots_follow_a_straight_line() {
    // Tier 1 on an open board: (0,2), (-1,2), (+1,2) and one step back.
    let open = "8m/9/9/9/9/9/9/4A4/M8 w - advanced p w";
    assert_eq!(from_sq(open, "e2"), set(&["e2e4", "e2d4", "e2f4", "e2e1"]));
    // A tower of 2 right in front (0,1) leaves a tier 1 archer with no jump at all (rulebook p.12).
    let front = "8m/9/9/9/9/9/4(pp)4/4A4/M8 w - advanced p w";
    assert_eq!(from_sq(front, "e2"), set(&["e2e1"]));
    // A tower of 2 at (+1,1) blocks (+1,2) but not (0,2) or (-1,2).
    let side = "8m/9/9/9/9/9/5(pp)3/4A4/M8 w - advanced p w";
    assert_eq!(from_sq(side, "e2"), set(&["e2e4", "e2d4", "e2e1"]));
    // A single piece on the way never blocks.
    let low = "8m/9/9/9/9/9/4pp3/4A4/M8 w - advanced p w";
    assert_eq!(from_sq(low, "e2"), set(&["e2e4", "e2d4", "e2f4", "e2e1"]));
    // Tier 2 archer, tower of 3 at (0,2): blocks (0,2) and (0,3) only, diagonals stay free.
    let tall = "8m/9/9/9/9/4(ppp)4/9/4(PA)4/M8 w - advanced p w";
    assert_eq!(
        from_sq(tall, "e2"),
        set(&["e2d4", "e2f4", "e2c5", "e2g5", "e2e1"]) // S reaches 2 but e1 then board edge
    );
    // Rulebook p.8: a tier 2 archer reaches (+2,3) over tier 1 pieces at (0,1) and (+1,2), but not
    // (-2,3) because of a tower of 3 at (-1,2).
    let p8 = "8m/9/9/9/9/3(ppp)1p3/4p4/4(PA)4/M8 w - advanced p w";
    let got = from_sq(p8, "e2");
    assert!(got.contains("e2g5") && !got.contains("e2c5"));
    // (-1,2) itself holds a tower taller than the archer: no landing there either.
    assert!(!got.contains("e2d4x") && !got.contains("e2d4"));
}

// ---------- destinations ----------

#[test]
fn capture_and_stack_need_enough_height() {
    // Tier 1 samurai facing a single enemy: capture or stack.
    let single = "8m/9/9/9/4p4/4S4/9/9/M8 w - advanced p w";
    let got = from_sq(single, "e4");
    assert!(got.contains("e4e5x") && got.contains("e4e5="));
    // Facing an enemy tower of 2: nothing.
    let tall = "8m/9/9/9/4(pp)4/4S4/9/9/M8 w - advanced p w";
    let got = from_sq(tall, "e4");
    assert!(!got.iter().any(|m| m.starts_with("e4e5")));
    // Own tower of 2 cannot be climbed from tier 1 either.
    let own = "8m/9/9/9/4(PP)4/4S4/9/9/M8 w - advanced p w";
    assert!(!from_sq(own, "e4").iter().any(|m| m.starts_with("e4e5")));
    // From tier 2, a tower of 2 can be captured or (advanced only) stacked to 3.
    let adv = "8m/9/9/9/4(pp)4/4(PS)4/9/9/M8 w - advanced p w";
    let got = from_sq(adv, "e4");
    assert!(got.contains("e4e5x") && got.contains("e4e5="));
    let inter = "8m/9/9/9/4(pp)4/4(PS)4/9/9/M8 w - intermediate p w";
    let got = from_sq(inter, "e4");
    assert!(got.contains("e4e5x") && !got.contains("e4e5="));
}

#[test]
fn capture_removes_every_enemy_and_keeps_own_pieces() {
    let mut p = pos("8m/9/9/9/4(Ns)4/4(PS)4/9/9/M8 w - advanced p w");
    let mv = parse_move("e4e5x").unwrap();
    assert!(legal_moves(&p).contains(&mv));
    apply(&mut p, mv);
    assert_eq!(to_fen(&p), "8m/9/9/9/4(NS)4/4P4/9/9/M8 b - advanced p w");
    // Two enemy pieces go at once.
    let mut p = pos("8m/9/9/9/4(ps)4/4(PS)4/9/9/M8 w - advanced p w");
    apply(&mut p, parse_move("e4e5x").unwrap());
    assert_eq!(to_fen(&p), "8m/9/9/9/4S4/4P4/9/9/M8 b - advanced p w");
}

#[test]
fn marshal_is_never_covered_and_stacks_only_in_draft_modes() {
    // Own pieces cannot stack on their marshal; enemies can only capture it.
    let fen = "8m/9/9/9/9/9/9/S8/M1g6 w - advanced p w";
    assert!(!moves(fen).contains("a2a1="));
    let fen = "9/9/9/9/9/9/9/s8/M7m b - advanced p w";
    let got = from_sq(fen, "a2");
    assert!(got.contains("a2a1x") && !got.contains("a2a1="));
    // Dropping on the marshal is not allowed either.
    let fen = "8m/9/9/9/9/9/9/9/M8 w P advanced p w";
    assert_eq!(moves(fen).iter().filter(|m| m.starts_with("P*")).count(), 8);
    // The marshal itself stacks in intermediate/advanced, not in intro/beginner.
    let adv = "8m/9/9/9/9/9/9/P8/M8 w - advanced p w";
    assert!(moves(adv).contains("a1a2="));
    let beg = "8m/9/9/9/9/9/9/P8/M8 w - beginner p w";
    assert!(!moves(beg).contains("a1a2="));
    // ...but it may always capture.
    let beg = "8m/9/9/9/9/9/9/p8/M8 w - beginner p w";
    let got = from_sq(beg, "a1");
    assert!(got.contains("a1a2x") && !got.contains("a1a2="));
}

#[test]
fn only_the_top_piece_matters() {
    // An enemy piece covered by an own piece cannot be captured (FAQ Q26/27): the tower is own-topped.
    let fen = "8m/9/9/9/4(pP)4/4(PS)4/9/9/M8 w - advanced p w";
    let got = from_sq(fen, "e4");
    assert!(got.contains("e4e5=") && !got.contains("e4e5x"));
}

// ---------- drops ----------

#[test]
fn drop_zone_reaches_the_most_advanced_top_piece() {
    // Most advanced own top piece on rank 4: drops allowed on ranks 1..4.
    let fen = "8m/9/9/9/9/4P4/9/9/M8 w N advanced p w";
    let drops: BTreeSet<String> = moves(fen).into_iter().filter(|m| m.starts_with("N*")).collect();
    assert!(drops.contains("N*a4") && drops.contains("N*e4") && !drops.contains("N*a5"));
    assert!(!drops.contains("N*a1")); // not on the marshal
    assert_eq!(drops.len(), 36 - 1);
    // A covered piece does not count (FAQ Q25): frontier falls back to the marshal's rank.
    let covered = "8m/9/9/9/9/4(Ps)4/9/9/M8 w N advanced p w";
    let drops: BTreeSet<String> = moves(covered).into_iter().filter(|m| m.starts_with("N*")).collect();
    assert_eq!(drops.len(), 8);
    // No drops onto enemy tops or full towers.
    let full = "8m/9/9/9/9/9/9/9/M(PP)(PPP)p5 w N advanced p w";
    let drops: BTreeSet<String> = moves(full).into_iter().filter(|m| m.starts_with("N*")).collect();
    assert!(drops.contains("N*b1") && !drops.contains("N*c1") && !drops.contains("N*d1"));
    let two = "8m/9/9/9/9/9/9/9/M(PP)7 w N intermediate p w";
    assert!(!moves(two).contains("N*b1"));
}

// ---------- betrayal ----------

#[test]
fn betrayal_is_all_or_nothing_and_needs_matching_hand() {
    // Tactician stacks on a single enemy soldier, with a soldier in hand.
    let fen = "8m/9/9/9/4p4/3T5/9/9/M8 w P advanced p w";
    let got = from_sq(fen, "d4");
    assert!(got.contains("d4e5x") && got.contains("d4e5=") && got.contains("d4e5=^1"));
    let mut p = pos(fen);
    let mv = legal_moves(&p).into_iter().find(|&m| move_to_string(&p, m) == "d4e5=^1").unwrap();
    apply(&mut p, mv);
    assert_eq!(to_fen(&p), "8m/9/9/9/4(PT)4/9/9/9/M8 b - advanced p w");
    // No matching piece in hand: no betrayal.
    let fen = "8m/9/9/9/4p4/3T5/9/9/M8 w N advanced p w";
    assert!(!from_sq(fen, "d4").iter().any(|m| m.contains('^')));
    // Two enemy pieces need both in hand.
    let both = "8m/9/9/9/4(pr)4/3(PT)5/9/9/M8 w PR advanced p w";
    assert!(from_sq(both, "d4").contains("d4e5=^12"));
    let one = "8m/9/9/9/4(pr)4/3(PT)5/9/9/M8 w P advanced p w";
    assert!(!from_sq(one, "d4").iter().any(|m| m.contains('^')));
    // Two enemy soldiers need two soldiers.
    let two = "8m/9/9/9/4(pp)4/3(PT)5/9/9/M8 w P advanced p w";
    assert!(!from_sq(two, "d4").iter().any(|m| m.contains('^')));
    let two = "8m/9/9/9/4(pp)4/3(PT)5/9/9/M8 w 2P advanced p w";
    assert!(from_sq(two, "d4").contains("d4e5=^12"));
}

#[test]
fn betrayal_on_own_topped_towers_by_move_and_by_drop() {
    // Moving onto an own-topped tower with an enemy piece below.
    let fen = "8m/9/9/9/4(pS)4/3(PT)5/9/9/M8 w P advanced p w";
    let got = from_sq(fen, "d4");
    assert!(got.contains("d4e5=") && got.contains("d4e5=^1") && !got.contains("d4e5x"));
    // Dropping the tactician on such a tower (FAQ Q30).
    let fen = "8m/9/9/9/9/9/4(pS)4/9/M8 w TP advanced p w";
    let got = moves(fen);
    assert!(got.contains("T*e3") && got.contains("T*e3^1"));
    let mut p = pos(fen);
    let mv = legal_moves(&p).into_iter().find(|&m| move_to_string(&p, m) == "T*e3^1").unwrap();
    apply(&mut p, mv);
    assert_eq!(to_fen(&p), "8m/9/9/9/9/9/4(PST)4/9/M8 b - advanced p w");
    // Other pieces never betray.
    assert!(!got.iter().any(|m| m.starts_with("P*") && m.contains('^')));
}

// ---------- draft ----------

#[test]
fn draft_starts_with_the_marshal() {
    let mut g = Game::new(Mode::Advanced, 0);
    assert_eq!(g.legal_moves().len(), 27);
    assert!(g.legal_moves().iter().all(|m| matches!(m, Move::Drop { role: Role::Marshal, .. })));
    play(&mut g, "M*e1");
    assert_eq!(g.legal_moves().len(), 27);
    play(&mut g, "M*e9");
    // 13 remaining roles on 26 squares, plus "done".
    assert_eq!(g.legal_moves().len(), 13 * 26 + 1);
    // Stacking on own pieces is allowed during the draft, but not on the marshal.
    play(&mut g, "P*d1");
    play(&mut g, "P*d9");
    let p = g.pos.clone();
    let names: BTreeSet<String> = g.legal_moves().iter().map(|&m| move_to_string(&p, m)).collect();
    assert!(names.contains("N*d1") && !names.contains("N*e1") && !names.contains("N*d4"));
}

#[test]
fn second_player_done_ends_the_draft_at_once() {
    let mut g = Game::new(Mode::Advanced, 0);
    for m in ["M*e1", "M*e9", "P*e2", "done"] {
        play(&mut g, m);
    }
    assert_eq!(g.pos.phase, Phase::Play);
    assert_eq!(g.pos.turn, Color::White);
    assert_eq!(g.pos.hand_size(Color::White), 23);
    assert_eq!(g.pos.hand_size(Color::Black), 24);
}

#[test]
fn first_player_done_lets_the_second_continue() {
    let mut g = Game::new(Mode::Advanced, 0);
    for m in ["M*e1", "M*e9", "done"] {
        play(&mut g, m);
    }
    assert_eq!(g.pos.phase, Phase::Draft);
    assert_eq!(g.pos.turn, Color::Black);
    play(&mut g, "P*e8");
    assert_eq!(g.pos.turn, Color::Black);
    play(&mut g, "done");
    assert_eq!(g.pos.phase, Phase::Play);
    assert_eq!(g.pos.turn, Color::White);
}

// ---------- end of game ----------

#[test]
fn no_safe_move_is_a_loss_even_when_not_attacked() {
    // White marshal on a1 is not attacked, but a2, b1 and b2 are all covered by the general.
    let g = Game::from_position(pos("8m/9/9/9/9/9/9/2g6/M8 w - advanced p w"), 0);
    let o = g.outcome().unwrap();
    assert_eq!(o.winner, Some(Color::Black));
    assert_eq!(o.reason, Reason::Mate);
}

#[test]
fn exposing_moves_are_not_offered_but_marshal_capture_always_is() {
    // White marshal attacked along rank 1 by the general; white rider can take the black marshal.
    let fen = "4m4/9/4R4/9/9/9/9/9/g3M4 w - advanced p w";
    let got = moves(fen);
    assert!(got.contains("e7e9x"));
    // Any other rider move leaves the marshal attacked.
    assert!(!got.contains("e7e8") && !got.contains("e7d7"));
    // Marshal steps off the rank are fine.
    assert!(got.contains("e1e2") && !got.contains("e1d1") || got.contains("e1d2"));
    let mut g = Game::from_position(pos(fen), 0);
    play(&mut g, "e7e9x");
    let o = g.outcome().unwrap();
    assert_eq!((o.winner, o.reason), (Some(Color::White), Reason::Capture));
}

#[test]
fn a_marshal_on_a_tower_needs_a_tall_attacker() {
    // Black general on the same file, but the white marshal stands on a tower of 2: not attacked.
    let safe = pos("4m4/9/9/9/4g4/9/9/9/4(PM)4 w - advanced p w");
    assert!(!is_marshal_attacked(&safe, Color::White));
    let hit = pos("4m4/9/9/9/4(pg)4/9/9/9/4(PM)4 w - advanced p w");
    assert!(is_marshal_attacked(&hit, Color::White));
}

#[test]
fn drops_can_block_an_attack() {
    // General attacks down the file; dropping a soldier in between is a legal answer.
    let fen = "4m4/9/9/9/4g4/9/9/9/4M4 w P advanced p w";
    let got = moves(fen);
    // Frontier is rank 1 only, so no interposition is available: only marshal moves.
    assert!(!got.iter().any(|m| m.starts_with("P*")));
    let fen = "4m4/9/9/9/4g4/9/P8/9/4M4 w P advanced p w";
    let got = moves(fen);
    assert!(got.contains("P*e2") && got.contains("P*e3") && !got.contains("P*d2"));
}

#[test]
fn fourth_repetition_is_a_draw() {
    let mut g = Game::from_position(pos("8m/9/9/9/P7p/9/9/9/M8 w - advanced p w"), 0);
    for round in 0..3 {
        for m in ["a1a2", "i9i8", "a2a1", "i8i9"] {
            assert!(g.outcome().is_none(), "ended early in round {round}");
            play(&mut g, m);
        }
    }
    let o = g.outcome().unwrap();
    assert_eq!((o.winner, o.reason), (None, Reason::Repetition));
}

#[test]
fn bare_marshals_are_a_draw() {
    let g = Game::from_position(pos("8m/9/9/9/9/9/9/9/M8 w - advanced p w"), 0);
    assert_eq!(g.outcome().unwrap().reason, Reason::Insufficient);
}

// ---------- properties over random games ----------

fn check_invariants(game: &Game) {
    let p = &game.pos;
    let mut counts = [[0u8; N_ROLES]; 2];
    for t in p.board.iter() {
        assert!(t.height() <= p.mode.max_height());
        for (level, &piece) in t.pieces().iter().enumerate() {
            counts[piece.color().idx()][piece.role().idx()] += 1;
            if piece.role() == Role::Marshal {
                assert_eq!(level + 1, t.height(), "marshal covered: {}", to_fen(p));
            }
        }
    }
    for c in 0..2 {
        for r in 0..N_ROLES {
            assert!(counts[c][r] + p.hands[c][r] <= ROLE_COUNTS[r], "too many pieces: {}", to_fen(p));
        }
    }
    assert_eq!(parse_fen(&to_fen(p)).unwrap(), *p);
    if p.phase == Phase::Play && game.play_ply >= 1 && !game.is_over() {
        // The side that just moved never leaves its marshal capturable.
        assert!(!is_marshal_attacked(p, p.turn.opp()), "{}", to_fen(p));
    }
}

#[test]
fn random_games_keep_invariants_and_fast_paths_agree() {
    let mut rng = Rng::new(42);
    let mut finished = 0;
    for mode in [Mode::Intro, Mode::Beginner, Mode::Intermediate, Mode::Advanced] {
        for _ in 0..30 {
            let mut game = Game::new(mode, 0);
            let mut ply = 0;
            while !game.is_over() && ply < 500 {
                let p = game.pos.clone();
                let legal = game.legal_moves().to_vec();
                // Optimised legality filter matches the naive one.
                assert_eq!(legal, legal_moves_naive(&p), "{}", to_fen(&p));
                // `reaches` agrees with `reachable` for every piece and square.
                let mut buf = Vec::new();
                for s in 0..N_SQ {
                    if p.board[s].h == 0 {
                        continue;
                    }
                    buf.clear();
                    reachable(&p, s, &mut buf);
                    let mut seen = [false; N_SQ];
                    for &t in &buf {
                        assert!(!seen[t as usize], "duplicate square from reachable");
                        seen[t as usize] = true;
                    }
                    for t in 0..N_SQ {
                        assert_eq!(reaches(&p, s, t), seen[t], "{} {}->{}", to_fen(&p), s, t);
                    }
                }
                // Notation round trip.
                for &m in &legal {
                    assert_eq!(parse_move(&move_to_string(&p, m)), Some(m));
                }
                let pick = if legal.contains(&Move::Done) && rng.f32() < 0.08 {
                    Move::Done
                } else {
                    legal[rng.below(legal.len())]
                };
                game.play_unchecked(pick);
                check_invariants(&game);
                ply += 1;
            }
            if game.is_over() {
                finished += 1;
            }
        }
    }
    assert!(finished > 20, "random games should usually finish (got {finished})");
}
