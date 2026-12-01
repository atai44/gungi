//! Position strings (FEN-like) and move notation.
//!
//! Both follow the machine formats of the open-source ligungi platform so positions and game
//! records are interchangeable with it.
//!
//! Position: `<board> <turn> <hands> <mode> <phase> <first>`
//! - board: ranks 9 (Black's back rank) down to 1, separated by `/`, files a..i. Digits count empty
//!   squares, a letter is one piece (uppercase White, lowercase Black), a tower of two or more is
//!   written bottom to top in parentheses, e.g. `(pA)`.
//! - turn: `w` | `b`.
//! - hands: counts before letters, White then Black, e.g. `2J2NP2j2np`, or `-`.
//! - mode: intro | beginner | intermediate | advanced.
//! - phase: `p` (play) or `d` (draft) followed by the colours that declared done; trailing `+`
//!   marks the free-draft option.
//! - first: `w` | `b`, the first player.
//!
//! Moves: board move `e3e4`, stack `e3e4=`, capture `e3e4x`; drop `Y*e3`; betrayal appends `^`
//! plus the 1-based levels of the swapped pieces, e.g. `e3e4=^12`; `done` ends the draft.

use crate::movegen::{Action, Move};
use crate::types::*;

pub fn to_fen(pos: &Position) -> String {
    let mut ranks: Vec<String> = Vec::with_capacity(9);
    for rank in (0..9).rev() {
        let mut text = String::new();
        let mut empty = 0;
        for file in 0..9 {
            let t = &pos.board[sq(file, rank)];
            if t.h == 0 {
                empty += 1;
                continue;
            }
            if empty > 0 {
                text.push_str(&empty.to_string());
                empty = 0;
            }
            if t.h > 1 {
                text.push('(');
            }
            for &p in t.pieces() {
                text.push(p.letter());
            }
            if t.h > 1 {
                text.push(')');
            }
        }
        if empty > 0 {
            text.push_str(&empty.to_string());
        }
        ranks.push(text);
    }
    let mut hands = String::new();
    for color in [Color::White, Color::Black] {
        for role in ROLES {
            let c = pos.hands[color.idx()][role.idx()];
            if c == 0 {
                continue;
            }
            if c > 1 {
                hands.push_str(&c.to_string());
            }
            hands.push(Piece::new(role, color).letter());
        }
    }
    if hands.is_empty() {
        hands.push('-');
    }
    let mut phase = String::new();
    if pos.phase == Phase::Play {
        phase.push('p');
    } else {
        phase.push('d');
        if pos.draft_done[0] {
            phase.push('w');
        }
        if pos.draft_done[1] {
            phase.push('b');
        }
    }
    if pos.free_draft {
        phase.push('+');
    }
    format!(
        "{} {} {} {} {} {}",
        ranks.join("/"),
        pos.turn.letter(),
        hands,
        pos.mode.name(),
        phase,
        pos.first_player.letter()
    )
}

pub fn parse_fen(fen: &str) -> Result<Position, String> {
    let fields: Vec<&str> = fen.split_whitespace().collect();
    if fields.len() != 6 {
        return Err("expected 6 fields".into());
    }
    let mode = Mode::from_name(fields[3]).ok_or("bad mode")?;
    let mut pos = Position::empty(mode);
    let rank_texts: Vec<&str> = fields[0].split('/').collect();
    if rank_texts.len() != 9 {
        return Err("expected 9 ranks".into());
    }
    for (index, text) in rank_texts.iter().enumerate() {
        let rank = 8 - index as i32;
        let mut file = 0i32;
        let chars: Vec<char> = text.chars().collect();
        let mut i = 0;
        while i < chars.len() {
            let c = chars[i];
            if let Some(d) = c.to_digit(10) {
                file += d as i32;
                i += 1;
                continue;
            }
            if file >= 9 {
                return Err(format!("bad rank {text}"));
            }
            let mut tower = Tower::EMPTY;
            if c == '(' {
                i += 1;
                while i < chars.len() && chars[i] != ')' {
                    if tower.h >= 3 {
                        return Err(format!("tower too tall in {text}"));
                    }
                    tower.push(Piece::from_letter(chars[i]).ok_or(format!("unknown piece {}", chars[i]))?);
                    i += 1;
                }
                if i >= chars.len() || tower.h == 0 {
                    return Err(format!("bad tower in {text}"));
                }
                i += 1;
            } else {
                tower.push(Piece::from_letter(c).ok_or(format!("unknown piece {c}"))?);
                i += 1;
            }
            pos.board[sq(file, rank)] = tower;
            file += 1;
        }
        if file != 9 {
            return Err(format!("bad rank {text}"));
        }
    }
    pos.turn = match fields[1] {
        "w" => Color::White,
        "b" => Color::Black,
        _ => return Err("bad turn".into()),
    };
    if fields[2] != "-" {
        let mut count = String::new();
        for c in fields[2].chars() {
            if c.is_ascii_digit() {
                count.push(c);
                continue;
            }
            let piece = Piece::from_letter(c).ok_or(format!("unknown piece {c}"))?;
            let n: u8 = if count.is_empty() { 1 } else { count.parse().map_err(|_| "bad hand")? };
            pos.hands[piece.color().idx()][piece.role().idx()] += n;
            count.clear();
        }
        if !count.is_empty() {
            return Err("bad hand".into());
        }
    }
    let phase = fields[4];
    pos.free_draft = phase.ends_with('+');
    let body = phase.trim_end_matches('+');
    if body == "p" {
        pos.phase = Phase::Play;
        pos.draft_done = [true, true];
    } else if let Some(done) = body.strip_prefix('d') {
        pos.phase = Phase::Draft;
        pos.draft_done = [done.contains('w'), done.contains('b')];
    } else {
        return Err("bad phase".into());
    }
    pos.first_player = match fields[5] {
        "w" => Color::White,
        "b" => Color::Black,
        _ => return Err("bad first player".into()),
    };
    Ok(pos)
}

