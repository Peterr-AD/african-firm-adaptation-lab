// Plays the game of the website with each rule, for the averages that the page
// shows after a game. The seeds are fixed, so the result can be repeated.
//   node src/site/play_games.js          (python -m src.site.build --games writes the table)
const Firm = require("../../site/engine.js");

const GAMES = 3000, { rounds, sigma, options } = Firm.GAME;
const end = { any: 0, clear: 0 };
let error = 0;
for (let seed = 1; seed <= GAMES; seed++) {
  const { r, land, start } = Firm.newGame(seed), at = { any: start, clear: start };
  error += sigma / land.max;
  for (let round = 0; round < rounds; round++) {
    const { order, z } = Firm.luck(r);
    for (const rule in at) at[rule] = Firm.step(land, at[rule], rule, { sigma, options }, order, z, 0);
  }
  for (const rule in at) end[rule] += land.f[at[rule]] / land.max;
}
const mean = (v) => ((100 * v) / GAMES).toFixed(3);
console.log(`item,value\ngames,${GAMES}\nfirst_seed,1\nany,${mean(end.any)}\nclear,${mean(end.clear)}\ntypical_error,${mean(error)}`);
