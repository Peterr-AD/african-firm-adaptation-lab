// "Run it yourself": the three questions, their sliders, and how a result is judged.
// Used by the page (app.js) and by the check over all sliders (src/site/run_grid.js).
(function (root) {
  const FOG = { id: "fog", label: "How foggy is the information?", min: 2, max: 15, step: 1, value: 10 };
  const LINKS = { 0: "Not at all", 2: "A little", 4: "Quite", 6: "Strongly", 8: "Very strongly" };
  const RUNS = {
    sure: { markets: 80, firms: 10,
      sliders: [FOG,
        { id: "k", label: "How connected are the decisions?", min: 0, max: 8, step: 2, value: 4, word: (v) => LINKS[v] },
        { id: "a", label: "Changes the company can study at a time", min: 2, max: 12, step: 1, value: 4 },
        { id: "r", label: "How fresh is the second check?", min: 0, max: 8, step: 1, value: 0, word: (v) => (v === 0 ? "Fresh eyes" : v <= 3 ? "Mostly fresh" : v <= 6 ? "Partly the same" : "Mostly repeats") }],
      settings: (v) => ({ sigma: v.fog / 100, k: v.k, options: v.a, r: v.r / 10, turb: 0.05 }) },
    search: { markets: 80, firms: 10,
      sliders: [FOG,
        { id: "links", label: "How connected are the departments?", min: 0, max: 2, step: 1, value: 2, word: (v) => ["Not at all", "Loosely", "Closely"][v] },
        { id: "looks", label: "Looks at possible changes, the same for everyone", min: 6, max: 12, step: 3, value: 9, word: (v) => `${v} per period` },
        { id: "own", label: "Do departments see their own results more clearly than head office?", min: 0, max: 3, step: 1, value: 2, word: (v) => ["No", "A little", "Yes", "Much more"][v] }],
      // Each decision depends on others of its own department. Loosely: and on one of another department. Closely: on three.
      settings: (v) => ({ sigma: v.fog / 100, k: [2, 4, 6][v.links], looks: v.looks, rho: [1, 0.8, 1 / Math.sqrt(3), 0.4][v.own], turb: 0.05 }) },
    decide: { markets: 200, firms: 1,
      sliders: [FOG,
        { id: "k", label: "How connected are the decisions?", min: 2, max: 8, step: 2, value: 4, word: (v) => LINKS[v] },
        { id: "cases", label: "Past cases the AI learned from", min: 100, max: 800, step: 100, value: 400 },
        { id: "turb", label: "How often do conditions change?", min: 0, max: 30, step: 5, value: 10, word: (v) => (v === 0 ? "Never" : `Every ${Math.round(100 / v)} periods`) }],
      settings: (v) => ({ sigma: v.fog / 100, k: v.k, options: 4, cases: v.cases, turb: v.turb / 100 }) },
  };
  // The ways of deciding, in the order of engine.js.
  const WAYS = {
    sure: [{ id: "any", name: "Changes as soon as something looks better", short: "As soon as it looks better" }, { id: "clear", name: "Changes only for a clear gain", short: "Only for a clear gain" }, { id: "twice", name: "Checks twice", short: "Checks twice" }],
    search: [{ id: "head", name: "Head office", short: "Head office", said: "head office" }, { id: "departments", name: "The departments", short: "Departments", said: "the departments" }, { id: "mix", name: "The mix: departments propose, head office picks", short: "The mix", said: "the mix" }],
    decide: [{ id: "alone", name: "Manager alone", short: "Manager alone", said: "the manager alone" }, { id: "advice", name: "Manager decides, AI advises", short: "AI advises", said: "the AI as an adviser" }, { id: "together", name: "Manager and AI decide together", short: "Together", said: "the AI as a partner" }, { id: "alone-ai", name: "AI decides alone", short: "AI alone", said: "the AI alone" }],
  };
  const mean = (a) => a.reduce((x, y) => x + y, 0) / a.length;
  // late[market][way]. The lead of one way over another, and its 95% uncertainty.
  const gap = (late, a, b) => { const d = late.map((m) => m[a] - m[b]), lead = mean(d); return { lead, error: 1.96 * Math.sqrt(d.reduce((x, v) => x + (v - lead) ** 2, 0) / d.length / (d.length - 1)) }; };
  // As in the study, a difference counts from half a point, and only beyond its uncertainty.
  const close = ({ lead, error }) => Math.abs(lead) < Math.max(0.5, error);
  // The ways from best to worst, and those that are level at the top: one if it is clearly ahead of the second.
  function verdict(late) {
    const all = late[0].map((_, w) => mean(late.map((m) => m[w]))), order = all.map((_, w) => w).sort((a, b) => all[b] - all[a]);
    const first = gap(late, order[0], order[1]);
    return { mean: all, order, ...first, top: close(first) ? order.filter((w) => w === order[0] || close(gap(late, order[0], w))) : [order[0]] };
  }
  const api = { RUNS, WAYS, gap, close, verdict };
  if (typeof module !== "undefined") module.exports = api; else root.Runs = api;
})(typeof window === "undefined" ? globalThis : window);
