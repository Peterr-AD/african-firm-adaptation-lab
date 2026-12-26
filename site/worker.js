// Runs the simulation beside the page, so that the page never waits for it.
// Asked for some markets, it answers with its progress and then with the sum of
// the paths and, for every market, the average of periods 21 to 60 of each way.
if (typeof importScripts === "function") importScripts("engine.js");

function markets({ question, p, seed, from, to, firms }, progress = () => {}) {
  let sum = null; const late = [];
  for (let m = from; m < to; m++) {
    // path[rule][way]: "How sure should it be?" compares three rules, the other two questions three or four ways under two rules
    const path = question === "sure" ? [Firm.batch(p, seed + m, firms)] : Firm.compare(question, p, seed + m, firms);
    sum = sum || path.map((g) => g.map((a) => new Float64Array(a.length)));
    path.forEach((g, i) => g.forEach((a, w) => a.forEach((v, t) => { sum[i][w][t] += v; })));
    late.push(path.map((g) => g.map(Firm.late)));
    progress(m + 1 - from);
  }
  return { sum, late };
}

if (typeof importScripts === "function") onmessage = ({ data }) => {
  let told = 0;
  const result = markets(data, (done) => { if (performance.now() - told > 80) { told = performance.now(); postMessage({ done }); } });
  postMessage({ done: data.to - data.from, result });
};
else module.exports = (engine) => { globalThis.Firm = engine; return markets; };
