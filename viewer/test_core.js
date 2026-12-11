// Checks the viewer's replay against the engine: every exported game is replayed with core.js and
// its final position must equal the engine's recorded final position. Also checks that every
// board move actually played is among the squares `reach` offers for that piece.
//   node viewer/test_core.js viewer/games.json
const fs = require('fs');
const G = require('./core.js');

const games = JSON.parse(fs.readFileSync(process.argv[2] || 'viewer/games.json', 'utf8'));
let ok = 0, bad = 0, moves = 0, reachMiss = 0;
for (const g of games) {
  let p = G.parseFen(g.init);
  for (const [, mv] of g.moves) {
    const m = G.parseMove(mv);
    if (m.kind === 'move') {
      moves++;
      const acts = G.reach(p, m.from).filter((r) => r.sq === m.to).map((r) => r.act);
      const want = m.action === 'move' ? 'move' : m.action;
      if (!acts.some((a) => a.split('/').includes(want))) {
        reachMiss++;
        if (reachMiss < 5) console.log(`reach miss in ${g.id} (${g.file}) move ${mv} at ${G.toFen(p)}`);
      }
    }
    p = G.apply(p, mv).pos;
  }
  if (!g.fen || G.toFen(p) === g.fen) ok++;
  else {
    bad++;
    if (bad < 5) console.log(`final position differs in ${g.id} (${g.file}):\n  viewer ${G.toFen(p)}\n  engine ${g.fen}`);
  }
}
console.log(`${games.length} games: ${ok} replay to the engine's final position, ${bad} differ; ` +
  `${moves} board moves checked against reach, ${reachMiss} not offered`);
process.exit(bad || reachMiss ? 1 : 0);
