//! Core data types: roles, pieces, towers, positions and game modes.
//!
//! Board geometry: 81 squares, index = rank * 9 + file. File 0 ('a') is White's
//! left, rank 0 is White's back rank. White moves towards higher ranks.

pub const N_ROLES: usize = 14;
pub const N_SQ: usize = 81;

#[derive(Copy, Clone, Debug, PartialEq, Eq, Hash, PartialOrd, Ord)]
#[repr(u8)]
pub enum Role {
    Marshal = 0,
    General,
    Lieutenant,
    Major,
    Samurai,
    Lancer,
    Rider,
    Spy,
    Fortress,
    Soldier,
    Cannon,
    Archer,
    Musketeer,
    Tactician,
}

pub const ROLES: [Role; N_ROLES] = [
    Role::Marshal,
    Role::General,
    Role::Lieutenant,
    Role::Major,
    Role::Samurai,
    Role::Lancer,
    Role::Rider,
    Role::Spy,
    Role::Fortress,
    Role::Soldier,
    Role::Cannon,
    Role::Archer,
    Role::Musketeer,
    Role::Tactician,
];

pub const ROLE_LETTERS: [char; N_ROLES] =
    ['M', 'G', 'L', 'J', 'S', 'N', 'R', 'Y', 'F', 'P', 'C', 'A', 'K', 'T'];
pub const ROLE_NAMES: [&str; N_ROLES] = [
    "Marshal",
    "General",
    "Lieutenant General",
    "Major General",
    "Samurai",
    "Lancer",
    "Rider",
    "Spy",
    "Fortress",
    "Soldier",
    "Cannon",
    "Archer",
    "Musketeer",
    "Tactician",
];
/// Pieces per player in the full set.
pub const ROLE_COUNTS: [u8; N_ROLES] = [1, 1, 1, 2, 2, 3, 2, 2, 2, 4, 1, 2, 1, 1];

impl Role {
    #[inline]
    pub fn from_index(i: usize) -> Role {
        ROLES[i]
    }
    #[inline]
    pub fn idx(self) -> usize {
        self as usize
    }
    pub fn letter(self) -> char {
        ROLE_LETTERS[self as usize]
    }
    pub fn from_letter(c: char) -> Option<Role> {
        let u = c.to_ascii_uppercase();
        ROLE_LETTERS.iter().position(|&l| l == u).map(Role::from_index)
    }
}

#[derive(Copy, Clone, Debug, PartialEq, Eq, Hash)]
#[repr(u8)]
pub enum Color {
    White = 0,
    Black = 1,
}

impl Color {
    #[inline]
    pub fn opp(self) -> Color {
        match self {
            Color::White => Color::Black,
            Color::Black => Color::White,
        }
    }
    #[inline]
    pub fn idx(self) -> usize {
        self as usize
    }
    /// +1 for White, -1 for Black: multiply mover-relative offsets by this.
    #[inline]
    pub fn sign(self) -> i32 {
        match self {
            Color::White => 1,
            Color::Black => -1,
        }
    }
    pub fn letter(self) -> char {
        match self {
            Color::White => 'w',
            Color::Black => 'b',
        }
    }
}

/// A piece packed in a byte: 0 = none, otherwise 1 + role + 14 * color.
#[derive(Copy, Clone, Debug, PartialEq, Eq, Hash)]
pub struct Piece(pub u8);

impl Piece {
    pub const NONE: Piece = Piece(0);
    #[inline]
    pub fn new(role: Role, color: Color) -> Piece {
        Piece(1 + role as u8 + 14 * color as u8)
    }
    #[inline]
    pub fn is_none(self) -> bool {
        self.0 == 0
    }
    #[inline]
    pub fn role(self) -> Role {
        ROLES[((self.0 - 1) % 14) as usize]
    }
    #[inline]
    pub fn color(self) -> Color {
        if self.0 > 14 {
            Color::Black
        } else {
            Color::White
        }
    }
    pub fn letter(self) -> char {
        let l = self.role().letter();
        match self.color() {
            Color::White => l,
            Color::Black => l.to_ascii_lowercase(),
        }
    }
    pub fn from_letter(c: char) -> Option<Piece> {
        let role = Role::from_letter(c)?;
        let color = if c.is_ascii_uppercase() { Color::White } else { Color::Black };
        Some(Piece::new(role, color))
    }
}

