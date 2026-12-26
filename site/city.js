// The 3D city: one real landscape of the model. Its 4,096 configurations are laid
// out on a 64 x 64 grid in Gray code, so towers side by side differ in one
// decision. Height is true performance (stretched, order unchanged).
{
  const G = 64, H = 17, SHOWN = 6, FIRMS = 200, CELL = 1;
  const canvas = document.getElementById("city"), tag = document.getElementById("tag-best");
  const still = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const gray = (n) => n ^ (n >> 1);
  const cellOf = new Int32Array(Firm.SIZE), configOf = new Int32Array(Firm.SIZE);
  for (let r = 0; r < G; r++) for (let c = 0; c < G; c++) {
    const cfg = gray(r) | (gray(c) << 6);
    cellOf[cfg] = r * G + c; configOf[r * G + c] = cfg;
  }
  const rand = Firm.rng(7), p = { sigma: 0.1, options: 4, r: 0, m: 1 };
  let land = Firm.landscape(3, rand);
  const starts = Array.from({ length: FIRMS }, () => rand.int(Firm.SIZE));
  const at = { any: starts.slice(), clear: starts.slice() }, recent = { any: [], clear: [] };

  function period() {
    const order = [...Array(12).keys()], z = new Float64Array(12);
    const sum = { any: 0, clear: 0 };
    for (let f = 0; f < FIRMS; f++) {
      rand.shuffle(order);
      for (let i = 0; i < 12; i++) z[i] = rand.normal();
      for (const g of ["any", "clear"]) {
        at[g][f] = Firm.step(land, at[g][f], g, p, order, z, 0);
        sum[g] += land.f[at[g][f]] / land.max;
      }
    }
    for (const g of ["any", "clear"]) { recent[g].push((100 * sum[g]) / FIRMS); if (recent[g].length > 10) recent[g].shift(); }
  }
  function scores() {
    for (const g of ["any", "clear"])
      document.getElementById("s-" + g).textContent = Math.round(recent[g].reduce((a, b) => a + b, 0) / recent[g].length);
  }
  for (let t = 0; t < 40; t++) period();
  scores();

  const fogOut = document.getElementById("fog-out"), fog = document.getElementById("fog");
  // One scale for the whole website: the five groups of noise in the chart of finding 4.
  const FOG = ["Very clear", "Clear", "A bit foggy", "Foggy", "Very foggy"];
  const word = (v) => (v <= 4 ? FOG[0] : v <= 6 ? FOG[1] : v <= 8 ? FOG[2] : v <= 10 ? FOG[3] : FOG[4]);
  window.fogWord = word; window.FOG = FOG;
  let onFog = () => {};
  const setFog = () => { p.sigma = fog.value / 100; fogOut.textContent = word(+fog.value); onFog(); };
  fog.addEventListener("input", setFog); setFog();

  let morph = () => {};
  document.getElementById("market").addEventListener("click", () => {
    const four = rand.shuffle([...Array(12).keys()]).slice(0, 4);
    for (const i of four) Firm.shift(land, i, rand);
    recent.any.length = recent.clear.length = 0; period(); scores(); morph();
  });
  let paused = still;
  const pause = document.getElementById("pause");
  let wake = () => {};                // starts the drawing again when it has stopped
  const label = () => { pause.textContent = paused ? "Play" : "Pause"; };
  pause.addEventListener("click", () => { paused = !paused; label(); wake(); }); label();

  let gl = null;
  try { gl = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: false, powerPreference: "low-power" }); } catch (e) { gl = null; }
  if (!gl) {                         // no 3D on this device: the scores keep running
    tag.textContent = "This device cannot show the 3D city, but the scores below are live.";
    tag.style.cssText += "white-space:normal;padding:24px;position:static;display:block";
    canvas.style.display = "none";
    setInterval(() => { if (!paused && !document.hidden) { period(); scores(); } }, 900);
  } else start();

  function start() {
    const small = matchMedia("(max-width: 860px)").matches;     // less detail on a phone
    gl.setPixelRatio(Math.min(devicePixelRatio || 1, small ? 1.5 : 2));
    gl.shadowMap.enabled = true; gl.shadowMap.type = THREE.PCFSoftShadowMap; gl.shadowMap.autoUpdate = false;
    const scene = new THREE.Scene(), cam = new THREE.PerspectiveCamera(32, 1, 1, 400);
    const sun = new THREE.DirectionalLight(0xffffff, 2), sky = new THREE.HemisphereLight(0xffffff, 0x2149c9, 1);
    sun.position.set(-40, 62, 26); sun.castShadow = true; sun.shadow.mapSize.setScalar(small ? 1024 : 2048);
    Object.assign(sun.shadow.camera, { left: -48, right: 48, top: 48, bottom: -48, near: 1, far: 160 }); sun.shadow.bias = -0.0006; sun.shadow.normalBias = 0.05;
    scene.add(sun, sky); scene.fog = new THREE.FogExp2(0x2149c9, 0.004);

    const box = new THREE.BoxGeometry(0.9 * CELL, 1, 0.9 * CELL); box.translate(0, 0.5, 0);
    const towers = new THREE.InstancedMesh(box, new THREE.MeshLambertMaterial(), Firm.SIZE);
    towers.castShadow = towers.receiveShadow = true; scene.add(towers);
    const now = new Float32Array(Firm.SIZE), goal = new Float32Array(Firm.SIZE), wait = new Float32Array(Firm.SIZE);
    const X = (cell) => ((cell % G) - (G - 1) / 2) * CELL, Z = (cell) => (Math.floor(cell / G) - (G - 1) / 2) * CELL;

    let ramp = [], glow = 0;
    const m = new THREE.Matrix4(), col = new THREE.Color();
    function paint() {
      for (let i = 0; i < Firm.SIZE; i++) {
        const h = now[i];
        m.makeScale(1, Math.max(0.15, h), 1); m.setPosition(X(i), 0, Z(i)); towers.setMatrixAt(i, m);
        const t = Math.min(1, h / H) * (ramp.length - 1), a = Math.min(ramp.length - 2, Math.floor(t));
        col.copy(ramp[a]).lerp(ramp[a + 1], t - a); towers.setColorAt(i, col);
      }
      towers.instanceMatrix.needsUpdate = true; towers.instanceColor.needsUpdate = true; gl.shadowMap.needsUpdate = true;
    }
    let t0 = 0, morphing = false;
    function target() {
      let lo = 1; for (let c = 0; c < Firm.SIZE; c++) lo = Math.min(lo, land.f[c]);
      for (let i = 0; i < Firm.SIZE; i++) {
        goal[i] = 0.4 + (H - 0.4) * Math.pow((land.f[configOf[i]] - lo) / (land.max - lo), 2.3);
        wait[i] = Math.hypot(X(i), Z(i)) * 0.018;
      }
      t0 = performance.now() / 1000; morphing = true;
      if (still) { now.set(goal); morphing = false; paint(); }
      wake();
    }
    morph = target;

    const ball = new THREE.SphereGeometry(0.95, 24, 16), pin = new THREE.CylinderGeometry(0.09, 0.09, 1, 6); pin.translate(0, 0.5, 0);
    const firms = [];
    for (const [g, c] of [["any", 0xff6a45], ["clear", 0xffd23f]]) {
      const mat = new THREE.MeshLambertMaterial({ color: c, emissive: c, emissiveIntensity: 0.45, fog: false }), thin = new THREE.MeshBasicMaterial({ color: c, fog: false });
      for (let k = 0; k < SHOWN; k++) {
        const b = new THREE.Mesh(ball, mat), s = new THREE.Mesh(pin, thin); scene.add(b, s);
        firms.push({ g, k: g === "any" ? k : k + 20, b, s, from: cellOf[at[g][g === "any" ? k : k + 20]], to: cellOf[at[g][g === "any" ? k : k + 20]], t: 1 });
      }
    }
    const beam = new THREE.Mesh(new THREE.CylinderGeometry(0.12, 0.12, 9, 8), new THREE.MeshBasicMaterial({ color: 0xffffff, fog: false })); scene.add(beam);

    function theme() {
      const set = document.documentElement.dataset.theme, dark = set ? set === "dark" : matchMedia("(prefers-color-scheme: dark)").matches;
      const back = dark ? 0x0a0e20 : 0x2149c9;
      scene.background = new THREE.Color(back); scene.fog.color.set(back);
      ramp = (dark ? [0x1f2d66, 0x3147a8, 0x5674f0, 0xa9bcff, 0xffffff] : [0x2f58da, 0x4d74ee, 0x86a4ff, 0xc6d4ff, 0xffffff]).map((c) => new THREE.Color(c));
      sun.intensity = dark ? 3.6 : 3.4; sky.intensity = dark ? 2.6 : 2.2; sky.groundColor.set(dark ? 0x0a0e20 : 0x2149c9); sun.color.set(dark ? 0xc9d4ff : 0xffffff);
      glow = dark; onFog(); if (!morphing) paint(); wake();
    }
    window.cityTheme = theme;
    matchMedia("(prefers-color-scheme: dark)").addEventListener("change", theme);
    onFog = () => { scene.fog.density = (0.0015 + Math.pow(p.sigma / 0.15, 1.5) * 0.0115) * (glow ? 0.8 : 1); wake(); };

    let turn = 0.72, spin = true, wide = true, W = 1, HH = 1;
    function size() {
      W = canvas.parentElement.clientWidth; HH = canvas.parentElement.clientHeight; wide = W > 860;
      gl.setSize(W, HH, false); cam.aspect = W / HH;
      if (wide) cam.setViewOffset(W, HH, -W * 0.235, -HH * 0.01, W, HH); else cam.clearViewOffset();
      cam.updateProjectionMatrix(); wake();
    }
    const sizeWatch = new ResizeObserver(size); sizeWatch.observe(canvas.parentElement);

    let hold = null;
    canvas.addEventListener("pointerdown", (e) => { hold = e.clientX; spin = false; wake(); canvas.setPointerCapture(e.pointerId); });
    canvas.addEventListener("pointermove", (e) => { if (hold !== null) { turn -= (e.clientX - hold) * 0.006; hold = e.clientX; wake(); } });
    for (const n of ["pointerup", "pointercancel"]) canvas.addEventListener(n, () => { hold = null; setTimeout(() => { if (hold === null) spin = true; }, 2500); });

    canvas.addEventListener("keydown", (e) => {
      const way = { ArrowLeft: 1, ArrowRight: -1 }[e.key];
      if (way) { turn += way * 0.12; e.preventDefault(); wake(); }
    });

    const v = new THREE.Vector3(), ease = (t) => (t < 0.5 ? 2 * t * t : 1 - Math.pow(-2 * t + 2, 2) / 2);
    // Drawing costs battery. It stops when the city is out of sight, when the
    // tab is hidden, and when nothing on it moves.
    let last = 0, tick = 0, visible = true, next = 0;
    const seen = new IntersectionObserver((e) => { visible = e[0].isIntersecting; wake(); }); seen.observe(canvas);
    document.addEventListener("visibilitychange", () => wake());
    wake = () => { if (!next && visible && !document.hidden) next = requestAnimationFrame(frame); };

    function frame(ms) {
      const t = ms / 1000, dt = Math.min(0.05, Math.max(0, t - last) || 0.016); last = t; next = 0;
      draw(t, dt); window.cityFrames = (window.cityFrames || 0) + 1;
      if (morphing || !paused || firms.some((f) => f.t < 1)) wake();
    }
    function draw(t, dt) {
      if (morphing) {
        let far = 0;
        for (let i = 0; i < Firm.SIZE; i++) {
          if (t - t0 > wait[i]) now[i] += (goal[i] - now[i]) * Math.min(1, dt * 5);
          far = Math.max(far, Math.abs(goal[i] - now[i]));
        }
        if (far < 0.02) { now.set(goal); morphing = false; }
        paint();
      }
      if (!paused) {
        tick += dt; if (spin && !still) turn += dt * 0.045;
        if (tick > 0.95) {
          tick = 0; period(); scores();
          for (const f of firms) { f.from = f.to; f.to = cellOf[at[f.g][f.k]]; f.t = f.from === f.to ? 1 : 0; }
        }
      }
      for (const f of firms) {
        f.t = Math.min(1, f.t + dt * 1.7);
        const e = ease(f.t), hop = Math.sin(Math.PI * f.t) * (3 + Math.hypot(X(f.from) - X(f.to), Z(f.from) - Z(f.to)) * 0.16);
        const y = now[f.from] + (now[f.to] - now[f.from]) * e + 3.4 + hop, x = X(f.from) + (X(f.to) - X(f.from)) * e, z = Z(f.from) + (Z(f.to) - Z(f.from)) * e;
        f.b.position.set(x, y, z); f.s.position.set(x, y - 3.4 - hop * 0.6, z); f.s.scale.y = Math.max(0.1, 3 + hop * 0.6); f.s.visible = f.t > 0.96;
      }
      const best = cellOf[land.best]; beam.position.set(X(best), now[best] + 4.5, Z(best));
      const dist = wide ? 122 : 132, hgt = wide ? 66 : 74;
      cam.position.set(Math.sin(turn) * dist * 0.8, hgt, Math.cos(turn) * dist * 0.8); cam.lookAt(0, wide ? 2 : 3, 0);
      gl.render(scene, cam);
      v.set(X(best), now[best] + 10, Z(best)).project(cam);
      const tx = ((v.x + 1) / 2) * W, ty = ((1 - v.y) / 2) * HH;
      tag.style.transform = `translate(${Math.min(W - 110, Math.max(8, tx - 46))}px,${ty - 14}px)`;
    }
    window.cityDraw = draw;            // used by the tests to step the scene
    theme(); onFog(); size(); target();
  }
}
