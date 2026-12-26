// A check of the page, not a result of the study: runs "Who should look for
// changes?" and "Human or AI?" at every position of their sliders, with as many
// companies as a visitor gets, and counts which way came first.
//   node src/site/run_grid.js search       # half a minute, writes outputs/site_grid/search.csv
//   node src/site/run_grid.js decide       # about half an hour, writes outputs/site_grid/decide.csv
//   node src/site/run_grid.js count        # both -> reports/tables/site_run_check.csv
const fs = require("fs"), os = require("os"), path = require("path");
const { Worker, isMainThread, parentPort, workerData } = require("worker_threads");
const ROOT = path.join(__dirname, "../.."), SITE = path.join(ROOT, "site"), GRID = path.join(ROOT, "outputs", "site_grid");
const Firm = require(path.join(SITE, "engine.js")), markets = require(path.join(SITE, "worker.js"))(Firm);
const { RUNS, WAYS, verdict } = require(path.join(SITE, "runs.js"));
const RULES = ["any", "clear", "twice"];                    // the order of ACTS in engine.js
const SEED = 3e9;                                            // no registered run has a seed like this

function positions(question) {
  let all = [{}];
  for (const s of RUNS[question].sliders) {
    const values = []; for (let v = s.min; v <= s.max; v += s.step) values.push(v);
    all = all.flatMap((p) => values.map((v) => ({ ...p, [s.id]: v })));
  }
  return all;
}
function rows(question, at, number) {
  const run = RUNS[question], { late } = markets({ question, p: run.settings(at), seed: SEED + 1000 * number, from: 0, to: run.markets, firms: run.firms });
  return RULES.map((name, rule) => {
    const v = verdict(late.map((m) => m[rule])), ways = WAYS[question];
    return [...Object.values(at), name, v.top.length === 1 ? ways[v.order[0]].id : "too close", ways[v.order[0]].id, v.lead.toFixed(3), v.error.toFixed(3), ...v.mean.map((x) => x.toFixed(3))].join();
  });
}

// How often each way came first, over all positions and for every position of each slider.
function count() {
  const out = ["question,rule,slider,position,first,count"];
  for (const question of ["search", "decide"]) {
    const [head, ...lines] = fs.readFileSync(path.join(GRID, `${question}.csv`), "utf8").trim().split("\n").map((l) => l.trim().split(",")), ids = RUNS[question].sliders.map((s) => s.id);
    const first = [...WAYS[question].map((w) => w.id), "too close"];
    for (const rule of RULES) for (const slider of ["all", ...ids]) {
      const own = lines.filter((l) => l[head.indexOf("rule")] === rule), at = (l) => (slider === "all" ? "" : l[head.indexOf(slider)]);
      for (const value of new Set(own.map(at))) for (const way of first)
        out.push([question, rule, slider, value, way, own.filter((l) => at(l) === value && l[head.indexOf("first")] === way).length].join());
    }
  }
  fs.writeFileSync(path.join(ROOT, "reports", "tables", "site_run_check.csv"), out.join("\n") + "\n");
}

if (isMainThread && process.argv[2] === "count") count();
else if (isMainThread) {
  const [question, processes = 12] = process.argv.slice(2), all = positions(question), run = RUNS[question], out = path.join(GRID, `${question}.csv`);
  fs.mkdirSync(GRID, { recursive: true });
  const lines = Array(all.length); let next = 0, done = 0; const began = Date.now();
  for (let i = 0; i < Math.min(processes, os.cpus().length - 2); i++) {
    const w = new Worker(__filename, { workerData: { question } }), give = () => (next < all.length ? w.postMessage([next, all[next++]]) : w.terminate());
    w.on("message", ([n, r]) => {
      lines[n] = r; done++; give();
      if (done % 200 === 0) console.log(`${done} of ${all.length}, ${Math.round((Date.now() - began) / 1000)} s`);
      if (done === all.length) fs.writeFileSync(out, [[...run.sliders.map((s) => s.id), "rule", "first", "highest", "lead", "error", ...WAYS[question].map((w) => w.id)].join(), ...lines.flat(), ""].join("\n"));
    });
    give();
  }
} else parentPort.on("message", ([n, at]) => parentPort.postMessage([n, rows(workerData.question, at, n)]));
