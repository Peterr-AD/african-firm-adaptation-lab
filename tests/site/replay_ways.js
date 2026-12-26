// The questions "Who should look for changes?" and "Human or AI?" on the markets,
// changes and draws that Python wrote. Nothing is adapted: site/engine.js uses the
// draws as the research code does.
//   node replay_ways.js input.json      -> every path, and the AI's ratings, as JSON
const fs = require("fs"), path = require("path");
const Firm = require(path.join(__dirname, "../../site/engine.js"));
const input = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));

// A market with given links and payoffs, built by engine.js itself.
function given(c) {
  const flat = c.tables.flat(), half = c.question === "search"; let next = 0, i = 0;
  const shuffle = half ? (() => { let own = false; return (left) => { own = !own; const d = c.deps[Math.floor(i++ / 2)].slice(1); return d.filter((j) => left.includes(j)); }; })()
    : () => c.deps[i++].slice(1);
  return Firm.landscape(c.k, { shuffle, u: () => flat[next++] }, half);
}

console.log(JSON.stringify(input.map((c) => c.firms.map((firm) => {
  const land = given(c), ways = Firm.WAYS[c.question], out = [], value = [], brains = [];
  let brain = null;
  const learn = (e) => { brain = Firm.train(land, firm.lessons[e].cases, firm.lessons[e].errors, c.p.sigma);
    brains.push({ rating: firm.look.map((x) => brain.rating[x]), error: brain.error, penalty: brain.penalty }); };
  if (firm.lessons) learn(0);
  const at = Firm.ACTS.map(() => ways.map(() => firm.start));
  const note = () => { out.push(at.flat()); value.push(at.flat().map((x) => land.f[x] / land.max)); };
  note();
  firm.periods.forEach((d, i) => {
    if (d.change) { let n = 0; Firm.shift(land, d.change.decision, { u: () => d.change.table[n++] }); }
    Firm.ACTS.forEach((rule, g) => ways.forEach((way, w) => { at[g][w] = way(land, at[g][w], { ...c.p, ...rule }, d, brain); }));
    note();
    const t = i + 1; if (firm.lessons && t % Firm.RETRAIN === 0 && t < firm.periods.length) learn(t / Firm.RETRAIN);
  });
  return { configs: out, values: value, brains };
}))));