/// Up to three pieces, bottom to top.
#[derive(Copy, Clone, Debug, PartialEq, Eq, Hash)]
pub struct Tower {
    pub p: [Piece; 3],
    pub h: u8,
}

impl Tower {
    pub const EMPTY: Tower = Tower { p: [Piece::NONE; 3], h: 0 };
    #[inline]
    pub fn height(&self) -> usize {
        self.h as usize
    }
    #[inline]
    pub fn top(&self) -> Piece {
        if self.h == 0 {
            Piece::NONE
        } else {
            self.p[self.h as usize - 1]
        }
    }
    #[inline]
    pub fn push(&mut self, piece: Piece) {
        debug_assert!(self.h < 3);
        self.p[self.h as usize] = piece;
        self.h += 1;
    }
    #[inline]
    pub fn pop(&mut self) -> Piece {
        debug_assert!(self.h > 0);
        self.h -= 1;
        let piece = self.p[self.h as usize];
        self.p[self.h as usize] = Piece::NONE;
        piece
    }
    pub fn pieces(&self) -> &[Piece] {
        &self.p[..self.h as usize]
    }
}

#[derive(Copy, Clone, Debug, PartialEq, Eq, Hash)]
#[repr(u8)]
pub enum Mode {
    Intro = 0,
    Beginner,
    Intermediate,
    Advanced,
}

impl Mode {
    pub fn max_height(self) -> usize {
        match self {
            Mode::Advanced => 3,
            _ => 2,
        }
    }
    pub fn marshal_stacks(self) -> bool {
        matches!(self, Mode::Intermediate | Mode::Advanced)
    }
    pub fn has_draft(self) -> bool {
        matches!(self, Mode::Intermediate | Mode::Advanced)
    }
    pub fn name(self) -> &'static str {
        match self {
            Mode::Intro => "intro",
            Mode::Beginner => "beginner",
            Mode::Intermediate => "intermediate",
            Mode::Advanced => "advanced",
        }
    }
    pub fn from_name(s: &str) -> Option<Mode> {
        match s {
            "intro" => Some(Mode::Intro),
            "beginner" => Some(Mode::Beginner),
            "intermediate" => Some(Mode::Intermediate),
            "advanced" => Some(Mode::Advanced),
            _ => None,
        }
    }
}

#[derive(Copy, Clone, Debug, PartialEq, Eq, Hash)]
pub enum Phase {
    Draft,
    Play,
}

#[inline]
pub fn sq(file: i32, rank: i32) -> usize {
    (rank * 9 + file) as usize
}
#[inline]
pub fn file_of(s: usize) -> i32 {
    (s % 9) as i32
}
#[inline]
pub fn rank_of(s: usize) -> i32 {
    (s / 9) as i32
}
#[inline]
pub fn on_board(file: i32, rank: i32) -> bool {
    (0..9).contains(&file) && (0..9).contains(&rank)
}
/// Distance from `color`'s own back rank (0..8).
#[inline]
pub fn relative_rank(s: usize, color: Color) -> i32 {
    match color {
        Color::White => rank_of(s),
        Color::Black => 8 - rank_of(s),
    }
}
pub fn square_name(s: usize) -> String {
    format!("{}{}", (b'a' + file_of(s) as u8) as char, rank_of(s) + 1)
}
pub fn parse_square(name: &str) -> Option<usize> {
    let b = name.as_bytes();
    if b.len() != 2 {
        return None;
    }
    let f = b[0] as i32 - b'a' as i32;
    let r = b[1] as i32 - b'1' as i32;
    if on_board(f, r) {
        Some(sq(f, r))
    } else {
        None
    }
}

#[derive(Clone, Debug, PartialEq, Eq, Hash)]
pub struct Position {
    pub board: [Tower; N_SQ],
    /// hands[color][role]
    pub hands: [[u8; N_ROLES]; 2],
    pub turn: Color,
    pub mode: Mode,
    pub phase: Phase,
    /// Who places first in the draft and moves first in play.
    pub first_player: Color,
    /// Rulebook draft (false): ends as soon as the second player is done.
    /// Free draft (true): ends only when both are done.
    pub free_draft: bool,
    pub draft_done: [bool; 2],
}

