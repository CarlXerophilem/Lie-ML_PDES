(() => {
  "use strict";
  const M = window.SVEDemo;
  const $ = (id) => document.getElementById(id);
  const num = (id) => Number($(id).value);
  const fmt = (x, decimals = 2) => (Math.abs(x) < 0.5 * 10 ** -decimals ? 0 : x).toFixed(decimals).replace("-", "−");
  const val = (id, x, decimals) => { $(id + "-val").value = fmt(x, decimals); };
  const tabs = [...document.querySelectorAll('[role="tab"]')];
  const ns = "http://www.w3.org/2000/svg";
  let active = "crossing";
  let cached = null;
  let playback = null;

  function shape(parent, name, attributes = {}, content) {
    const child = document.createElementNS(ns, name);
    for (const [key, value] of Object.entries(attributes)) child.setAttribute(key, value);
    if (content !== undefined) child.textContent = content;
    parent.append(child);
    return child;
  }

  function chart(id, opts) {
    const el = $(id);
    const width = Math.max(250, Math.min(1000, el.clientWidth || 660));
    const height = opts.height || 282;
    const box = { x: 52, y: 13, w: width - 66, h: height - 58 };
    const x = (r) => box.x + box.w * (r - opts.xMin) / (opts.xMax - opts.xMin);
    const y = (h) => box.y + box.h * (opts.yMax - h) / (opts.yMax - opts.yMin);
    const svg = document.createElementNS(ns, "svg");
    el.replaceChildren(svg);
    svg.setAttribute("viewBox", [0, 0, width, height].join(" "));
    svg.setAttribute("role", "img");
    svg.setAttribute("aria-label", opts.label);
    const defs = shape(svg, "defs");
    shape(shape(defs, "clipPath", { id: id + "-clip" }), "rect", { x: box.x, y: box.y, width: box.w, height: box.h });
    shape(svg, "rect", { x: box.x, y: box.y, width: box.w, height: box.h, fill: "#f8fbfa" });
    const line = (parent, x1, y1, x2, y2, cls) => shape(parent, "line", { x1, y1, x2, y2, class: cls });
    for (const v of opts.yTicks) {
      line(svg, box.x, y(v), box.x + box.w, y(v), "chart-grid");
      shape(svg, "text", { x: box.x - 8, y: y(v) + 4, "text-anchor": "end" }, fmt(v, opts.yDecimals));
    }
    for (const t of opts.xTicks) {
      line(svg, x(t), box.y, x(t), box.y + box.h, "chart-grid");
      shape(svg, "text", { x: x(t), y: box.y + box.h + 18, "text-anchor": "middle" }, fmt(t, opts.xDecimals));
    }
    shape(svg, "text", { x: box.x + box.w / 2, y: height - 4, "text-anchor": "middle" }, opts.xLabel);
    shape(svg, "rect", { x: box.x, y: box.y, width: box.w, height: box.h, class: "chart-edge" });
    const plot = shape(svg, "g", { "clip-path": "url(#" + id + "-clip)" });
    const coordinates = (points) => points.map(([r, h]) => x(r).toFixed(2) + "," + y(h).toFixed(2)).join(" ");
    return {
      svg, plot, defs, x, y, box, coordinates,
      poly: (points, cls) => points.length > 1 && shape(plot, "polyline", { points: coordinates(points), class: cls }),
      vline: (v) => line(plot, x(v), box.y, x(v), box.y + box.h, "chart-guide"),
      hline: (v) => line(plot, box.x, y(v), box.x + box.w, y(v), "chart-guide"),
      dot: (r, h, fill) => shape(plot, "circle", { cx: x(r), cy: y(h), r: 4, fill, stroke: "#fff", "stroke-width": 1.2 })
    };
  }

  function renderAnnular() {
    const m = num("am"), k = num("ak"), delta = num("ad"), metric = $("metric").value;
    val("am", m, 2); val("ak", k, 1); val("ad", delta, 2);
    const key = [m, k, delta].join();
    if (cached?.key !== key) {
      const a = M.anchor(m, k, delta);
      cached = { key, a, curves: a.branches.map((b) => M.continueLocal(a, b)) };
    }
    const { a, curves } = cached;
    const title = { H: "Depth across the critical radius", Fr: "Radial Froude number", Z: "Bed elevation at time zero" }[metric];
    $("annular-title").textContent = title;
    const reference = [];
    for (let i = 0; i <= 60; i++) {
      const r = 1 - M.LOCAL_RADIUS + 2 * M.LOCAL_RADIUS * i / 60;
      if (metric !== "Z") reference.push([r, metric === "H" ? r ** (-2 / 3) : 1]);
    }
    const points = curves.map((b) => b.points.map((p) => [p.r, p[metric]]));
    const base = metric === "Z" ? 0 : 1;
    const values = [base - 0.015, base + 0.015, ...reference.map((p) => p[1]), ...points.flat().map((p) => p[1])];
    const lo = Math.min(...values), hi = Math.max(...values);
    const span = hi - lo;
    const scale = 10 ** Math.floor(Math.log10(span / 4));
    const step = ([1, 2, 5, 10].find((n) => n * scale >= span / 4) || 10) * scale;
    const lowIndex = Math.floor((lo - 0.05 * span) / step), highIndex = Math.ceil((hi + 0.05 * span) / step);
    const plot = chart("annular-graph", {
      xMin: .97, xMax: 1.03, yMin: lowIndex * step, yMax: highIndex * step,
      xTicks: [.97, .985, 1, 1.015, 1.03], xDecimals: 3,
      yTicks: Array.from({ length: highIndex - lowIndex + 1 }, (_, i) => (lowIndex + i) * step),
      yDecimals: Math.max(2, -Math.floor(Math.log10(step) + 1e-12)),
      xLabel: "Radius r", label: title + (curves.length ? ". Two local profiles through r = 1." : ". No saddle profiles plotted.")
    });
    plot.vline(1);
    if (reference.length) plot.poly(reference, "chart-guide");
    points.forEach((line, i) => plot.poly(line, "line-" + curves[i].key));
    plot.dot(1, base, "#a74425");
    const legend = [];
    if (points.length) legend.push('<span><i class="plus"></i> H₊ branch</span>', '<span><i class="minus"></i> H₋ branch</span>');
    if (metric !== "Z") legend.push('<span><i class="guide"></i> ' + (metric === "H" ? "Critical depth (Frᵣ = 1)" : "Frᵣ = 1") + "</span>");
    if (metric === "Z") legend.push('<span><i class="guide"></i> Anchor Z(1) = 0</span>');
    $("annular-legend").innerHTML = legend.join("");
    const stops = curves.flatMap((b) => b.stops.map((s) => (b.key === "plus" ? "H₊ " : "H₋ ") + s));
    const status = delta <= 0
      ? (delta === 0 ? "Threshold: det J* = 0." : "Non-saddle: det J* > 0.") + " The theorem makes no crossing claim here; no branches are plotted."
      : (stops.length ? "Saddle; numerical continuation stopped on: " + stops.join(" ") : "Saddle: det J* < 0. Two analytic crossings are guaranteed locally; the curves are numerical samples.");
    $("annular-state").textContent = status;
    $("annular-state").dataset.tone = delta <= 0 || stops.length ? "warn" : "ok";
    $("det").textContent = fmt(a.det, 3);
    $("gamma").textContent = fmt(a.gamma, 3);
    $("plus-slope").textContent = curves.length ? fmt(curves[0].slope, 3) : "—";
    $("minus-slope").textContent = curves.length ? fmt(curves[1].slope, 3) : "—";
    document.querySelectorAll("[data-delta]").forEach((el) => el.setAttribute("aria-pressed",
      String(Number(el.dataset.delta) === delta && m === 2.5 && k === 6)));
  }

  function renderDrift() {
    const m = num("dm"), a = num("da"), t = num("dt");
    val("dm", m, 1); val("da", a, 2); val("dt", t, 2);
    const xMin = -1, xMax = 1, boundary = a === 0 ? Infinity : 1 / a;
    const restricted = Math.abs(a) >= 1;
    const left = restricted && a < 0 ? boundary + 1e-5 : xMin;
    const right = restricted && a > 0 ? boundary - 1e-5 : xMax;
    const rows = Array.from({ length: 161 }, (_, i) => {
      const x = left + (right - left) * i / 160;
      return { x, ...M.drift(m, a, t, x) };
    });
    const plot = chart("drift-graph", {
      xMin, xMax, yMin: -5, yMax: 5, xTicks: [-1, -.5, 0, .5, 1], xDecimals: 1,
      yTicks: [-4, -2, 0, 2, 4], yDecimals: 0, xLabel: "Downstream position x",
      label: "Water surface and mobile bed, time " + fmt(t) + (restricted ? ". Hatched region outside positive chart." : ".")
    });
    if (restricted) {
      const pat = shape(plot.defs, "pattern", { id: "invalid", width: 7, height: 7, patternUnits: "userSpaceOnUse", patternTransform: "rotate(45)" });
      shape(pat, "rect", { width: 7, height: 7, fill: "#f9efe7" });
      shape(pat, "path", { d: "M0 0v7", stroke: "#c39d8d", "stroke-width": 2 });
      const l = a < 0 ? xMin : boundary, r = a < 0 ? boundary : xMax;
      shape(plot.plot, "rect", { x: plot.x(l), y: plot.box.y, width: plot.x(r) - plot.x(l), height: plot.box.h, fill: "url(#invalid)" });
      plot.vline(boundary);
    }
    const surface = rows.map((v) => [v.x, v.surface]);
    const bed = rows.map((v) => [v.x, v.B]);
    shape(plot.plot, "polygon", { points: plot.coordinates([...surface, ...bed.slice().reverse()]), fill: "#a8dfd5", opacity: .62 });
    plot.poly(surface, "line-plus");
    plot.poly(bed, "line-minus");
    $("drift-state").textContent = restricted
      ? "Valid only for x " + (a > 0 ? "< " : "> ") + fmt(boundary, 3) + ". Profile segments beyond the elevation scale are clipped."
      : "Positive branch throughout the plotted interval." + (rows.some((v) => v.B < -5 || v.surface > 5) ? " Elevation is clipped at the plot edge." : "");
    $("drift-state").dataset.tone = restricted ? "warn" : "ok";
    $("shift").textContent = fmt(a * t);
    $("qx").textContent = fmt(-a);
  }

  function renderSym() {
    const m = num("sm"), eps = num("se");
    val("sm", m, 2); val("se", eps, 2);
    const [e, compatible, printed] = M.symmetry(m);
    const models = [
      ["E₁", "Eulerian", e], ["M", "Compatible material", compatible], ["P", "Printed scalar", printed]
    ];
    $("ranks").innerHTML = models.map(([code, name, dim]) =>
      '<div class="rank" data-jump="' + (dim === 5) + '"><span>' + code + '</span><strong>' + dim +
      '</strong><small>' + name + '</small></div>').join("");
    const cubic = m === 3;
    $("sym-caption").textContent = cubic
      ? "The cubic material scaling sends (t, s) to (eᵋt, e⁻²ᵋs). Move the dot: st² stays equal to 1, so one variable labels each orbit."
      : (m === 1 ? "Only P gains the shear φ → φ + εt. It leaves the (t, s) plane fixed. " : "No extra generator at this exponent. ")
        + "The plot shows common scaling (t, s) → (eᵋt, eᵋs), with invariant s/t = 1.";
    const plot = chart("sym-graph", {
      xMin: .55, xMax: 1.8, yMin: 0, yMax: 3.25, xTicks: [.6, 1, 1.4, 1.8], xDecimals: 1,
      yTicks: [0, 1, 2, 3], yDecimals: 0, height: 225, xLabel: "Time t · vertical: mass s",
      label: cubic ? "Cubic material symmetry orbits in positive t and s." : "Common scaling orbits in positive t and s."
    });
    const orbit = (z, at) => cubic ? z / at ** 2 : z * at;
    for (const z of [.55, 1.6, 1]) {
      const pts = Array.from({ length: 100 }, (_, i) => {
        const at = .55 + i * 1.25 / 99;
        return [at, orbit(z, at)];
      });
      plot.poly(pts, z === 1 ? "line-orbit" : "line-ghost");
    }
    const at = Math.exp(eps);
    plot.dot(at, orbit(1, at), "#a74425");
    document.querySelectorAll("[data-m]").forEach((el) => el.setAttribute("aria-pressed", String(Number(el.dataset.m) === m)));
  }

  const render = () => ({ crossing: renderAnnular, drift: renderDrift, strata: renderSym })[active]();

  function pause() {
    if (playback !== null) clearInterval(playback);
    playback = null;
    $("play").textContent = "Play time";
  }

  function select(tab, focus = false) {
    pause();
    active = tab.getAttribute("aria-controls");
    for (const button of tabs) {
      const selected = tab === button;
      button.setAttribute("aria-selected", selected);
      button.tabIndex = selected ? 0 : -1;
      $(button.getAttribute("aria-controls")).hidden = !selected;
    }
    if (focus) tab.focus();
    render();
  }

  for (const tab of tabs) {
    tab.addEventListener("click", () => select(tab));
    tab.addEventListener("keydown", (event) => {
      const idx = tabs.indexOf(tab);
      const next = { ArrowRight: (idx + 1) % tabs.length, ArrowLeft: (idx - 1 + tabs.length) % tabs.length, Home: 0, End: tabs.length - 1 }[event.key];
      if (next === undefined) return;
      event.preventDefault();
      select(tabs[next], true);
    });
  }
  ["am", "ak", "ad", "dm", "da", "dt", "sm", "se"].forEach((id) => $(id).addEventListener("input", () => {
    if (id === "dt") pause();
    render();
  }));
  $("metric").addEventListener("change", renderAnnular);
  document.querySelectorAll("[data-delta]").forEach((btn) => btn.addEventListener("click", () => {
    $("am").value = 2.5; $("ak").value = 6; $("ad").value = btn.dataset.delta;
    renderAnnular();
  }));
  document.querySelectorAll("[data-m]").forEach((btn) => btn.addEventListener("click", () => {
    $("sm").value = btn.dataset.m;
    renderSym();
  }));
  $("play").addEventListener("click", () => {
    if (playback !== null) { pause(); return; }
    if (num("dt") >= 2) $("dt").value = 0;
    renderDrift();
    $("play").textContent = "Pause time";
    playback = setInterval(() => {
      $("dt").value = Math.min(2, num("dt") + .05);
      renderDrift();
      if (num("dt") >= 2) pause();
    }, 60);
  });
  $("reset-time").addEventListener("click", () => { pause(); $("dt").value = 0; renderDrift(); });
  document.addEventListener("visibilitychange", () => { if (document.hidden) pause(); });
  let frame = 0;
  window.addEventListener("resize", () => {
    cancelAnimationFrame(frame);
    frame = requestAnimationFrame(render);
  });
  render();
})();
