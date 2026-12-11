// Gungi rules core for the game viewer: positions, move replay, piece reach and descriptions.
// Mirrors engine/src (types.rs, movegen.rs, notation.rs); tested against the engine's final
// positions by viewer/test_core.js. Works in the browser (window.GungiCore) and in Node.
(function (root) {
  'use strict';
  const LETTERS = 'MGLJSNRYFPCAKT';
  const ROLES = [
    { l: 'M', k: '帥', name: 'Marshal' },
    { l: 'G', k: '大', name: 'General' },
    { l: 'L', k: '中', name: 'Lieutenant General' },
    { l: 'J', k: '小', name: 'Major General' },
    { l: 'S', k: '侍', name: 'Samurai' },
    { l: 'N', k: '槍', name: 'Lancer' },
    { l: 'R', k: '馬', name: 'Rider' },
    { l: 'Y', k: '忍', name: 'Spy' },
    { l: 'F', k: '砦', name: 'Fortress' },
    { l: 'P', k: '兵', name: 'Soldier' },
    { l: 'C', k: '砲', name: 'Cannon' },
    { l: 'A', k: '弓', name: 'Archer' },
    { l: 'K', k: '筒', name: 'Musketeer' },
    { l: 'T', k: '謀', name: 'Tactician' },
  ];
  const ROLE = {};
  ROLES.forEach((r) => { ROLE[r.l] = r; });
  const MODES = { intro: { max: 2, marshalStacks: false }, beginner: { max: 2, marshalStacks: false },
    intermediate: { max: 2, marshalStacks: true }, advanced: { max: 3, marshalStacks: true } };

  // Movement rules from the mover's point of view (dy > 0 is forward). base 0 = unlimited.
  const S = (dx, dy, base) => ({ t: 'slide', dx, dy, base });
  const ORTH = [[0, 1], [0, -1], [1, 0], [-1, 0]];
  const DIAG = [[1, 1], [-1, 1], [1, -1], [-1, -1]];
  const RULES = {
    M: [...ORTH, ...DIAG].map(([x, y]) => S(x, y, 1)),
    G: [...ORTH.map(([x, y]) => S(x, y, 0)), ...DIAG.map(([x, y]) => S(x, y, 1))],
    L: [...DIAG.map(([x, y]) => S(x, y, 0)), ...ORTH.map(([x, y]) => S(x, y, 1))],
    J: [S(0, 1, 1), S(1, 1, 1), S(-1, 1, 1), S(1, 0, 1), S(-1, 0, 1), S(0, -1, 1)],
    S: [S(0, 1, 1), S(1, 1, 1), S(-1, 1, 1), S(0, -1, 1)],
    N: [S(0, 1, 2), S(1, 1, 1), S(-1, 1, 1), S(0, -1, 1)],
    R: [S(0, 1, 2), S(0, -1, 2), S(1, 0, 1), S(-1, 0, 1)],
    Y: DIAG.map(([x, y]) => S(x, y, 2)),
    F: [S(0, 1, 1), S(1, 0, 1), S(-1, 0, 1), S(1, -1, 1), S(-1, -1, 1)],
    P: [S(0, 1, 1), S(0, -1, 1)],
    C: [{ t: 'jump', min: 3, base: 3 }, S(1, 0, 1), S(-1, 0, 1), S(0, -1, 1)],
    A: [{ t: 'jump', min: 2, base: 2 }, { t: 'volley' }, S(0, -1, 1)],
    K: [{ t: 'jump', min: 2, base: 2 }, S(1, -1, 1), S(-1, -1, 1)],
    T: [S(1, 1, 1), S(-1, 1, 1), S(0, -1, 1)],
  };

  const sq = (f, r) => r * 9 + f;
  const fileOf = (s) => s % 9;
  const rankOf = (s) => Math.floor(s / 9);
  const onBoard = (f, r) => f >= 0 && f < 9 && r >= 0 && r < 9;
  const name = (s) => 'abcdefghi'[fileOf(s)] + (rankOf(s) + 1);
  const parseSq = (t) => sq(t.charCodeAt(0) - 97, Number(t[1]) - 1);
  const piece = (ch) => ({ role: ch.toUpperCase(), color: ch === ch.toUpperCase() ? 'w' : 'b' });
  const letter = (p) => (p.color === 'w' ? p.role : p.role.toLowerCase());
  const top = (t) => t[t.length - 1];
  const opp = (c) => (c === 'w' ? 'b' : 'w');

  function emptyHand() { const h = {}; for (const l of LETTERS) h[l] = 0; return h; }

  function parseFen(fen) {
    const [board, turn, hands, mode, phase, first] = fen.trim().split(/\s+/);
    const b = Array.from({ length: 81 }, () => []);
    board.split('/').forEach((row, i) => {
      const r = 8 - i;
      let f = 0;
      for (let k = 0; k < row.length; k++) {
        const c = row[k];
        if (/[1-9]/.test(c)) { f += Number(c); continue; }
        let letters = c;
        if (c === '(') { const end = row.indexOf(')', k); letters = row.slice(k + 1, end); k = end; }
        b[sq(f, r)] = [...letters].map(piece);
        f++;
      }
    });
    const h = { w: emptyHand(), b: emptyHand() };
    if (hands !== '-') {
      for (const m of hands.matchAll(/(\d*)([A-Za-z])/g)) {
        const p = piece(m[2]);
        h[p.color][p.role] += m[1] ? Number(m[1]) : 1;
      }
    }
    const body = phase.replace('+', '');
    return {
      board: b, hands: h, turn, mode, first, freeDraft: phase.endsWith('+'),
      phase: body === 'p' ? 'play' : 'draft',
      done: body === 'p' ? { w: true, b: true } : { w: body.includes('w'), b: body.includes('b') },
    };
  }

  function toFen(p) {
    const ranks = [];
    for (let r = 8; r >= 0; r--) {
      let text = '', empty = 0;
      for (let f = 0; f < 9; f++) {
        const t = p.board[sq(f, r)];
        if (!t.length) { empty++; continue; }
        if (empty) { text += empty; empty = 0; }
        const s = t.map(letter).join('');
        text += t.length > 1 ? `(${s})` : s;
      }
      if (empty) text += empty;
      ranks.push(text);
    }
    let hands = '';
    for (const c of ['w', 'b']) for (const l of LETTERS) {
      const n = p.hands[c][l];
      if (n) hands += (n > 1 ? n : '') + (c === 'w' ? l : l.toLowerCase());
    }
    const phase = (p.phase === 'play' ? 'p' : 'd' + (p.done.w ? 'w' : '') + (p.done.b ? 'b' : '')) + (p.freeDraft ? '+' : '');
    return [ranks.join('/'), p.turn, hands || '-', p.mode, phase, p.first].join(' ');
  }

  function clone(p) {
    return { ...p, board: p.board.map((t) => t.map((x) => ({ ...x }))), hands: { w: { ...p.hands.w }, b: { ...p.hands.b } }, done: { ...p.done } };
  }

  // Parses a move string: {kind:'move'|'drop'|'done', from, to, action, role, betray}.
  function parseMove(text) {
    if (text === 'done') return { kind: 'done' };
    const [body, levels] = text.split('^');
    const betray = levels !== undefined;
    if (body.includes('*')) return { kind: 'drop', role: body[0], to: parseSq(body.slice(2, 4)), betray };
    const action = body[4] === 'x' ? 'capture' : body[4] === '=' ? 'stack' : 'move';
    return { kind: 'move', from: parseSq(body.slice(0, 2)), to: parseSq(body.slice(2, 4)), action, betray };
  }

  // Applies a (legal) move and returns the new position plus what happened, for the viewer.
  function apply(p0, text) {
    const p = clone(p0);
    const color = p.turn;
    const mv = parseMove(text);
    const info = { color, mv, captured: [], betrayed: [] };
    const land = (to, pc, betray) => {
      const t = p.board[to];
      if (betray) {
        t.forEach((x, i) => {
          if (x.color !== color) { p.hands[color][x.role]--; info.betrayed.push(x.role); t[i] = { role: x.role, color }; }
        });
      }
      t.push(pc);
    };
    if (mv.kind === 'move') {
      const pc = p.board[mv.from].pop();
      info.role = pc.role;
      if (mv.action === 'move') p.board[mv.to] = [pc];
      else if (mv.action === 'capture') {
        info.captured = p.board[mv.to].filter((x) => x.color !== color).map((x) => x.role);
        p.board[mv.to] = [...p.board[mv.to].filter((x) => x.color === color), pc];
      } else land(mv.to, pc, mv.betray);
    } else if (mv.kind === 'drop') {
      p.hands[color][mv.role]--;
      info.role = mv.role;
      land(mv.to, { role: mv.role, color }, mv.betray);
    } else {
      p.done[color] = true;
    }
    if (p.phase === 'play') { p.turn = opp(color); return { pos: p, info }; }
    if (Object.values(p.hands[color]).every((n) => n === 0)) p.done[color] = true;
    const second = opp(p.first);
    const finished = p.freeDraft ? p.done.w && p.done.b : p.done[second];
    if (finished) { p.phase = 'play'; p.done = { w: true, b: true }; p.turn = p.first; }
    else if (!p.done[opp(color)]) p.turn = opp(color);
    return { pos: p, info };
  }

  // Squares the top piece on `from` reaches, each with what it may do there:
  // {sq, act: 'move'|'capture'|'stack'|'capture/stack'}. Ignores whether the move would leave
  // its own Marshal capturable (the full engine also checks that).
  function reach(p, from) {
    const tower = p.board[from];
    const pc = top(tower);
    if (!pc) return [];
    const tier = tower.length;
    const sign = pc.color === 'w' ? 1 : -1;
    const f0 = fileOf(from), r0 = rankOf(from);
    const at = (dx, dy) => { const f = f0 + dx * sign, r = r0 + dy * sign; return onBoard(f, r) ? sq(f, r) : -1; };
    const h = (s) => p.board[s].length;
    const out = new Set();
    for (const rule of RULES[pc.role]) {
      if (rule.t === 'slide') {
        const max = rule.base === 0 ? 8 : rule.base + tier - 1;
        for (let d = 1; d <= max; d++) {
          const s = at(rule.dx * d, rule.dy * d);
          if (s < 0) break;
          out.add(s);
          if (h(s)) break;
        }
      } else if (rule.t === 'jump') {
        const max = rule.base + tier - 1;
        for (let d = 1; d <= max; d++) {
          const s = at(0, d);
          if (s < 0) break;
          if (d >= rule.min) out.add(s);
          if (h(s) > tier) break;
        }
      } else {
        for (let k = 1; k <= tier; k++) for (const side of [-1, 1]) {
          const s = at(side * k, k + 1);
          if (s < 0) continue;
          let clear = true;
          for (let j = 1; j <= k && clear; j++) for (const dx of [side * (j - 1), side * j]) {
            const c = at(dx, j);
            if (c < 0 || h(c) > tier) clear = false;
          }
          if (clear) out.add(s);
        }
      }
    }
    const rules = MODES[p.mode] || MODES.advanced;
    const res = [];
    for (const s of out) {
      const t = p.board[s];
      const tp = top(t);
      if (!tp) { res.push({ sq: s, act: 'move' }); continue; }
      if (t.length > tier) continue;
      if (tp.role === 'M') { if (tp.color !== pc.color) res.push({ sq: s, act: 'capture' }); continue; }
      const canStack = t.length + 1 <= rules.max && (pc.role !== 'M' || rules.marshalStacks);
      if (tp.color === pc.color) { if (canStack) res.push({ sq: s, act: 'stack' }); }
      else res.push({ sq: s, act: canStack ? 'capture/stack' : 'capture' });
    }
    return res;
  }

  // Plain-language movement of a piece at a tier.
  function describe(role, tier) {
    const plus = (b) => b + tier - 1;
    const word = (n) => (n === 1 ? '1 square' : `up to ${n} squares`);
    switch (role) {
      case 'M': return `${word(plus(1))} in any direction.`;
      case 'G': return `Any distance forward, back and sideways; ${word(plus(1))} diagonally.`;
      case 'L': return `Any distance diagonally; ${word(plus(1))} forward, back and sideways.`;
      case 'J': return `${word(plus(1))} forward, forward-diagonally, sideways or back (not back-diagonally).`;
      case 'S': return `${word(plus(1))} forward, forward-diagonally or back.`;
      case 'N': return `${word(plus(2))} forward; ${word(plus(1))} forward-diagonally or back.`;
      case 'R': return `${word(plus(2))} forward or back; ${word(plus(1))} sideways.`;
      case 'Y': return `${word(plus(2))} along any diagonal.`;
      case 'F': return `${word(plus(1))} forward, sideways or back-diagonally.`;
      case 'P': return `${word(plus(1))} forward or back.`;
      case 'C': return `Jumps forward ${tier === 1 ? 'exactly 3' : `3 to ${2 + tier}`} squares over towers no taller than itself; ${word(plus(1))} sideways or back.`;
      case 'K': return `Jumps forward ${tier === 1 ? 'exactly 2' : `2 to ${1 + tier}`} squares over towers no taller than itself; ${word(plus(1))} back-diagonally.`;
      case 'A': return `Shoots forward ${tier === 1 ? '2' : `2 to ${1 + tier}`} squares, or to the squares (±k, k+1) for k up to ${tier}, over towers no taller than itself; ${word(plus(1))} back.`;
      case 'T': return `${word(plus(1))} forward-diagonally or back. When it stacks on a tower holding enemy pieces it may betray them: swap each for a matching piece from hand.`;
      default: return '';
    }
  }

  const api = { ROLES, ROLE, LETTERS, MODES, parseFen, toFen, apply, reach, describe, parseMove, name, sq, fileOf, rankOf, top };
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  else root.GungiCore = api;
})(typeof window !== 'undefined' ? window : globalThis);