/// Fixed layouts as (rulebook column 9..1, rulebook row 1..9, role) for White.
const FRONT_ROW: [(i32, i32, Role); 7] = [
    (9, 7, Role::Soldier),
    (7, 7, Role::Fortress),
    (6, 7, Role::Samurai),
    (5, 7, Role::Soldier),
    (4, 7, Role::Samurai),
    (3, 7, Role::Fortress),
    (1, 7, Role::Soldier),
];
const BACK_ROW: [(i32, i32, Role); 3] =
    [(6, 9, Role::General), (5, 9, Role::Marshal), (4, 9, Role::Lieutenant)];
const INTRO_MID: [(i32, i32, Role); 3] =
    [(8, 8, Role::Spy), (5, 8, Role::Lancer), (2, 8, Role::Spy)];
const BEGINNER_MID: [(i32, i32, Role); 5] = [
    (8, 8, Role::Spy),
    (7, 8, Role::Archer),
    (5, 8, Role::Lancer),
    (3, 8, Role::Archer),
    (2, 8, Role::Rider),
];

/// Rulebook coordinates (column 9..1 left to right, row 1..9 top to bottom, seen
/// from White) to a square index.
pub fn from_rulebook(column: i32, row: i32) -> usize {
    sq(9 - column, 9 - row)
}

impl Position {
    pub fn empty(mode: Mode) -> Position {
        Position {
            board: [Tower::EMPTY; N_SQ],
            hands: [[0; N_ROLES]; 2],
            turn: Color::White,
            mode,
            phase: Phase::Play,
            first_player: Color::White,
            free_draft: false,
            draft_done: [true, true],
        }
    }

    pub fn initial(mode: Mode) -> Position {
        let mut pos = Position::empty(mode);
        if mode.has_draft() {
            pos.phase = Phase::Draft;
            pos.draft_done = [false, false];
            pos.hands = [ROLE_COUNTS; 2];
            return pos;
        }
        let mid: &[(i32, i32, Role)] = match mode {
            Mode::Intro => &INTRO_MID,
            _ => &BEGINNER_MID,
        };
        for &(c, r, role) in FRONT_ROW.iter().chain(BACK_ROW.iter()).chain(mid.iter()) {
            let s = from_rulebook(c, r);
            pos.board[s].push(Piece::new(role, Color::White));
            pos.board[80 - s].push(Piece::new(role, Color::Black));
        }
        let mut hand = [0u8; N_ROLES];
        match mode {
            Mode::Intro => {
                hand[Role::Major.idx()] = 2;
                hand[Role::Lancer.idx()] = 2;
                hand[Role::Rider.idx()] = 2;
                hand[Role::Soldier.idx()] = 1;
            }
            _ => {
                hand[Role::Major.idx()] = 2;
                hand[Role::Lancer.idx()] = 2;
                hand[Role::Spy.idx()] = 1;
                hand[Role::Rider.idx()] = 1;
                hand[Role::Soldier.idx()] = 1;
            }
        }
        pos.hands = [hand; 2];
        pos
    }

    #[inline]
    pub fn hand_size(&self, color: Color) -> u32 {
        self.hands[color.idx()].iter().map(|&c| c as u32).sum()
    }

    pub fn find_marshal(&self, color: Color) -> Option<usize> {
        let m = Piece::new(Role::Marshal, color);
        // The marshal can never be covered, so it is always a top piece.
        (0..N_SQ).find(|&s| self.board[s].top() == m)
    }

    /// 64-bit key of (board, hands, side to move): the identity used for repetition.
    pub fn repetition_key(&self) -> u64 {
        let mut h: u64 = 0xcbf29ce484222325;
        let mut mix = |v: u64| {
            h ^= v;
            h = h.wrapping_mul(0x100000001b3);
            h ^= h >> 29;
        };
        for s in 0..N_SQ {
            let t = &self.board[s];
            let v = (t.p[0].0 as u64) | ((t.p[1].0 as u64) << 8) | ((t.p[2].0 as u64) << 16);
            mix(v.wrapping_add((s as u64) << 32).wrapping_add(1));
        }
        for c in 0..2 {
            for r in 0..N_ROLES {
                mix(self.hands[c][r] as u64 + 0x9e37 * (c * 14 + r) as u64);
            }
        }
        mix(self.turn as u64 + 0xabcdef);
        // Final avalanche (splitmix64).
        let mut z = h;
        z = (z ^ (z >> 30)).wrapping_mul(0xbf58476d1ce4e5b9);
        z = (z ^ (z >> 27)).wrapping_mul(0x94d049bb133111eb);
        z ^ (z >> 31)
    }
}
