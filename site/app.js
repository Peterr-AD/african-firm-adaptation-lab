{
  const $ = (id) => document.getElementById(id), root = document.documentElement;
  const sign = (v, d = 0) => (v > 0 ? "+" : v < 0 ? "−" : "") + Math.abs(v).toFixed(d);

  // ---------------------------------------------------------------- light and dark
  const isDark = () => (root.dataset.theme ? root.dataset.theme === "dark" : matchMedia("(prefers-color-scheme: dark)").matches);
  const themeLabel = () => { $("theme").textContent = isDark() ? "Light mode" : "Dark mode"; };
  $("theme").addEventListener("click", () => {
    root.dataset.theme = isDark() ? "light" : "dark";
    try { localStorage.setItem("lab-theme", root.dataset.theme); } catch (e) {}
    themeLabel();
  });
  const themeWatch = new MutationObserver(() => { themeLabel(); window.cityTheme && cityTheme(); });
  themeWatch.observe(root, { attributes: true, attributeFilter: ["data-theme"] });
  matchMedia("(prefers-color-scheme: dark)").addEventListener("change", themeLabel); themeLabel();

  // --------------------------------------------------- side menu on narrow screens
  const side = $("side"), links = [["#top", "Start"], ...[...document.querySelectorAll("nav a")].map((a) => [a.getAttribute("href"), a.textContent])];
  $("side-links").innerHTML = links.map(([h, t]) => `<a href="${h}">${t}</a>`).join("");
  $("menu").addEventListener("click", () => {
    // Mark the section the reader is in now.
    let here = 0; links.forEach(([h], i) => { if (document.querySelector(h).getBoundingClientRect().top < innerHeight / 3) here = i; });
    [...$("side-links").children].forEach((a, i) => { a.classList.toggle("here", i === here); if (i === here) a.setAttribute("aria-current", "true"); else a.removeAttribute("aria-current"); });
    if (side.showModal) side.showModal(); else side.setAttribute("open", "");
  });
  const shut = () => (side.close ? side.close() : side.removeAttribute("open"));
  $("side-close").addEventListener("click", shut);
  side.addEventListener("click", (e) => { if (e.target === side && e.clientX > side.getBoundingClientRect().right) shut(); if (e.target.closest("a")) shut(); });
  matchMedia("(min-width: 861px)").addEventListener("change", (e) => { if (e.matches && side.hasAttribute("open")) shut(); });

  // ------------------------------------------------------------------------ the game
  const { rounds: ROUNDS, sigma: SIGMA, options: OPTIONS } = Firm.GAME; let g;
  const score = (c) => (100 * g.land.f[c]) / g.land.max;
  function newGame() {
    const { r, land, start } = Firm.newGame((Date.now() ^ (Math.random() * 1e9)) >>> 0);
    g = { r, land, you: start, any: start, clear: start, round: 0, checks: 3, marks: [] };
    $("g-err").textContent = Math.round((100 * SIGMA) / land.max);
    $("g-result").hidden = true; $("g-acts").hidden = false; deal();
  }
  function deal() {
    const { r, land } = g;
    const { order, z, z2 } = Firm.luck(r); g.z2 = z2;
    // The rules play the same rounds with the same luck.
    for (const rule of ["any", "clear"]) g[rule] = Firm.step(land, g[rule], rule, { sigma: SIGMA, options: OPTIONS }, order, z, 0);
    let best = -Infinity;
    for (let i = 0; i < OPTIONS; i++) { const o = g.you ^ (1 << order[i]), s = land.f[o] + SIGMA * z[i]; if (s > best) { best = s; g.pick = o; } }
    g.first = (100 * (best - land.f[g.you])) / land.max; g.second = null;
    $("g-round").textContent = `Decision ${g.round + 1} of ${ROUNDS}`;
    $("card").classList.remove("turn"); turned(false); $("g-acts").hidden = false; $("g-nextbox").hidden = true; show();
  }
  // What a screen reader hears: only the side of the card that is up, and every result.
  const turned = (back) => { $("g-front").setAttribute("aria-hidden", back); $("g-back").setAttribute("aria-hidden", !back); };
  const tell = (text) => { $("g-live").textContent = text; };
  const heard = () => `${$("g-round").textContent}. ${$("g-front").querySelector("p").textContent} ${$("g-seen").textContent} ${$("g-more").textContent}`;
  function show() {
    $("g-seen").textContent = sign(Math.round(g.second ?? g.first));
    $("g-more").textContent = g.second === null ? "points" : `points on the second check. The first report said ${sign(Math.round(g.first))}.`;
    $("g-check").disabled = g.checks === 0 || g.second !== null; $("g-left").textContent = g.checks;
    const s = score(g.you); $("g-score").textContent = s.toFixed(0); $("g-bar").style.width = s + "%";
    $("g-dots").innerHTML = Array.from({ length: ROUNDS }, (_, i) => {
      const m = g.marks[i]; if (m === undefined) return `<li class="${i === g.round ? "now" : ""}">${i + 1}</li>`;
      return `<li class="${m > 0.5 ? "up" : m < -0.5 ? "down" : "same"}">${sign(Math.round(m)) || "0"}</li>`;
    }).join("");
  }
  $("g-check").addEventListener("click", () => {
    g.checks--; g.second = (100 * (g.land.f[g.pick] + SIGMA * g.z2 - g.land.f[g.you])) / g.land.max; show();
    tell(`${$("g-seen").textContent} ${$("g-more").textContent}`); $("g-yes").focus({ preventScroll: true });
  });
  function decide(change) {
    const truth = score(g.pick) - score(g.you), whole = Math.round(truth);
    if (change) g.you = g.pick;
    g.marks.push(change ? truth : 0); g.round++; show();
    $("g-did").textContent = change ? "You changed it" : "You left it";
    $("g-truthtext").textContent = change ? "In truth the change was worth" : "In truth the change would have been worth";
    $("g-true").textContent = sign(whole) || "0"; $("g-true").className = whole > 0 ? "up" : whole < 0 ? "down" : "";
    $("g-lesson").textContent = "points. " + (whole === 0 ? "It made almost no difference." : change === whole > 0 ? "Good call." : change ? "The report looked better than the truth." : "This one was a real gain.");
    $("card").classList.add("turn"); turned(true); $("g-acts").hidden = true; $("g-nextbox").hidden = false;
    $("g-next").textContent = g.round < ROUNDS ? "Next decision" : "See how you did"; $("g-next").focus({ preventScroll: true });
    tell(`${$("g-did").textContent}. ${$("g-truthtext").textContent} ${$("g-true").textContent} ${$("g-lesson").textContent} Your company is at ${$("g-score").textContent}.`);
  }
  $("g-yes").addEventListener("click", () => decide(true)); $("g-no").addEventListener("click", () => decide(false));
  $("g-next").addEventListener("click", () => {
    if (g.round >= ROUNDS) return finish();
    deal(); $("g-yes").focus({ preventScroll: true }); tell(heard());
  });
  $("g-again").addEventListener("click", () => { newGame(); $("play").scrollIntoView(); $("g-yes").focus({ preventScroll: true }); tell(heard()); });
  function finish() {
    const rows = [["You", score(g.you), "you"], ["Changes whenever it looks better", score(g.any), ""], ["Asks for a clear gain", score(g.clear), ""]];
    const you = rows[0][1], top = Math.max(rows[1][1], rows[2][1]), low = Math.min(rows[1][1], rows[2][1]);
    $("g-title").textContent = you > top + 0.5 ? "You beat both rules." : you >= top - 0.5 ? "You matched the best rule." : you > low + 0.5 ? "You beat one of the two rules." : "This time the rules did as well or better.";
    $("g-race").innerHTML = rows.map(([n, v, c]) => `<div class="${c}"><span>${n}</span><i style="width:${v}%"></i><b>${v.toFixed(0)}</b></div>`).join("");
    $("g-note").textContent = `Ten decisions are few, so luck matters a lot. Over ${DATA.game.games.toLocaleString("en-US")} games played by the computer, asking for a clear gain ended at ${DATA.game.clear} points on average. Changing whenever the report looked better ended at ${DATA.game.any}.`;
    $("g-result").hidden = false; $("g-nextbox").hidden = true; $("g-again").focus({ preventScroll: true });
    $("g-result").scrollIntoView({ block: "nearest" });
    tell(`${$("g-title").textContent} ${rows.map(([n, v]) => `${n}: ${v.toFixed(0)}`).join(". ")}. ${$("g-note").textContent}`);
  }
  newGame();

  // ------------------------------------------------------------------------ finding 1
  const pick = (name, draw) => { for (const e of document.querySelectorAll(`[name=${name}]`)) e.addEventListener("change", () => draw(e.value)); draw(document.querySelector(`[name=${name}]:checked`).value); };
  $("bars1").innerHTML = ["Checks twice", "Asks for a clearly bigger gain"].map((n, i) => `<div><span>${n}</span><p><i style="background:var(--${i ? "clear" : "twice"})"></i><b></b></p></div>`).join("");
  pick("who", (v) => [DATA.fresh[v], DATA.clear].forEach((x, i) => {
    const d = $("bars1").children[i]; d.querySelector("i").style.width = `${(x / 6) * 78}%`; d.querySelector("b").textContent = sign(x, 1);
  }));

  // ------------------------------------------------------------------------ finding 2
  $("org").innerHTML = `<g stroke="var(--line)" stroke-width="3">${[90, 260, 430].map((x) => `<path d="M260 66L${x} 158"/>`).join("")}</g>
    <path class="lk" d="M160 188H190"/><path class="lk" d="M330 188H360"/><path class="lk" d="M90 220C150 256 370 256 430 220"/>
    <rect id="o-head" x="170" y="14" width="180" height="56" rx="6" fill="#2149c9"/><text x="260" y="48">Head office</text>
    ${["Sales", "Production", "Finance"].map((n, i) => `<rect class="unit" x="${20 + i * 170}" y="158" width="140" height="60" rx="6" fill="var(--unit)"/><text x="${90 + i * 170}" y="194">${n}</text>`).join("")}`;
  $("split").insertAdjacentHTML("afterend", '<div class="splitkey"><div><b id="k-h"></b>Head office does better</div><div><b id="k-u"></b>Departments do better</div></div><p class="cap" id="k-n"></p>');
  $("split").innerHTML = '<i style="background:#2f5cf0"></i><i style="background:var(--even)"></i><i style="background:var(--units)"></i>';
  pick("links", (v) => {
    const [h, u, n, all] = DATA.search[v];
    [h, n, u].forEach((x, i) => { $("split").children[i].style.width = `${(100 * x) / all}%`; });
    $("k-h").textContent = h; $("k-u").textContent = u; $("k-n").textContent = `Out of ${all} simulated situations. Gray: ${n} with no clear winner. Loosely means that each decision has one link to another department. Closely means several. The department names are only examples.`;
    const lk = document.querySelectorAll("#org .lk"), on = { none: 0, few: 1, many: 3 }[v];
    lk.forEach((e, i) => { e.style.opacity = i < on ? 1 : 0; });
    $("o-head").classList.toggle("win", h > u); document.querySelectorAll("#org .unit").forEach((e) => e.classList.toggle("win", u > h));
  });

  // ------------------------------------------------------------------------ finding 3
  const GROUPS = [["Manager and AI decide together", "#8a5cf6", ["hybrid_voting", "voting_recheck"]], ["Manager decides, AI advises", "#2f6bf2", ["ai_advisory", "advisory_recheck"]],
    ["AI lists options, manager chooses", "#13a893", ["shortlist_always"]], ["Manager alone", "#e0559b", ["human_only", "human_recheck"]],
    ["AI proposes, manager approves", "#8b93ab", ["human_contestation"]], ["AI has the final say", "var(--ink)", ["ai_only", "ai_authority"]]];
  $("dots").innerHTML = Array.from({ length: 800 }, (_, i) => `<circle cx="${6.5 + Math.floor(i / 20) * 13}" cy="${6 + (i % 20) * 12.6}" r="4.6" style="transition-delay:${Math.floor(i / 20) * 9}ms"/>`).join("");
  pick("rule3", (v) => {
    const n = GROUPS.map(([, , d]) => d.reduce((s, k) => s + DATA.decide[v][k], 0)), dots = $("dots").children; let i = 0;
    n.forEach((k, j) => { for (let q = 0; q < k; q++) dots[i++].setAttribute("fill", GROUPS[j][1]); });
    $("list3").innerHTML = GROUPS.map(([name, c], j) => `<li class="${j === 5 ? "zero" : ""}"><i style="background:${c}"></i><span>${name}</span><b>${n[j]}</b></li>`).join("");
  });

  // ------------------------------------------------------------------------ finding 4
  function lines4() {
    const s = $("lines4"), W = Math.max(280, s.clientWidth), H = 380, L = 14, R = 14, T = 58, B = 46, names = FOG.map((n, i) => (W > 430 || i % 4 === 0 ? n : ""));
    const x = (i) => L + 24 + ((W - L - R - 48) * i) / 4, y = (v) => T + ((1.5 - v) / 3) * (H - T - B);
    const path = (d) => d.map((q, i) => `${i ? "L" : "M"}${x(i)} ${y(q[0])}`).join("");
    const mark = (d, c, up) => d.map((q, i) => `<path d="M${x(i)} ${y(q[1])}V${y(q[2])}" stroke="${c}" stroke-width="3"/><circle cx="${x(i)}" cy="${y(q[0])}" r="7" fill="${c}"/>` + (i === 4 || (i === 0 && up) ? `<text x="${x(i)}" y="${up && i ? y(q[1]) + 22 : y(q[2]) - 9}" text-anchor="middle" font-size="16" font-weight="700">${Math.abs(q[0]).toFixed(i ? (up ? 1 : 2) : 1)}</text>` : "")).join("");
    s.setAttribute("viewBox", `0 0 ${W} ${H}`); s.setAttribute("height", H);
    s.innerHTML = `<g fill="var(--ink)"><rect x="${L}" y="${y(0.5)}" width="${W - L - R}" height="${y(-0.5) - y(0.5)}" fill="var(--band)"/>
      <path d="M${L} ${y(0)}H${W - R}" stroke="var(--soft)"/><text x="${W - R - 8}" y="${y(0.5) + 20}" text-anchor="end" font-size="14" fill="var(--soft)">Too close to call</text>
      <text x="${L}" y="20" font-size="16" font-weight="700">Points ahead: taking advice</text><text x="${L}" y="${H - B + 6}" font-size="16" font-weight="700">Points ahead: deciding together</text>
      <path d="${path(DATA.advice.none)}" fill="none" stroke="var(--any)" stroke-width="3"/><path d="${path(DATA.advice.tuned)}" fill="none" stroke="var(--clear)" stroke-width="3"/>
      ${mark(DATA.advice.none, "var(--any)", true)}${mark(DATA.advice.tuned, "var(--clear)", false)}
      ${names.map((n, i) => `<text x="${x(i)}" y="${H - 6}" text-anchor="${i === 0 ? "start" : i === 4 ? "end" : "middle"}" ${i === 0 ? `dx="-24"` : i === 4 ? `dx="24"` : ""} font-size="14" fill="var(--soft)">${n}</text>`).join("")}</g>`;
  }
  const lead = (d) => (Math.abs(d[4][0]) < 0.5 ? "too close to call" : "deciding together ahead");
  $("lines4").setAttribute("aria-label", `Two lines, from clear to very foggy information. If both change as soon as something looks better, taking advice starts ${DATA.advice.none[0][0].toFixed(1)} points ahead and ends ${Math.abs(DATA.advice.none[4][0]).toFixed(1)} points behind. If both ask for a clear gain, it starts ${DATA.advice.tuned[0][0].toFixed(1)} points ahead and ends ${Math.abs(DATA.advice.tuned[4][0]).toFixed(2)} points behind, ${lead(DATA.advice.tuned)}.`);
  $("lines4").insertAdjacentHTML("afterend", '<ul class="list"><li><i style="background:var(--any)"></i><span>Both change as soon as something looks better</span></li><li><i style="background:var(--clear)"></i><span>Both ask for a clear gain</span></li></ul><p class="cap">From left to right, the manager\'s information gets foggier. Vertical lines show the uncertainty.</p>');
  const lineWatch = new ResizeObserver(lines4); lineWatch.observe($("lines4").parentElement);

  // ------------------------------------------------------------------------ run it yourself
  const { RUNS, WAYS } = Runs, LABEL = '700 15px "Red Hat Text", system-ui, sans-serif';
  const values = {}, results = {}; let question = "sure", rule = 1, drawn = 0;
  for (const q in RUNS) values[q] = Object.fromEntries(RUNS[q].sliders.map((s) => [s.id, s.value]));
  const companies = () => RUNS[question].markets * RUNS[question].firms;
  // Three rules are three lines. In the other questions each rule has its own picture.
  const shown = () => results[question] && results[question][question === "sure" ? 0 : rule];
  function sliders() {
    const text = (s) => (s.id === "fog" ? fogWord(values[question].fog) : s.word ? s.word(values[question][s.id]) : values[question][s.id]);
    $("r-sliders").innerHTML = RUNS[question].sliders.map((s) => `<label for="r-${s.id}">${s.label} <output id="r-${s.id}-out" for="r-${s.id}">${text(s)}</output></label><input id="r-${s.id}" type="range" min="${s.min}" max="${s.max}" step="${s.step}" value="${values[question][s.id]}">`).join("");
    for (const s of RUNS[question].sliders) $(`r-${s.id}`).addEventListener("input", (e) => { values[question][s.id] = +e.target.value; $(`r-${s.id}-out`).textContent = text(s); captions(); });
  }
  // Each caption names the question, and the rule or the slider position, that it is about.
  function captions() {
    for (const e of document.querySelectorAll("#run [data-for]")) {
      const { for: q, rule: r = rule, links = values[question].links } = e.dataset;
      e.hidden = q !== question || +r !== rule || (links !== undefined && +links !== values[question].links);
    }
  }
  const ruler = document.createElement("canvas").getContext("2d");
  // Room for the names at the end of the lines, measured in the font in use.
  const nameRoom = () => { ruler.font = LABEL; return Math.ceil(Math.max(...WAYS[question].map((w) => ruler.measureText(w.short).width))) + 22; };
  const color = (w) => `var(--${WAYS[question][w].id})`;
  function chart(part = 1) {
    const s = $("r-chart"), W = Math.max(280, s.clientWidth), H = 360, L = 36, R = W > 560 ? nameRoom() : 16, T = 14, B = 34, now = shown();
    s.setAttribute("viewBox", `0 0 ${W} ${H}`); s.setAttribute("height", H); if (!now) { s.innerHTML = ""; return; }
    const all = now.path.flatMap((a) => [...a]), lo = Math.floor(Math.min(...all) / 5) * 5, hi = Math.ceil(Math.max(...all) / 5) * 5;
    const x = (t) => L + ((W - L - R) * t) / 60, y = (v) => T + ((hi - v) / (hi - lo)) * (H - T - B), upto = Math.max(1, Math.round(60 * part));
    let grid = ""; for (let v = lo; v <= hi; v += 5) grid += `<path d="M${L} ${y(v)}H${W - R}" stroke="#ffffff26"/><text x="${L - 8}" y="${y(v) + 5}" text-anchor="end" font-size="14" fill="#c0c7e2">${v}</text>`;
    const ends = now.path.map((p, i) => ({ i, y: y(p[upto]) })).sort((a, b) => a.y - b.y), last = ends.length - 1;
    for (let i = 1; i <= last; i++) ends[i].y = Math.max(ends[i].y, ends[i - 1].y + 20);
    const over = ends[last].y - (H - B); if (over > 0) ends.forEach((e) => { e.y -= over; });
    s.innerHTML = grid + now.path.map((p, i) => `<path d="${Array.from({ length: upto + 1 }, (_, t) => `${t ? "L" : "M"}${x(t).toFixed(1)} ${y(p[t]).toFixed(1)}`).join("")}" fill="none" stroke="${color(i)}" stroke-width="4" stroke-linejoin="round"/>`).join("")
      + (W > 560 ? ends.map((e) => `<text x="${x(upto) + 10}" y="${e.y + 5}" style="font:${LABEL.replace(/"/g, "'")}" fill="${color(e.i)}">${WAYS[question][e.i].short}</text>`).join("") : "")
      + `<text x="${L}" y="${H - 8}" font-size="14" fill="#c0c7e2">Start</text><text x="${W - R}" y="${H - 8}" text-anchor="end" font-size="14" fill="#c0c7e2">After 60 periods</text>`;
  }
  // The answer in one or two sentences, and the average of each way.
  function answer({ late, fog, links }) {
    if (question === "sure") {
      const phrase = (d) => (Runs.close(d) ? "makes no clear difference" : d.lead > 0 ? `adds ${d.lead.toFixed(1)} points` : `costs ${(-d.lead).toFixed(1)} points`);
      return `When the information is ${fog}, asking for a clear gain ${phrase(Runs.gap(late, 1, 0))}. Checking twice ${phrase(Runs.gap(late, 2, 0))}.`;
    }
    const v = Runs.verdict(late), said = v.order.map((w) => WAYS[question][w].said), top = v.top.map((w) => WAYS[question][w].said), n = top.length;
    const when = `When the information is ${fog}${question === "search" ? ` and the departments are ${links.toLowerCase()} connected` : ""}`;
    return n === 1 ? `${when}, first place goes to ${said[0]}, ${v.lead.toFixed(1)} points ahead of ${said[1]}.`
      : n === said.length ? `${when}, all ${{ 3: "three", 4: "four" }[n]} are too close to call.`
      : `${when}, the first places are too close to call: ${top.slice(0, -1).join(", ")} and ${top[n - 1]}.`;
  }
  const calm = matchMedia("(prefers-reduced-motion: reduce)");
  function draw(moving) {
    const now = shown(), id = ++drawn, t0 = performance.now();
    $("r-key").innerHTML = WAYS[question].map((w, i) => `<li><i style="background:${color(i)}"></i><span>${w.name}</span><b>${now ? Firm.late(now.path[i]).toFixed(1) : ""}</b></li>`).join("");
    $("r-say").textContent = now ? answer(now) : "";
    if (!moving || calm.matches) return chart();
    (function anim(t) { const q = Math.min(1, Math.max(0, (t - t0) / 1100)); if (id !== drawn) return; chart(q); if (q < 1) requestAnimationFrame(anim); })(t0);
  }
  // The simulation runs in workers beside the page, on all cores but one, and at most four.
  let workers = [];
  const stop = () => { workers.forEach((w) => { w.onmessage = w.onerror = null; w.terminate(); }); workers = []; };
  const ready = () => { $("r-go").removeAttribute("aria-disabled"); $("r-go").textContent = `Simulate ${companies()} companies`; };
  function run() {
    stop();
    const asked = question, { markets, firms, settings } = RUNS[asked], v = values[asked], seed = (Math.random() * 1e9) >>> 0;
    const count = Math.min(4, Math.max(1, (navigator.hardwareConcurrency || 2) - 1)), done = Array(count).fill(0), parts = [];
    const about = { fog: fogWord(v.fog).toLowerCase(), links: v.links === undefined ? "" : $("r-links-out").textContent };
    $("r-go").setAttribute("aria-disabled", true); $("r-go").textContent = `Simulating 0 of ${companies()}`;
    const failed = () => { stop(); ready(); $("r-say").textContent = "The simulation cannot run in this browser."; };
    try {
      workers = done.map((_, i) => {
        const w = new Worker("worker.js"); w.onerror = failed;
        w.onmessage = ({ data }) => {
          done[i] = data.done; $("r-go").textContent = `Simulating ${done.reduce((a, b) => a + b) * firms} of ${companies()}`;
          if (!data.result) return; parts[i] = data.result; if (parts.filter(Boolean).length < count) return;
          stop();
          const late = parts.flatMap((q) => q.late);
          results[asked] = parts[0].sum.map((g, r) => ({ ...about, late: late.map((m) => m[r]), path: g.map((a, k) => a.map((_, t) => parts.reduce((x, q) => x + q.sum[r][k][t], 0) / markets)) }));
          ready(); draw(true);
        };
        w.postMessage({ question: asked, p: settings(v), seed, from: Math.floor((markets * i) / count), to: Math.floor((markets * (i + 1)) / count), firms });
        return w;
      });
    } catch (e) { failed(); }
  }
  function ask(q) {
    question = q; stop(); ready(); sliders(); $("r-n").textContent = `${companies()} new companies`; $("r-rule").hidden = q === "sure";
    captions(); draw(false);
  }
  ask("sure");
  const loud = () => $("r-say").setAttribute("aria-live", "polite");
  for (const e of document.querySelectorAll("[name=question]")) e.addEventListener("change", () => { loud(); ask(e.value); if (!results[e.value]) run(); });
  for (const e of document.querySelectorAll("[name=rule]")) e.addEventListener("change", () => { loud(); rule = +e.value; captions(); draw(false); });
  // The button stays reachable for the keyboard while it works.
  $("r-go").addEventListener("click", () => { if ($("r-go").getAttribute("aria-disabled")) return; loud(); run(); });
  const runWatch = new ResizeObserver(() => chart()); runWatch.observe($("r-chart").parentElement);
  const near = new IntersectionObserver((e) => { if (e[0].isIntersecting) { near.disconnect(); if (!results.sure && !workers.length) run(); } }, { rootMargin: "800px" }); near.observe($("run"));
  document.fonts?.ready.then(() => { chart(); lines4(); });

  // ------------------------------------------------------------------------ profiles and predictions
  // What was measured, and what it sets in the model.
  const PARTS = [["Electricity supply", "how foggy the information is"], ["Credit and bank accounts", "how few options a company can study"], ["Internet, phones and websites", "how little the AI can learn from"],
    ["Corruption, bribery and weak rules", "how costly a change is"], ["Political instability and weak government", "how often conditions change"]];
  $("prof").innerHTML = PARTS.map(([n, sets]) => `<div><span>${n}<b></b></span><small>In the model: ${sets}</small><p><i></i></p></div>`).join("");
  $("chips").innerHTML = DATA.countries.map((c, i) => `<button type="button" data-i="${i}">${c[0]}</button>`).join("");
  const profile = (i) => {
    [...$("chips").children].forEach((b, j) => b.setAttribute("aria-pressed", i === j));
    DATA.countries[i].slice(1).forEach((v, j) => { const d = $("prof").children[j]; d.querySelector("i").style.width = 100 * v + "%"; d.querySelector("b").textContent = Math.round(100 * v); });
  };
  $("chips").addEventListener("click", (e) => { if (e.target.dataset.i) profile(+e.target.dataset.i); }); profile(0);
  $("marks").innerHTML = "<i></i>".repeat(DATA.held) + '<i class="no"></i>'.repeat(DATA.failed);
}
