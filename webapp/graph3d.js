/* SciCalc 3D tab: plots a surface z = f(x, y).
   The Python engine calculates the heights (engine.call("sample3d", ...)); this file draws them on a 2D canvas with a
   painter's algorithm (no WebGL needed, so it works everywhere) and handles rotating (drag / arrow keys), zooming
   (wheel / pinch / + and -) and reading a point (click or tap). */
(function () {
  "use strict";

  const KEY = "scicalc.graph3d";
  const EXAMPLES = ["sin(sqrt(x^2+y^2))", "sin(x)*cos(y)", "x^2-y^2", "exp(-(x^2+y^2)/4)", "x*y/5", "cos(x)+sin(y)"];
  const STOPS = {
    dark: ["#2b4fa8", "#2aa6c9", "#7fe0b0", "#ffd24a", "#ff8a3d"],
    light: ["#2a5ba8", "#1c9ab8", "#43b581", "#e0a400", "#d9480f"]
  };
  const ZS = 0.7;                       // height of the box compared with its width (the box is -1..1 wide, -ZS..ZS tall)
  let api = null, root = null, built = false;
  let st = { expr: EXAMPLES[0], x0: -6, x1: 6, y0: -6, y1: 6, res: 41, angle: "rad", wire: false };
  let yaw = -0.75, pitch = 0.62, zoom = 1, spin = false;
  let data = null;                      // { n, zs, zlo, zhi } after outliers are cut off
  let ui = {}, canvas = null, ctx = null, W = 0, H = 0, dpr = 1, raf = 0, req = 0;
  let proj = null;                      // projected vertices of the last frame (for picking)
  let pick = null;
  const pointers = new Map();
  let drag = null, pinch = null, moved = false;

  function css(name) { return getComputedStyle(document.documentElement).getPropertyValue(name).trim(); }
  function dark() {
    const m = /^#([0-9a-f]{6})$/i.exec(css("--panel"));
    return m ? (parseInt(m[1].slice(0, 2), 16) * 0.3 + parseInt(m[1].slice(2, 4), 16) * 0.59 + parseInt(m[1].slice(4, 6), 16) * 0.11) < 128 : true;
  }
  function fmt(v) {
    if (!isFinite(v)) return String(v);
    if (Math.abs(v) < 1e-12) return "0";
    const a = Math.abs(v);
    if (a >= 1e6 || a < 1e-3) return v.toExponential(3).replace(/\.?0+e/, "e").replace("e+", "e");
    return String(parseFloat(v.toPrecision(5)));
  }
  function save() { api.store.set(KEY, JSON.stringify(st)); }
  function load() {
    try {
      const d = JSON.parse(api.store.get(KEY) || "null");
      if (d && typeof d === "object") {
        ["x0", "x1", "y0", "y1"].forEach(function (k) { if (isFinite(d[k])) st[k] = Number(d[k]); });
        if (typeof d.expr === "string" && d.expr) st.expr = d.expr.slice(0, 300);
        if ([21, 41, 61].indexOf(d.res) >= 0) st.res = d.res;
        if (d.angle === "deg" || d.angle === "rad") st.angle = d.angle;
        st.wire = d.wire === true;
      }
    } catch (e) { /* first visit */ }
  }

  /* ------------------------------------------------------------------ colours */
  function palette() {
    const stops = STOPS[dark() ? "dark" : "light"].map(function (h) { return [parseInt(h.slice(1, 3), 16), parseInt(h.slice(3, 5), 16), parseInt(h.slice(5, 7), 16)]; });
    const out = [];
    for (let i = 0; i < 256; i++) {
      const t = i / 255 * (stops.length - 1), k = Math.min(stops.length - 2, Math.floor(t)), f = t - k;
      out.push([0, 1, 2].map(function (c) { return stops[k][c] + (stops[k + 1][c] - stops[k][c]) * f; }));
    }
    return out;
  }

  /* ------------------------------------------------------------------ data */
  function prepare(r) {
    const zs = r.zs.slice();
    const good = zs.filter(function (z) { return z !== null; }).sort(function (a, b) { return a - b; });
    if (!good.length) return null;
    let lo = good[0], hi = good[good.length - 1];
    const q1 = good[Math.floor(good.length * 0.02)], q2 = good[Math.min(good.length - 1, Math.ceil(good.length * 0.98))];
    const span = q2 - q1;
    if (hi - lo > 8 * Math.max(span, 1e-9)) {           // a pole such as 1/(x*y): cut the spikes off so the rest stays visible
      lo = q1 - span * 0.25; hi = q2 + span * 0.25;
      for (let i = 0; i < zs.length; i++) if (zs[i] !== null && (zs[i] < lo || zs[i] > hi)) zs[i] = null;
    }
    if (hi - lo < 1e-12) { lo -= 1; hi += 1; }
    return { n: r.n, zs: zs, zlo: lo, zhi: hi };
  }
  function plot() {
    const mine = ++req;
    ui.err.textContent = "";
    api.engine.call("sample3d", st.expr, st.x0, st.x1, st.y0, st.y1, st.res, st.angle).then(function (r) {
      if (mine !== req) return;
      if (!r || !r.ok) { data = null; ui.err.textContent = (r && r.error) || "Could not plot that."; draw(); return; }
      data = prepare(r);
      pick = null;
      ui.err.textContent = r.error || "";
      ui.info.textContent = data ? "z from " + fmt(data.zlo) + " to " + fmt(data.zhi) : "";
      draw();
    });
  }

  /* ------------------------------------------------------------------ drawing */
  function resize() {
    const w = ui.wrap.clientWidth;
    if (!w) return;
    dpr = window.devicePixelRatio || 1;
    W = w; H = Math.round(Math.max(260, Math.min(w * 0.78, 560)));
    canvas.width = Math.round(W * dpr); canvas.height = Math.round(H * dpr);
    canvas.style.width = W + "px"; canvas.style.height = H + "px";
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  }
  function project(X, Y, Z, c) {
    const cy = Math.cos(yaw), sy = Math.sin(yaw), cp = Math.cos(pitch), sp = Math.sin(pitch);
    const x1 = X * cy - Y * sy, y1 = X * sy + Y * cy;
    const scale = Math.min(W, H) * 0.3 * zoom;
    c[0] = W / 2 + x1 * scale; c[1] = H / 2 + 6 - (Z * cp + y1 * sp) * scale; c[2] = y1 * cp - Z * sp;
    return c;
  }
  function draw() {
    if (!ctx || !W) return;
    const bg = css("--screen") || "#fff", ink = css("--ink") || "#000", line = css("--line") || "#888", muted = css("--muted") || "#666";
    ctx.fillStyle = bg; ctx.fillRect(0, 0, W, H);
    if (!data) {
      ctx.fillStyle = muted; ctx.font = "15px system-ui, sans-serif"; ctx.textAlign = "center";
      ctx.fillText(ui.err && ui.err.textContent ? "Nothing to draw" : "Type an expression and press Plot", W / 2, H / 2);
      proj = null;
      return;
    }
    const n = data.n, zs = data.zs, pal = palette(), c = [0, 0, 0];
    // box floor and vertical edges (behind the surface)
    const corners = [[-1, -1], [1, -1], [1, 1], [-1, 1]].map(function (p) { return { p: p, lo: project(p[0], p[1], -ZS, [0, 0, 0]), hi: project(p[0], p[1], ZS, [0, 0, 0]) }; });
    ctx.lineWidth = 1; ctx.strokeStyle = line; ctx.globalAlpha = 0.8;
    ctx.beginPath();
    corners.forEach(function (k, i) { ctx.lineTo(k.lo[0], k.lo[1]); if (i === 3) ctx.closePath(); });
    ctx.stroke();
    const far = corners.slice().sort(function (a, b) { return b.lo[2] - a.lo[2]; }).slice(0, 2);
    far.forEach(function (k) { ctx.beginPath(); ctx.moveTo(k.lo[0], k.lo[1]); ctx.lineTo(k.hi[0], k.hi[1]); ctx.stroke(); });
    ctx.globalAlpha = 1;

    // projected vertices
    const sx = new Float32Array(n * n), sy = new Float32Array(n * n), sd = new Float32Array(n * n), ok = new Uint8Array(n * n);
    const zspan = data.zhi - data.zlo;
    for (let j = 0; j < n; j++) {
      for (let i = 0; i < n; i++) {
        const k = j * n + i, z = zs[k];
        if (z === null) continue;
        project(-1 + 2 * i / (n - 1), -1 + 2 * j / (n - 1), ((z - data.zlo) / zspan * 2 - 1) * ZS, c);
        sx[k] = c[0]; sy[k] = c[1]; sd[k] = c[2]; ok[k] = 1;
      }
    }
    proj = { sx: sx, sy: sy, ok: ok, n: n };
    // quads, far to near
    const quads = [], depth = [];
    for (let j = 0; j < n - 1; j++) {
      for (let i = 0; i < n - 1; i++) {
        const a = j * n + i, b = a + 1, d = a + n, e = d + 1;
        if (ok[a] && ok[b] && ok[d] && ok[e]) { quads.push(a); depth[a] = sd[a] + sd[b] + sd[d] + sd[e]; }
      }
    }
    quads.sort(function (p, q) { return depth[q] - depth[p]; });
    ctx.lineJoin = "round";
    const edge = dark() ? "rgba(0,0,0,0.28)" : "rgba(0,0,0,0.22)";
    for (let m = 0; m < quads.length; m++) {
      const a = quads[m], b = a + 1, d = a + n, e = d + 1;
      const zavg = (zs[a] + zs[b] + zs[d] + zs[e]) / 4;
      const t = Math.max(0, Math.min(255, Math.round((zavg - data.zlo) / zspan * 255)));
      const col = pal[t];
      // shading: how squarely the little square faces the viewer
      const e1x = sx[b] - sx[a], e1y = sy[b] - sy[a], e1z = sd[b] - sd[a], e2x = sx[d] - sx[a], e2y = sy[d] - sy[a], e2z = sd[d] - sd[a];
      const nx = e1y * e2z - e1z * e2y, ny = e1z * e2x - e1x * e2z, nz = e1x * e2y - e1y * e2x;
      const len = Math.sqrt(nx * nx + ny * ny + nz * nz) || 1;
      const sh = 0.6 + 0.4 * Math.abs(nz) / len;
      ctx.beginPath();
      ctx.moveTo(sx[a], sy[a]); ctx.lineTo(sx[b], sy[b]); ctx.lineTo(sx[e], sy[e]); ctx.lineTo(sx[d], sy[d]); ctx.closePath();
      if (st.wire) {
        ctx.fillStyle = bg; ctx.fill();
        ctx.strokeStyle = "rgb(" + (col[0] | 0) + "," + (col[1] | 0) + "," + (col[2] | 0) + ")"; ctx.lineWidth = 1; ctx.stroke();
      } else {
        const rgb = "rgb(" + ((col[0] * sh) | 0) + "," + ((col[1] * sh) | 0) + "," + ((col[2] * sh) | 0) + ")";
        ctx.fillStyle = rgb; ctx.fill();
        ctx.strokeStyle = n > 45 ? rgb : edge; ctx.lineWidth = 0.6; ctx.stroke();
      }
    }
    // axis labels on the floor
    ctx.fillStyle = ink; ctx.font = "13px system-ui, sans-serif"; ctx.textAlign = "center";
    const front = corners.slice().sort(function (a, b) { return a.lo[2] - b.lo[2]; });
    const lab = function (p, q, text, ends) {
      const mx = (p[0] + q[0]) / 2, my = (p[1] + q[1]) / 2, dx = mx - W / 2, dy = my - H / 2, l = Math.hypot(dx, dy) || 1;
      ctx.fillStyle = ink; ctx.fillText(text, mx + dx / l * 18, my + dy / l * 18 + 4);
      ctx.fillStyle = muted; ctx.font = "11px system-ui, sans-serif";
      ctx.fillText(ends[0], p[0] + (p[0] - mx) / 6, p[1] + (p[1] - my) / 6 + 12); ctx.fillText(ends[1], q[0] + (q[0] - mx) / 6, q[1] + (q[1] - my) / 6 + 12);
      ctx.font = "13px system-ui, sans-serif";
    };
    const byKey = {};
    corners.forEach(function (k) { byKey[k.p.join(",")] = k; });
    const nearest = front[0].p;                                      // the corner nearest the viewer
    const ex = byKey[[-nearest[0], nearest[1]].join(",")], ey = byKey[[nearest[0], -nearest[1]].join(",")], ec = front[0];
    const xs = ec.p[0] < ex.p[0] ? [fmt(st.x1), fmt(st.x0)] : [fmt(st.x0), fmt(st.x1)];
    const ys = ec.p[1] < ey.p[1] ? [fmt(st.y1), fmt(st.y0)] : [fmt(st.y0), fmt(st.y1)];
    lab(ec.lo, ex.lo, "x", [ec.p[0] < 0 ? fmt(st.x0) : fmt(st.x1), ex.p[0] < 0 ? fmt(st.x0) : fmt(st.x1)]);
    lab(ec.lo, ey.lo, "y", [ec.p[1] < 0 ? fmt(st.y0) : fmt(st.y1), ey.p[1] < 0 ? fmt(st.y0) : fmt(st.y1)]);
    void xs; void ys;
    // picked point
    if (pick !== null && ok[pick]) {
      ctx.beginPath(); ctx.arc(sx[pick], sy[pick], 6, 0, 7); ctx.lineWidth = 2; ctx.strokeStyle = ink; ctx.stroke();
      ctx.beginPath(); ctx.arc(sx[pick], sy[pick], 3, 0, 7); ctx.fillStyle = css("--key-eq") || "#f2a100"; ctx.fill();
    }
  }
  function schedule() {
    if (raf) return;
    raf = requestAnimationFrame(function () { raf = 0; draw(); });
  }

  /* ------------------------------------------------------------------ interaction */
  function pickAt(px, py) {
    if (!proj || !data) return;
    let best = -1, bd = 18 * 18;
    for (let k = 0; k < proj.ok.length; k++) {
      if (!proj.ok[k]) continue;
      const dx = proj.sx[k] - px, dy = proj.sy[k] - py, d = dx * dx + dy * dy;
      if (d < bd) { bd = d; best = k; }
    }
    if (best < 0) { pick = null; ui.read.textContent = ""; draw(); return; }
    pick = best;
    const n = proj.n, i = best % n, j = Math.floor(best / n);
    ui.read.textContent = "x = " + fmt(st.x0 + (st.x1 - st.x0) * i / (n - 1)) + ", y = " + fmt(st.y0 + (st.y1 - st.y0) * j / (n - 1)) + ", z = " + fmt(data.zs[best]);
    draw();
  }
  function onDown(ev) {
    canvas.setPointerCapture(ev.pointerId);
    pointers.set(ev.pointerId, { x: ev.clientX, y: ev.clientY });
    moved = false;
    if (pointers.size === 1) drag = { x: ev.clientX, y: ev.clientY, yaw: yaw, pitch: pitch };
    else if (pointers.size === 2) {
      const p = Array.from(pointers.values());
      pinch = { d: Math.hypot(p[0].x - p[1].x, p[0].y - p[1].y), zoom: zoom };
      drag = null;
    }
  }
  function onMove(ev) {
    if (!pointers.has(ev.pointerId)) return;
    pointers.set(ev.pointerId, { x: ev.clientX, y: ev.clientY });
    if (pointers.size === 2 && pinch) {
      const p = Array.from(pointers.values());
      zoom = Math.max(0.3, Math.min(4, pinch.zoom * Math.hypot(p[0].x - p[1].x, p[0].y - p[1].y) / (pinch.d || 1)));
      moved = true; schedule();
    } else if (drag) {
      const dx = ev.clientX - drag.x, dy = ev.clientY - drag.y;
      if (Math.abs(dx) + Math.abs(dy) > 3) moved = true;
      yaw = drag.yaw + dx * 0.01;
      pitch = Math.max(0.02, Math.min(1.55, drag.pitch + dy * 0.01));
      schedule();
    }
  }
  function onUp(ev) {
    const was = pointers.size;
    pointers.delete(ev.pointerId);
    if (was === 1 && !moved) { const r = canvas.getBoundingClientRect(); pickAt(ev.clientX - r.left, ev.clientY - r.top); }
    pinch = null;
    if (pointers.size === 1) { const p = Array.from(pointers.values())[0]; drag = { x: p.x, y: p.y, yaw: yaw, pitch: pitch }; } else drag = null;
  }
  function onWheel(ev) {
    ev.preventDefault();
    zoom = Math.max(0.3, Math.min(4, zoom * Math.exp(-ev.deltaY * 0.0012)));
    schedule();
  }
  function onKey(ev) {
    const k = ev.key;
    if (k === "ArrowLeft") yaw -= 0.1; else if (k === "ArrowRight") yaw += 0.1;
    else if (k === "ArrowUp") pitch = Math.min(1.55, pitch + 0.08); else if (k === "ArrowDown") pitch = Math.max(0.02, pitch - 0.08);
    else if (k === "+" || k === "=") zoom = Math.min(4, zoom * 1.1); else if (k === "-") zoom = Math.max(0.3, zoom / 1.1);
    else return;
    ev.preventDefault(); schedule();
  }
  function resetView() { yaw = -0.75; pitch = 0.62; zoom = 1; pick = null; ui.read.textContent = ""; draw(); }
  function loop() {
    if (!spin) return;
    if (root.hidden) { spin = false; ui.spin.setAttribute("aria-pressed", "false"); return; }
    yaw += 0.008; draw();
    requestAnimationFrame(loop);
  }

  /* ------------------------------------------------------------------ screen */
  function numberField(label, key) {
    const input = api.el("input", { type: "number", step: "any", "aria-label": label, class: "g3-num" });
    input.value = String(st[key]);
    input.addEventListener("change", function () {
      const v = parseFloat(input.value);
      if (isFinite(v)) { st[key] = v; save(); plot(); } else input.value = String(st[key]);
    });
    ui[key] = input;
    return api.el("label", { class: "g3-field" }, [api.el("span", { text: label }), input]);
  }
  function segment(options, current, onPick) {
    const s = api.el("div", { class: "seg" });
    options.forEach(function (o) {
      s.appendChild(api.el("button", { type: "button", text: o[1], "data-v": String(o[0]), "aria-pressed": String(String(o[0]) === String(current)), onclick: function () {
        onPick(o[0]);
        s.querySelectorAll("button").forEach(function (b) { b.setAttribute("aria-pressed", String(b.dataset.v === String(o[0]))); });
      } }));
    });
    return s;
  }
  function build() {
    const el = api.el;
    root.textContent = "";
    ui.input = el("input", { type: "text", class: "learn-input", autocomplete: "off", autocapitalize: "off", spellcheck: "false", "aria-label": "z equals", placeholder: "z = f(x, y), such as sin(x)*cos(y)" });
    ui.input.value = st.expr;
    ui.input.addEventListener("keydown", function (e) { if (e.key === "Enter") go(); });
    const chips = el("div", { class: "g3-chips" });
    EXAMPLES.forEach(function (x) { chips.appendChild(el("button", { type: "button", class: "btn g3-chip", text: x, onclick: function () { ui.input.value = x; go(); } })); });
    ui.err = el("p", { class: "feedback bad", role: "alert" });
    ui.info = el("span", { class: "g3-info" });
    ui.read = el("span", { class: "g3-read", role: "status" });
    ui.wrap = el("div", { class: "g3-wrap" });
    canvas = el("canvas", { class: "gcanvas", tabindex: "0", role: "img", "aria-label": "3D surface. Drag to rotate, scroll or pinch to zoom, arrow keys also rotate." });
    ui.wrap.appendChild(canvas);
    ctx = canvas.getContext("2d");
    canvas.addEventListener("pointerdown", onDown); canvas.addEventListener("pointermove", onMove);
    canvas.addEventListener("pointerup", onUp); canvas.addEventListener("pointercancel", onUp);
    canvas.addEventListener("wheel", onWheel, { passive: false }); canvas.addEventListener("keydown", onKey);
    ui.spin = el("button", { type: "button", class: "btn", text: "Spin", "aria-pressed": "false", onclick: function () {
      spin = !spin; ui.spin.setAttribute("aria-pressed", String(spin)); if (spin) loop();
    } });
    if (window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches) ui.spin.hidden = true;
    root.appendChild(el("div", { class: "g3" }, [
      el("div", { class: "row" }, [ui.input, el("button", { type: "button", class: "btn primary", text: "Plot", onclick: go })]),
      chips, ui.err, ui.wrap,
      el("div", { class: "g3-bar" }, [ui.info, ui.read]),
      el("div", { class: "g3-ranges" }, [numberField("x from", "x0"), numberField("x to", "x1"), numberField("y from", "y0"), numberField("y to", "y1")]),
      el("div", { class: "g3-tools" }, [
        segment([["0", "Surface"], ["1", "Wireframe"]], st.wire ? "1" : "0", function (v) { st.wire = v === "1"; save(); draw(); }),
        segment([[21, "Low"], [41, "Medium"], [61, "High"]], st.res, function (v) { st.res = parseInt(v, 10); save(); plot(); }),
        segment([["rad", "Radians"], ["deg", "Degrees"]], st.angle, function (v) { st.angle = v; save(); plot(); }),
        el("button", { type: "button", class: "btn", text: "Reset view", onclick: resetView }), ui.spin
      ]),
      el("p", { class: "hint", text: "Drag to rotate, scroll or pinch to zoom, click a point to read its x, y and z. Colours show height." })
    ]));
    if (window.ResizeObserver) new ResizeObserver(function () { resize(); draw(); }).observe(ui.wrap);
    window.addEventListener("resize", function () { resize(); draw(); });
  }
  function go() {
    st.expr = ui.input.value.trim();
    if (!st.expr) { ui.err.textContent = "Type an expression such as sin(x)*cos(y)"; return; }
    save(); plot();
  }

  window.SciGraph3D = {
    init: function (opts) { api = opts; root = document.getElementById("tab-graph3d"); load(); },
    show: function () {
      if (!api) return;
      if (!built) { built = true; build(); resize(); plot(); } else { resize(); draw(); }
    },
    _state: function () { return { yaw: yaw, pitch: pitch, zoom: zoom, data: data, st: st, pick: pick, picked: ui.read ? ui.read.textContent : "" }; }
  };
}());