/// Needs the position before the move (betrayal levels depend on the destination tower).
pub fn move_to_string(pos: &Position, mv: Move) -> String {
    let betray_levels = |to: u8| -> String {
        let mut out = String::from("^");
        for (level, &p) in pos.board[to as usize].pieces().iter().enumerate() {
            if p.color() != pos.turn {
                out.push_str(&(level + 1).to_string());
            }
        }
        out
    };
    match mv {
        Move::Done => "done".into(),
        Move::Drop { role, to, betray } => {
            let mut out = format!("{}*{}", role.letter(), square_name(to as usize));
            if betray {
                out.push_str(&betray_levels(to));
            }
            out
        }
        Move::Board { from, to, action, betray } => {
            let suffix = match action {
                Action::Move => "",
                Action::Stack => "=",
                Action::Capture => "x",
            };
            let mut out = format!("{}{}{}", square_name(from as usize), square_name(to as usize), suffix);
            if betray {
                out.push_str(&betray_levels(to));
            }
            out
        }
    }
}

/// Parses a move string into a `Move` (not validated for legality). Betrayal levels are reduced
/// to a flag because betrayal is all-or-nothing.
pub fn parse_move(text: &str) -> Option<Move> {
    let text = text.trim();
    if text == "done" {
        return Some(Move::Done);
    }
    let (body, betray) = match text.split_once('^') {
        Some((b, levels)) => {
            if levels.is_empty() || !levels.chars().all(|c| ('1'..='3').contains(&c)) {
                return None;
            }
            (b, true)
        }
        None => (text, false),
    };
    if let Some((letter, square)) = body.split_once('*') {
        let mut cs = letter.chars();
        let c = cs.next()?;
        if cs.next().is_some() || !c.is_ascii_uppercase() {
            return None;
        }
        let role = Role::from_letter(c)?;
        let to = parse_square(square)? as u8;
        return Some(Move::Drop { role, to, betray });
    }
    if !body.is_ascii() || body.len() < 4 || body.len() > 5 {
        return None;
    }
    let from = parse_square(&body[0..2])? as u8;
    let to = parse_square(&body[2..4])? as u8;
    let action = match &body[4..] {
        "" => Action::Move,
        "=" => Action::Stack,
        "x" => Action::Capture,
        _ => return None,
    };
    Some(Move::Board { from, to, action, betray })
}

/// Human-readable board for terminals and prompts. White at the bottom.
/// Towers are written bottom to top; uppercase White, lowercase Black.
pub fn render(pos: &Position) -> String {
    let mut out = String::new();
    out.push_str("     a    b    c    d    e    f    g    h    i\n");
    for rank in (0..9).rev() {
        out.push_str(&format!(" {} ", rank + 1));
        for file in 0..9 {
            let t = &pos.board[sq(file, rank)];
            let mut cell = String::new();
            if t.h == 0 {
                cell.push('.');
            } else {
                for &p in t.pieces() {
                    cell.push(p.letter());
                }
            }
            out.push_str(&format!("{:^5}", cell));
        }
        out.push_str(&format!(" {}\n", rank + 1));
    }
    out.push_str("     a    b    c    d    e    f    g    h    i\n");
    out
}
