// The simulation, in the browser. The rules are those of the research code:
//   src/simulation/nk_landscape.py          the market
//   src/simulation/noisy_architectures.py   head office, departments, the mix
//   src/simulation/hybrid_coupling.py       the manager and the AI
// tests/site/test_engine.py compares every step with them.
(function (root) {
  const N = 12, SIZE = 1 << N;

  // Small seeded random generator, so that every run can be repeated.
  function rng(seed) {
    let s = seed >>> 0, spare = null;
    const u = () => {
      s = (s + 0x6d2b79f5) >>> 0;
      let t = Math.imul(s ^ (s >>> 15), 1 | s);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
    const normal = () => {
      if (spare !== null) { const v = spare; spare = null; return v; }
      const r = Math.sqrt(-2 * Math.log(1 - u())), a = 2 * Math.PI * u();
      spare = r * Math.sin(a);
      return r * Math.cos(a);
    };
    const shuffle = (a) => {
      for (let i = a.length - 1; i > 0; i--) {
        const j = Math.floor(u() * (i + 1)), t = a[i];
        a[i] = a[j]; a[j] = t;
      }
      return a;
    };
    return { u, normal, shuffle, int: (n) => Math.floor(u() * n) };
  }

  // One market: how well each of the 4,096 ways to run the company performs.
  // With `departments`, a decision depends first on its own department (decisions
  // 0 to 3, 4 to 7, 8 to 11), and land.s holds what each department adds to f.
  function landscape(k, r, departments = false) {
    const deps = [], tables = [], unit = (i) => i >> 2;
    for (let i = 0; i < N; i++) {
      const others = [...Array(N).keys()].filter((j) => j !== i);
      if (departments) {
        const own = r.shuffle(others.filter((j) => unit(j) === unit(i))).slice(0, k);
        deps.push([i, ...own, ...r.shuffle(others.filter((j) => unit(j) !== unit(i))).slice(0, k - own.length)]);
      } else deps.push([i, ...r.shuffle(others).slice(0, k)]);
      tables.push(Float64Array.from({ length: 1 << (k + 1) }, r.u));
    }
    const land = { k, deps, keys: deps.map(keysOf), tables, f: new Float64Array(SIZE), max: 0, best: 0 };
    if (departments) land.s = [0, 1, 2].map(() => new Float64Array(SIZE));
    for (let i = 0; i < N; i++) add(land, i, 1);
    peak(land);
    return land;
  }
  // Where decision i looks up its payoff, for every way to run the company.
  function keysOf(d) {
    const keys = new Uint16Array(SIZE);
    for (let b = 0; b < d.length; b++) for (let c = 0; c < SIZE; c++) keys[c] |= ((c >> d[b]) & 1) << b;
    return keys;
  }
  function add(land, i, sign) {
    const keys = land.keys[i], t = land.tables[i], w = sign / N;
    for (const f of land.s ? [land.f, land.s[i >> 2]] : [land.f]) for (let c = 0; c < SIZE; c++) f[c] += w * t[keys[c]];
  }
  function peak(land) {
    let m = -1, b = 0;
    for (let c = 0; c < SIZE; c++) if (land.f[c] > m) { m = land.f[c]; b = c; }
    land.max = m; land.best = b;
  }
  // Conditions change: one decision's payoffs are drawn again.
  function shift(land, i, r) {
    add(land, i, -1);
    land.tables[i] = Float64Array.from({ length: land.tables[i].length }, r.u);
    add(land, i, 1);
    peak(land);
  }
  const copy = (l) => ({ ...l, tables: l.tables.slice(), f: l.f.slice(), ...(l.s && { s: l.s.map((a) => a.slice()) }) });

  // One period of one firm. order: the 12 decisions in random order; z: 12
  // normals, z2: one more for the second look. Returns the new configuration.
  function step(land, c, rule, p, order, z, z2) {
    const now = land.f[c], bar = rule === "clear" ? p.sigma * (p.m ?? 1) : 0;
    const looks = rule === "twice" ? p.options - 1 : p.options;
    let best = -Infinity, pick = -1, err = 0;
    for (let i = 0; i < looks; i++) {
      const o = c ^ (1 << order[i]), seen = land.f[o] + p.sigma * z[i];
      if (seen > best) { best = seen; pick = o; err = z[i]; }
    }
    if (pick < 0 || !(best - now > bar)) return c;
    if (rule === "twice") {
      const e = p.r * err + Math.sqrt(1 - p.r * p.r) * z2;
      if (!(land.f[pick] + p.sigma * e - now > bar)) return c;
    }
    return pick;
  }

  const RULES = ["any", "clear", "twice"];
  // A batch: firms on one new market, every rule with the same luck.
  function batch(p, seed, firms) {
    const r = rng(seed), base = landscape(p.k, r), T = p.periods || 60;
    const path = RULES.map(() => new Float64Array(T + 1));
    const order = [...Array(N).keys()], z = new Float64Array(N);
    for (let f = 0; f < firms; f++) {
      let land = base, own = false;
      const at = RULES.map(() => 0), start = r.int(SIZE);
      at.fill(start);
      for (let g = 0; g < 3; g++) path[g][0] += land.f[start] / land.max;
      for (let t = 1; t <= T; t++) {
        if (r.u() < p.turb) {
          if (!own) { land = copy(base); own = true; }
          shift(land, r.int(N), r);
        }
        r.shuffle(order);
        for (let i = 0; i < N; i++) z[i] = r.normal();
        const z2 = r.normal();
        for (let g = 0; g < 3; g++) {
          at[g] = step(land, at[g], RULES[g], p, order, z, z2);
          path[g][t] += land.f[at[g]] / land.max;
        }
      }
    }
    return path.map((a) => a.map((v) => (100 * v) / firms));
  }
  // ------------------------------------------- who looks for changes: departments
  // Each department studies `options` changes of its own four decisions and sees
  // only its own part of the result, with noise rho sigma. Its best change, as a
  // bit, or 0 if it does not look better by more than m times that noise. With
  // `again` (a normal for each department) it looks at its best change a second time.
  function wishes(land, c, p, options, order, z, again) {
    const noise = p.rho * p.sigma, out = [0, 0, 0];
    for (let u = 0; u < 3; u++) {
      let best = -Infinity, pick = 0, seen = 0;
      for (let i = 0; i < N && seen < options; i++) {
        const j = order[i]; if (j >> 2 !== u) continue;
        const v = land.s[u][c ^ (1 << j)] + noise * z[j]; seen++;
        if (v > best) { best = v; pick = 1 << j; }
      }
      if (!(best > land.s[u][c] + p.m * noise)) continue;
      if (!again || land.s[u][c ^ pick] + noise * again[u] > land.s[u][c]) out[u] = pick;
    }
    return out;
  }
  // The departments decide: all their changes happen at once. A second look costs
  // each of them one of its options, so the number of looks stays the same.
  const departments = (land, c, p, order, z, again) => wishes(land, c, p, p.looks / 3 - !!again, order, z, again).reduce((a, w) => a ^ w, c);
  // The mix: departments propose, each with one look less, and head office spends
  // three looks on combinations of the proposals: all of them together first, then
  // others in random order (u). It takes the best if it looks better by its own bar.
  function mix(land, c, p, order, z, zc, u) {
    const w = wishes(land, c, p, p.looks / 3 - 1, order, z), all = (w[0] && 1) | (w[1] && 2) | (w[2] && 4);
    const sets = [1, 2, 3, 4, 5, 6, 7].filter((b) => (b & ~all) === 0)
      .sort((a, b) => (a === all ? -1 : u[a - 1]) - (b === all ? -1 : u[b - 1])).slice(0, 3);
    let best = -Infinity, pick = c;
    for (const b of sets) {
      const o = c ^ (b & 1 && w[0]) ^ (b & 2 && w[1]) ^ (b & 4 && w[2]), v = land.f[o] + p.sigma * zc[b - 1];
      if (v > best) { best = v; pick = o; }
    }
    return best > land.f[c] + p.m * p.sigma ? pick : c;
  }

  // ------------------------------------------------------------------- the AI
  // A ridge regression on the 12 decisions and their 66 pairs, coded -1 and +1,
  // trained on past cases whose results it sees with noise. The penalty is chosen
  // from GRID by leave-one-out. All inputs are products of -1 and +1, so the sums
  // over cases and the ratings of all 4,096 ways come from one transform each. That
  // is the same regression as in hybrid_coupling.loo_ridge, only faster.
  const GRID = [0.3, 1, 3, 10, 30, 100, 300, 1000, 3000];
  const bits = (x) => { let n = 0; for (; x; x &= x - 1) n++; return n; };
  const moves = (size, from = 0) => (size === 0 ? [0] : [...Array(N - from).keys()].flatMap((i) => moves(size - 1, from + i + 1).map((m) => m | (1 << (from + i)))));
  const INPUTS = [...moves(1), ...moves(2)], P = INPUTS.length;   // 78
  const REACH = [...moves(1), ...moves(2), ...moves(3)];          // the 298 changes the AI looks through
  const ODD = Int8Array.from({ length: SIZE }, (_, s) => (bits(s) & 1 ? -1 : 1));
  // a[s] becomes the sum over x of a[x] times the product of the inputs in s at x.
  function transform(a) {
    for (let h = 1; h < SIZE; h *= 4) for (let i = 0; i < SIZE; i += 4 * h) for (let j = i; j < i + h; j++) {     // two decisions at a time
      const x = a[j], y = a[j + h], z = a[j + 2 * h], w = a[j + 3 * h], p = x + y, q = x - y, s = z + w, d = z - w;
      a[j] = p + s; a[j + h] = q + d; a[j + 2 * h] = p - s; a[j + 3 * h] = q - d;
    }
    return a;
  }
  // The sum of a[i + q] b[j + q] for q from `from` to `to`; four at a time is faster.
  function dot(a, i, b, j, from, to) {
    let q = from, s = 0, t = 0, u = 0, v = 0;
    for (; q + 3 < to; q += 4) { s += a[i + q] * b[j + q]; t += a[i + q + 1] * b[j + q + 1]; u += a[i + q + 2] * b[j + q + 2]; v += a[i + q + 3] * b[j + q + 3]; }
    for (; q < to; q++) s += a[i + q] * b[j + q];
    return s + t + u + v;
  }
  // The inverse of a symmetric matrix with positive eigenvalues, by Cholesky.
  function inverse(a) {
    const l = new Float64Array(P * P), v = new Float64Array(P * P), out = new Float64Array(P * P);
    for (let i = 0; i < P; i++) for (let j = 0; j <= i; j++) {
      const x = a[i * P + j] - dot(l, i * P, l, j * P, 0, j);
      l[i * P + j] = i === j ? Math.sqrt(x) : x / l[j * P + j];
    }
    // v: the inverse of l, its columns stored as rows
    for (let j = 0; j < P; j++) {
      v[j * P + j] = 1 / l[j * P + j];
      for (let i = j + 1; i < P; i++) v[j * P + i] = -dot(l, i * P, v, j * P, j, i) / l[i * P + i];
    }
    for (let i = 0; i < P; i++) for (let j = 0; j <= i; j++) out[i * P + j] = out[j * P + i] = dot(v, i * P, v, j * P, i, P);
    return out;
  }
  // cases: the ways it saw; errors: standard normals. Returns its rating of every
  // way, its own leave-one-out error, and the penalty it chose.
  function train(land, cases, errors, noise) {
    const n = cases.length, y = Float64Array.from(cases, (c, i) => land.f[c] + noise * errors[i]);
    const seen = new Float64Array(SIZE), sums = new Float64Array(SIZE); let mean = 0;
    for (let i = 0; i < n; i++) { seen[cases[i]]++; mean += y[i] / n; }
    for (let i = 0; i < n; i++) sums[cases[i]] += y[i] - mean;
    transform(seen); transform(sums);
    const avg = INPUTS.map((s) => (ODD[s] * seen[s]) / n), xy = INPUTS.map((s) => ODD[s] * sums[s]);
    const gram = new Float64Array(P * P), a = new Float64Array(P * P);
    for (let i = 0; i < P; i++) for (let j = 0; j < P; j++) { const s = INPUTS[i] ^ INPUTS[j]; gram[i * P + j] = ODD[s] * seen[s] - n * avg[i] * avg[j]; }
    let best = null;
    for (const penalty of GRID) {
      a.set(gram); for (let i = 0; i < P; i++) a[i * P + i] += penalty;
      const inv = inverse(a), rate = new Float64Array(SIZE), pull = new Float64Array(SIZE); let level = 0, own = 1 / n;
      for (let i = 0; i < P; i++) {
        const s = INPUTS[i]; let weight = 0, lean = 0;
        for (let j = 0; j < P; j++) { const v = inv[i * P + j], q = s ^ INPUTS[j]; weight += v * xy[j]; lean += v * avg[j]; pull[q] += ODD[q] * v; }
        rate[s] = ODD[s] * weight; level += weight * avg[i]; pull[s] -= 2 * ODD[s] * lean; own += lean * avg[i];
      }
      transform(rate); transform(pull);                 // the fit, and how much each case pulls its own fit
      let error = 0;
      for (let i = 0; i < n; i++) { const c = cases[i]; error += ((y[i] - mean - rate[c] + level) / (1 - own - pull[c])) ** 2 / n; }
      if (!best || error < best.error) best = { error, penalty, rate, level };
    }
    return { rating: best.rate.map((v) => v + mean - best.level), error: Math.sqrt(best.error), penalty: best.penalty };
  }
  // The AI's best change of one to three decisions, if it rates it above the present by more than `margin`.
  function proposal(ai, c, margin) {
    let best = -Infinity, pick = c;
    for (const m of REACH) { const v = ai.rating[c ^ m]; if (v > best) { best = v; pick = c ^ m; } }
    return best > ai.rating[c] + margin ? pick : c;
  }
  // The manager studies p.options changes. With `ai`, its proposal is one of them;
  // with `together`, each option counts by the average of both views. With p.twice,
  // one option less, and the best one must look better a second time as well.
  function manager(land, c, p, order, z, ai, together) {
    const offer = ai ? proposal(ai, c, 0) : c, own = [], looks = p.options - !!p.twice, count = looks - (offer !== c);
    for (let i = 0; own.length < count; i++) if (c ^ (1 << order[i]) ^ offer) own.push(order[i]);
    const options = own.sort((a, b) => a - b).map((j) => c ^ (1 << j)); if (offer !== c) options.push(offer);
    const value = (o, error) => { const gain = land.f[o] + p.sigma * error - land.f[c]; return together ? (gain + ai.rating[o] - ai.rating[c]) / 2 : gain; };
    let best = -Infinity, pick = c;
    options.forEach((o, i) => { const v = value(o, z[i]); if (v > best) { best = v; pick = o; } });
    if (!(best > (p.m * p.sigma) / (together ? 2 : 1))) return c;
    return p.twice && !(value(pick, z[looks]) > 0) ? c : pick;
  }

  // The questions a visitor can ask, and the ways of deciding that each compares.
  // For each way: a firm's next step, given the luck of the period (d).
  const WAYS = {
    search: [(land, c, p, d) => step(land, c, p.twice ? "twice" : "clear", { sigma: p.sigma, options: p.looks, m: p.m, r: 0 }, d.order.slice(0, p.looks - !!p.twice).sort((a, b) => a - b), d.z, d.z[p.looks - 1]),
      (land, c, p, d) => departments(land, c, p, d.order, d.z, p.twice && d.again), (land, c, p, d) => mix(land, c, p, d.order, d.z, d.zc, d.u)],
    decide: [(land, c, p, d) => manager(land, c, p, d.order, d.z), (land, c, p, d, ai) => manager(land, c, p, d.order, d.z, ai),
      (land, c, p, d, ai) => manager(land, c, p, d.order, d.z, ai, true), (land, c, p, d, ai) => proposal(ai, c, p.m * ai.error)],
  };
  // When something is changed: for any gain, for a clear gain, or for any gain that
  // shows again in a fresh second look. The mix has two judges already, and the AI
  // alone has nobody to look again: both stay as they are with any gain.
  const ACTS = [{ m: 0 }, { m: 1 }, { m: 0, twice: true }], RETRAIN = 20;
  // Firms on one new market. Each decides in every way and by every rule
  // (path[rule][way]), on the same market and with the same luck.
  function compare(question, p, seed, firms) {
    const r = rng(seed), ways = WAYS[question], T = p.periods || 60, ai = question === "decide";
    const base = landscape(p.k, r, question === "search"), rules = ACTS.map((rule) => ({ ...p, ...rule }));
    const path = rules.map(() => ways.map(() => new Float64Array(T + 1))), d = { order: [...Array(N).keys()] };
    const learn = (land) => train(land, Array.from({ length: p.cases }, () => r.int(SIZE)), Array.from({ length: p.cases }, r.normal), p.sigma);
    for (let f = 0; f < firms; f++) {
      let land = base, own = false, brain = ai ? learn(land) : null;
      const start = r.int(SIZE), at = rules.map(() => ways.map(() => start));
      for (const g of path) for (const w of g) w[0] += land.f[start] / land.max;
      for (let t = 1; t <= T; t++) {
        if (r.u() < p.turb) { if (!own) { land = copy(base); own = true; } shift(land, r.int(N), r); }
        r.shuffle(d.order); d.z = Array.from({ length: N }, r.normal);
        if (!ai) { d.zc = Array.from({ length: 7 }, r.normal); d.u = Array.from({ length: 7 }, r.u); d.again = Array.from({ length: 3 }, r.normal); }
        rules.forEach((rule, g) => ways.forEach((way, w) => {
          at[g][w] = way(land, at[g][w], rule, d, brain);
          path[g][w][t] += land.f[at[g][w]] / land.max;
        }));
        if (ai && t % RETRAIN === 0 && t < T) brain = learn(land);
      }
    }
    return path.map((g) => g.map((a) => a.map((v) => (100 * v) / firms)));
  }

  // Average of periods 21 to 60, as in the paper.
  const late = (path) => {
    let s = 0;
    for (let t = 21; t < path.length; t++) s += path[t];
    return s / (path.length - 21);
  };
  // The game: ten decisions on one market, from a company in the middle.
  const GAME = { rounds: 10, k: 4, sigma: 0.1, options: 4, from: 0.74, to: 0.8 };
  function newGame(seed) {
    const r = rng(seed), land = landscape(GAME.k, r);
    let start = 0, tries = 0, share;
    do { start = r.int(SIZE); share = land.f[start] / land.max; }
    while ((share < GAME.from || share > GAME.to) && ++tries < 6000);
    return { r, land, start };
  }
  // The luck of one round, the same for the visitor and for every rule.
  function luck(r) {
    const order = r.shuffle([...Array(N).keys()]), z = Array.from({ length: N }, r.normal);
    return { order, z, z2: r.normal() };
  }
  const api = { GAME, newGame, luck, N, SIZE, RULES, rng, landscape, shift, copy, step, batch, late, WAYS, ACTS, RETRAIN, REACH, train, compare };
  if (typeof module !== "undefined") module.exports = api; else root.Firm = api;
})(typeof window === "undefined" ? globalThis : window);
