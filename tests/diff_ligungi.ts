// Differential test: replays traces produced by `gungi_cli trace` against the ligungi reference
// engine (https://github.com/beater-studios/ligungi, AGPL). It is used only as an external
// oracle at test time; none of its code is copied into this project.
//
// Usage:
//   gungi_cli trace advanced 50 1 400 > trace.jsonl
//   bun tests/diff_ligungi.ts <ligungi>/packages/@ligungi/engine/src/index.ts trace.jsonl
import { readFileSync } from 'node:fs';

const enginePath = process.argv[2];
const tracePath = process.argv[3];
if (!enginePath || !tracePath) throw new Error('usage: diff_ligungi.ts <reference index.ts> <trace.jsonl>');
const ref = await import(enginePath);

let positions = 0;
let games = 0;
let mismatches = 0;
let game: any = null;
let currentGame = -1;

for (const line of readFileSync(tracePath, 'utf8').split('\n')) {
  if (!line.trim()) continue;
  const rec = JSON.parse(line);
  if (rec.end) {
    games++;
    const fen = ref.toFen(game.position);
    const out = game.outcome;
    const winner = out ? (out.winner === 'white' ? 'w' : out.winner === 'black' ? 'b' : '-') : '?';
    const reason = out ? out.reason : 'unfinished';
    if (fen !== rec.fen || winner !== rec.winner || reason !== rec.reason) {
      mismatches++;
      console.log(`END MISMATCH game ${rec.game}: ours ${rec.fen} ${rec.winner} ${rec.reason} | ref ${fen} ${winner} ${reason}`);
    }
    continue;
  }
  if (rec.game !== currentGame) {
    currentGame = rec.game;
    game = new ref.Game(ref.parseFen(rec.fen));
  }
  positions++;
  const refFen = ref.toFen(game.position);
  if (refFen !== rec.fen) {
    mismatches++;
    console.log(`FEN MISMATCH game ${rec.game} ply ${rec.ply}: ours ${rec.fen} | ref ${refFen}`);
    break;
  }
  const refMoves = game.legalMoves().map(ref.moveToString).sort();
  const ours = rec.moves as string[];
  if (refMoves.length !== ours.length || refMoves.some((m: string, i: number) => m !== ours[i])) {
    mismatches++;
    const a = new Set(ours);
    const b = new Set(refMoves);
    console.log(`MOVE MISMATCH game ${rec.game} ply ${rec.ply} fen ${rec.fen}`);
    console.log(`  only ours: ${ours.filter((m) => !b.has(m)).join(' ')}`);
    console.log(`  only ref:  ${refMoves.filter((m: string) => !a.has(m)).join(' ')}`);
    if (mismatches > 10) break;
  }
  game.play(rec.played);
}
console.log(`checked ${positions} positions in ${games} games, ${mismatches} mismatches`);
