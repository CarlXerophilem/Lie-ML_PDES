(() => {
  "use strict";
  const W = globalThis.SVEWorkflow;
  const $ = (id) => document.getElementById(id);
  const ns = "http://www.w3.org/2000/svg";
  const sample = [2.35, 5.3, 2.25];
  let origin = null, forwardResult = null, inverseResult = null, inverseTicket = 0;
  const tabs = [...document.querySelectorAll('[role="tab"]')];
  const n = (id) => $(id).valueAsNumber;
  const dec = (v, digits = 4) => v.toFixed(digits);
  const sci = (v) => Number.isFinite(v) ? v.toExponential(2) : "—";
  const tuple = (v) => v.map((a) => dec(a)).join(", ");

  function node(parent, name, attrs, content) {
    const el = document.createElementNS(ns, name);
    for (const [k, v] of Object.entries(attrs)) el.setAttribute(k, v);
    if (content !== undefined) el.textContent = content;
    parent.append(el);
    return el;
  }

  function status(id, msg, warn = false) {
    $(id).textContent = msg;
    $(id).dataset.tone = warn ? "warn" : "ok";
  }

  function metricRows(container, rows) {
    $(container).replaceChildren(...rows.map(([label, text]) => {
      const box = document.createElement("div");
      const dt = document.createElement("dt"), dd = document.createElement("dd");
      dt.textContent = label; dd.textContent = text;
      box.append(dt, dd);
      return box;
    }));
  }

  function graph(id, key, primary, comparison, train = [], hold = []) {
    const target = $(id), width = Math.max(240, Math.min(920, target.clientWidth || 640)), height = 280;
    const left = 49, right = width - 15, top = 14, bottom = height - 42;
    const data = [...primary, ...comparison, ...train, ...hold];
    const lo = Math.min(...data.map((p) => p[key])), hi = Math.max(...data.map((p) => p[key]));
    const pad = Math.max((hi - lo) * .08, .02);
    const y0 = lo - pad, y1 = hi + pad;
    const x = (r) => left + (right - left) * (r - W.RMIN) / (W.RMAX - W.RMIN);
    const y = (v) => bottom - (bottom - top) * (v - y0) / (y1 - y0);
    target.replaceChildren();
    const svg = node(target, "svg", { viewBox: [0, 0, width, height].join(" "), role: "img",
      "aria-label": (key === "H" ? "Water depth" : "Bed elevation") + " over radius, with model curves and any measured gauges." });
    node(svg, "rect", { x: left, y: top, width: right - left, height: bottom - top, fill: "#f8fbfa" });
    const line = (x1, y1, x2, y2, cls) => node(svg, "line", { x1, y1, x2, y2, class: cls });
    for (const r of [.85, 1, 1.4, 1.7, 2]) {
      line(x(r), top, x(r), bottom, r === 1 ? "chart-guide" : "chart-grid");
      node(svg, "text", { x: x(r), y: bottom + 17, "text-anchor": "middle" }, dec(r, 2));
    }
    for (let i = 0; i <= 4; i++) {
      const h = y0 + (y1 - y0) * i / 4;
      line(left, y(h), right, y(h), "chart-grid");
      const label = Math.abs(h) >= 100 ? h.toExponential(0) : dec(h, 2);
      node(svg, "text", { x: left - 6, y: y(h) + 4, "text-anchor": "end" }, label);
    }
    node(svg, "text", { x: (left + right) / 2, y: height - 4, "text-anchor": "middle" }, "Radius r");
    function poly(pts, name) {
      if (pts.length) node(svg, "polyline", { class: name, points: pts.map((p) => x(p.r) + "," + y(p[key])).join(" ") });
    }
    poly(primary, "line-plus");
    poly(comparison, "line-minus");
    for (const [pts, fg, bg] of [[train, "#0c5261", "#0c5261"], [hold, "#a74425", "#fff"]])
      for (const pt of pts) node(svg, "circle", { cx: x(pt.r), cy: y(pt[key]), r: 3.6, stroke: fg, fill: bg, "stroke-width": 1.5 });
  }

  function drawForward() {
    if (!forwardResult || $("fwd").hidden) return;
    const r = forwardResult;
    graph("forward-chart", $("forward-field").value, r.reference, r.lnn);
    $("forward-legend").innerHTML = '<span><i class="plus"></i> Classical RK4</span>' +
      (r.lnn.length ? '<span><i class="minus"></i> Frozen LNN-PINN</span>' : '');
    metricRows("forward-metrics", [
      ["Max LNN–RK4 depth difference", sci(r.mismatch?.H)],
      ["Max LNN–RK4 bed difference", sci(r.mismatch?.Z)],
      ["Max LNN radial momentum defect", sci(r.maxRadial)],
      ["Max LNN divided defect (off anchor)", sci(r.maxDivided)],
      ["RK4 step refinement · max H / Z", sci(r.coarseCheck.H) + " / " + sci(r.coarseCheck.Z)]
    ]);
    status("forward-status", r.warning ? r.warning + " Only the RK4 curve is shown."
      : "Frozen checkpoint evaluated at (m, k, δ) = (" + tuple(r.nu) + "). Defects and differences are sampled diagnostics.", Boolean(r.warning));
  }

  function pdeText(eq) {
    return [
      "hₜ + div(h w) = 0",
      "wₜ + (w · ∇)w + ∇(h + B) = 0",
      "Bₜ + div(Q) = 0",
      "Q = |w|^(m − 1) (K w − ∇B)",
      "",
      "m = " + dec(eq.m) + ", K = k = " + dec(eq.K) + ", δ = " + dec(eq.delta),
      "g = G = C₁ = C₂ = 1, f = 0",
      "c = " + dec(eq.c) + ", C₃ = " + dec(eq.C3),
      "Δc H′ = N, Z′ = PZ;  h = H(r), B = Z(r) + ct"
    ].join("\n");
  }

  function drawInverse() {
    if (!inverseResult || $("inv").hidden) return;
    const { fit: r, warm, source } = inverseResult;
    graph("inverse-chart", $("inverse-field").value, r.forward.reference, warm, r.train, r.held);
    $("inverse-legend").innerHTML = '<span><i class="plus"></i> Refined RK4 fit</span>' +
      (warm.length ? '<span><i class="minus"></i> LNN warm start</span>' : '') +
      '<span><i class="gauge"></i> Fit gauges</span><span><i class="held"></i> Held-out gauges</span>';
    const msg = {
      supported: "Supported within the chosen family: held-out and fit gauges passed the declared screen. This is not a unique PDE discovery claim.",
      weak: "Fits within the stated tolerance, but the inverse is weakly constrained. Treat these coefficients as one candidate, not a unique recovery.",
      rejected: "Not supported by the current gates. The best attempted profile is shown for diagnosis; no PDE candidate is emitted."
    };
    status("inverse-status", [msg[r.status], ...r.errors, ...r.cautions].join(" "), r.status !== "supported");
    const metrics = [
      ["LNN warm start (m, k, δ)", r.lnn ? tuple(r.lnn.nu) : "Unavailable"],
      ["Best RK4 fit (m, k, δ)", tuple(r.refined.nu)],
      ["Refinement start used", r.refined.start],
      ["Fit normalized RMSE · H / Z", sci(r.trainScore.H) + " / " + sci(r.trainScore.Z)],
      ["Held-out normalized RMSE · H / Z", sci(r.heldScore.H) + " / " + sci(r.heldScore.Z)],
      ["RMSE limit per field", sci(r.tolerance)],
      ["Fit / held-out gauges", r.train.length + " / " + r.held.length],
      ["Smallest normalized sensitivity", sci(r.sensitivity.smallest)]
    ];
    if (source?.kind === "synthetic") metrics.push(["Synthetic truth (m, k, δ)", tuple(source.truth)]);
    metricRows("inverse-metrics", metrics);
    $("candidate").hidden = !r.equation;
    $("candidate-title").textContent = r.status === "weak" ? "Weakly constrained candidate" : "Calibrated PDE candidate";
    $("pde").textContent = r.equation ? pdeText(r.equation) : "";
  }

  function invalidate(msg) {
    inverseTicket++;
    inverseResult = null;
    $("fit-button").disabled = false;
    $("candidate").hidden = true;
    ["inverse-chart", "inverse-legend", "inverse-metrics"].forEach((id) => $(id).replaceChildren());
    status("inverse-status", msg);
  }

  function setTab(tab, focus = false) {
    for (const btn of tabs) {
      const on = btn === tab;
      btn.tabIndex = on ? 0 : -1;
      btn.setAttribute("aria-selected", on);
      $(btn.getAttribute("aria-controls")).hidden = !on;
    }
    if (focus) tab.focus();
    drawForward();
    drawInverse();
  }

  function runForward() {
    try {
      forwardResult = W.forward([n("wm"), n("wk"), n("wd")]);
      drawForward();
    } catch (err) {
      forwardResult = null;
      status("forward-status", err.message, true);
      ["forward-chart", "forward-legend", "forward-metrics"].forEach((id) => $(id).replaceChildren());
    }
  }

  function loadSynthetic() {
    try {
      $("gauges").value = W.synthetic(sample, n("noise"));
      $("csv-file").value = "";
      origin = { kind: "synthetic", truth: sample.slice(), noisePercent: n("noise"), seed: 8427 };
      $("input-source").textContent = "Synthetic RK4 gauges loaded (" + n("noise") + "% added noise).";
      invalidate("Synthetic gauges ready. Run the inverse fit to score the held-out set.");
    } catch (err) {
      invalidate("Synthetic input not loaded.");
      status("inverse-status", err.message, true);
    }
  }

  tabs.forEach((tab, i) => {
    tab.addEventListener("click", () => setTab(tab));
    tab.addEventListener("keydown", (e) => {
      const target = { Home: 0, End: 1, ArrowLeft: 1 - i, ArrowRight: 1 - i }[e.key];
      if (target === undefined) return;
      e.preventDefault();
      setTab(tabs[target], true);
    });
  });
  $("forward-form").addEventListener("submit", (e) => { e.preventDefault(); runForward(); });
  $("forward-form").addEventListener("input", () => {
    forwardResult = null;
    ["forward-chart", "forward-legend", "forward-metrics"].forEach((id) => $(id).replaceChildren());
    status("forward-status", "Inputs changed. Run the forward prediction to update the comparison.");
  });
  $("forward-field").addEventListener("change", drawForward);
  $("inverse-field").addEventListener("change", drawInverse);
  $("make-synthetic").addEventListener("click", loadSynthetic);
  $("gauges").addEventListener("input", () => {
    origin = null;
    $("csv-file").value = "";
    $("input-source").textContent = "User-entered gauge data.";
    invalidate("Gauge data changed. Run the inverse fit.");
  });
  $("noise").addEventListener("input", () => invalidate("Noise assumption changed; existing gauges were not regenerated."));
  $("csv-file").addEventListener("change", async () => {
    const f = $("csv-file").files[0];
    if (!f) return;
    invalidate("Reading the selected CSV file…");
    const ticket = inverseTicket;
    try {
      if (f.size > 64000) throw new Error("CSV exceeds 64,000 bytes.");
      const contents = await f.text();
      if (ticket !== inverseTicket) return;
      W.parseCSV(contents);
      $("gauges").value = contents;
      origin = { kind: "uploaded" };
      $("input-source").textContent = "Loaded " + f.name + ".";
      status("inverse-status", "CSV ready. Run the inverse fit.");
    } catch (err) {
      if (ticket === inverseTicket) status("inverse-status", err.message + " Previous CSV, if any, was retained.", true);
    }
  });
  $("inverse-form").addEventListener("submit", (e) => {
    e.preventDefault();
    const csv = $("gauges").value, noise = n("noise"), source = origin;
    invalidate("Running the frozen LNN warm start, classical refinement, and held-out check…");
    const ticket = inverseTicket;
    $("fit-button").disabled = true;
    requestAnimationFrame(() => setTimeout(() => {
      if (ticket !== inverseTicket) return;
      try {
        const fit = W.backward(csv, noise);
        let warm = [];
        if (fit.lnn) {
          try { warm = W.predict(fit.lnn.nu, fit.forward.reference.map((p) => p.r)); }
          catch { /* Its fit-grid result is retained; the full chart did not pass. */ }
        }
        inverseResult = { fit, warm, source };
        drawInverse();
      } catch (err) {
        status("inverse-status", err.message, true);
      } finally {
        $("fit-button").disabled = false;
      }
    }, 0));
  });
  $("save-candidate").addEventListener("click", () => {
    if (!inverseResult?.fit.equation) return;
    const { fit: r, source } = inverseResult;
    const report = {
      format: "sve-annular-candidate/v1", status: r.status, equation: r.equation, origin: source || { kind: "pasted" },
      gaugeSplit: { rule: "sort by radius; hold out index i % 5 = 1 (zero-based)", fit: r.train.length, heldOut: r.held.length },
      noiseFraction: r.sigma, fieldScales: { H: r.scale[0], Z: r.scale[1] },
      lnnWarmStart: r.lnn?.nu || null, refinementStart: r.refined.start,
      normalizedRMSE: { fit: r.trainScore, heldOut: r.heldScore, limitPerField: r.tolerance },
      localSensitivity: r.sensitivity, rk4StepCheck: r.forward.coarseCheck, cautions: r.cautions,
      neuralCheckpoint: { path: r.source, sha256: r.sourceSHA256 }
    };
    const link = document.createElement("a");
    link.href = URL.createObjectURL(new Blob([JSON.stringify(report, null, 2) + "\n"], { type: "application/json" }));
    link.download = "annular-pde-candidate.json";
    link.click();
    setTimeout(() => URL.revokeObjectURL(link.href), 1000);
  });
  $("use-candidate").addEventListener("click", () => {
    if (!inverseResult?.fit.equation) return;
    ["wm", "wk", "wd"].forEach((id, i) => { $(id).value = inverseResult.fit.refined.nu[i]; });
    setTab($("fwd-tab"), true);
    runForward();
  });
  let frame = 0;
  window.addEventListener("resize", () => {
    cancelAnimationFrame(frame);
    frame = requestAnimationFrame(() => { drawForward(); drawInverse(); });
  });

  function renderLedger() {
    const sel = $("ledger-regime"), notice = $("ledger-gate-notice"), btn = $("export-parent-ledger");
    if (!sel || !notice || !btn || !W.evaluateEvidenceLedger) return;
    const ledger = W.evaluateEvidenceLedger(sel.value);
    notice.textContent = ledger.gateReason;
    notice.dataset.tone = ledger.canExportParentPde ? "ok" : "warn";
    btn.disabled = !ledger.canExportParentPde;
    metricRows("ledger-columns", Object.entries(ledger.columns));
  }
  if ($("ledger-regime")) {
    $("ledger-regime").addEventListener("change", renderLedger);
    $("export-parent-ledger")?.addEventListener("click", () => {
      const sel = $("ledger-regime");
      const ledger = W.evaluateEvidenceLedger(sel.value);
      if (!ledger.canExportParentPde) return;
      $("ledger-gate-notice").textContent = "Parent PDE closure status verified and ready for local inspection.";
    });
    renderLedger();
  }

  function clearSessionBuffers() {
    forwardResult = null;
    inverseResult = null;
    origin = null;
    if ($("pde")) $("pde").textContent = "";
    try { sessionStorage.clear(); } catch {}
  }
  window.addEventListener("pagehide", clearSessionBuffers);
  window.addEventListener("beforeunload", clearSessionBuffers);

  loadSynthetic();
  runForward();
})();
