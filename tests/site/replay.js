// Runs site/engine.js on the landscapes, changes and draws that Python wrote.
//   node replay.js input.json      -> the configurations of every path, as JSON
// A thin adapter: the research code gives the i-th normal to the i-th option in
// increasing decision order, engine.js to the i-th decision of `order`. So the
// studied decisions are sorted here, and the second look gets the normal after them.
const fs = require("fs"), path = require("path");
const Firm = require(path.join(__dirname, "../../site/engine.js"));
const input = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));

// A landscape with given tables, built by engine.js itself: its own generator is
// replaced by one that hands out the numbers from Python.
function given(k, deps, tables) {
  const flat = tables.flat(); let next = 0;
  const order = deps.map((d) => d.slice(1)); let i = 0;
  return Firm.landscape(k, { shuffle: () => [...order[i++]], u: () => flat[next++] });
}

console.log(JSON.stringify(input.map((c) => c.firms.map((firm) => {
  const land = given(c.k, c.deps, c.tables), out = c.rules.map(() => [firm.start]);
  const value = c.rules.map(() => [land.f[firm.start] / land.max]);
  for (const t of firm.periods) {
    if (t.change) { let n = 0; Firm.shift(land, t.change.decision, { u: () => t.change.table[n++] }); }
    c.rules.forEach((rule, g) => {
      const looks = rule.kind === "twice" ? rule.options - 1 : rule.options;
      const order = t.order.slice(0, looks).sort((a, b) => a - b);
      const now = Firm.step(land, out[g].at(-1), rule.kind, { sigma: c.sigma, options: rule.options, r: c.r, m: rule.m },
        order, t.z, t.z[looks]);
      out[g].push(now); value[g].push(land.f[now] / land.max);
    });
  }
  return { configs: out, values: value };
}))));
