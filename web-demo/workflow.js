/* Fixed-family inverse calibration, with an offline LNN-PINN warm start. */
((root) => {
  "use strict";
  const node = typeof module !== "undefined";
  const M = node ? require("./math.js") : root.SVEDemo;
  const weights = node ? require("./lnn-weights.js") : root.SVEWeights;
  const BOX = [[1.5, 3.5], [2, 10], [1, 3]];
  const RMIN = .85, RMAX = 2;
  const MAX_GAUGES = 200;
  const FIT_FLOOR = 5e-7;
  const STEP = .0125;
  const clamp = (x) => Math.max(0, Math.min(1, x));
  const rms = (a) => {
    const largest = Math.max(...a.map(Math.abs));
    if (!Number.isFinite(largest) || largest === 0) return largest;
    return largest * Math.sqrt(a.reduce((s, x) => s + (x / largest) ** 2, 0) / a.length);
  };
  const grid = (count) => Array.from({ length: count }, (_, i) => RMIN + (RMAX - RMIN) * i / (count - 1));
  const toPhysical = (x) => x.map((v, i) => BOX[i][0] + v * (BOX[i][1] - BOX[i][0]));
  const toUnit = (nu) => nu.map((v, i) => (v - BOX[i][0]) / (BOX[i][1] - BOX[i][0]));
  const gate = weights.d.map((d) => Math.tanh(d));

  function model(nu) {
    if (nu.length !== 3 || !nu.every((v, i) => Number.isFinite(v) && v >= BOX[i][0] && v <= BOX[i][1]))
      throw new RangeError("Use m ∈ [1.5,3.5], k ∈ [2,10], and δ ∈ [1,3].");
    return M.anchor(...nu);
  }

  function requireRadius(r) {
    if (!Number.isFinite(r) || r < RMIN || r > RMAX) throw new RangeError("Radius must be between 0.85 and 2.");
  }

  function network(a) {
    const { A, b, W, Theta } = weights;
    const u = [a.m - 2.5, (a.k - 6) / 4, a.delta - 2];
    const hiddenOffset = b.map((v, i) => v + A[i][1] * u[0] + A[i][2] * u[1] + A[i][3] * u[2]);
    const coef = Theta[0].map((v, i) => v + Theta[1][i] * u[0] + Theta[2][i] * u[1] + Theta[3][i] * u[2]);
    const v0 = new Float64Array(32), d0 = new Float64Array(32);
    const ell = a.branches[0].slope;
    return (r, derivative = false) => {
      const rho = r - 1, rh = (rho - .425) / .575;
      for (let i = 0; i < 32; i++) {
        v0[i] = Math.tanh(hiddenOffset[i] + A[i][0] * rh);
        if (derivative) d0[i] = (1 - v0[i] ** 2) * A[i][0] / .575;
      }
      let R = 0, Rp = 0;
      for (let i = 0; i < 32; i++) {
        let z = 0, dz = 0;
        const row = W[i];
        for (let j = 0; j < 32; j++) {
          z += row[j] * v0[j];
          if (derivative) dz += row[j] * d0[j];
        }
        const t = Math.tanh(z);
        R += coef[i] * (v0[i] + gate[i] * t);
        if (derivative) Rp += coef[i] * (d0[i] + gate[i] * (1 - t * t) * dz);
      }
      const H = 1 + rho * (ell + rho * R);
      if (!(H > 1e-3 && Number.isFinite(H))) throw new Error("LNN left the positive depth chart.");
      return { r, H, R, ...(derivative ? { Hp: ell + 2 * rho * R + rho ** 2 * Rp } : {}) };
    };
  }

  function neural(a, radii, derivative = false) {
    const h = network(a);
    const anchorFields = { r: 1, H: 1, Z: 0, ...(derivative ? { Hp: a.branches[0].slope, R: h(1).R } : {}) };
    const data = new Map([[1, anchorFields]]);
    const check = (r, H) => {
      const f = M.fields(a, r, H);
      if (!Number.isFinite(f.Zp) || (r !== 1 && !(f.D / (r - 1) > 1e-6)))
        throw new Error("LNN left the sampled transcritical chart.");
      return f.Zp;
    };
    for (const dir of [-1, 1]) {
      let prev = 1, Z = 0, f0 = check(1, 1);
      const targets = [...new Set(radii)].filter((r) => dir * (r - 1) > 0).sort((x, y) => dir * (x - y));
      for (const r of targets) {
        const n = Math.ceil(Math.abs(r - prev) / .02), step = (r - prev) / n;
        const point = h(r, derivative);
        for (let j = 1; j <= n; j++) {
          const mid = prev + (j - .5) * step, right = j === n ? r : prev + j * step;
          const f1 = check(right, j === n ? point.H : h(right).H);
          Z += step * (f0 + 4 * check(mid, h(mid).H) + f1) / 6;
          f0 = f1;
        }
        data.set(r, { ...point, Z });
        prev = r;
      }
    }
    return radii.map((r) => data.get(r));
  }

  function classical(a, radii, step = STEP) {
    const profile = M.continueProfile(a, a.branches[0], radii, step);
    if (profile.stops.length) throw new Error("Classical continuation stopped: " + profile.stops.join(" "));
    const byR = new Map(profile.points.map((p) => [p.r, p]));
    return radii.map((r) => byR.get(r));
  }

  function predict(nu, radii, kind = "lnn") {
    radii.forEach(requireRadius);
    const a = model(nu);
    if (kind === "lnn") return neural(a, radii, true);
    if (kind === "classical") return classical(a, radii, STEP / 2);
    throw new RangeError("Unknown solver.");
  }

  function maxDiff(left, right, key) {
    return Math.max(...left.map((p, i) => Math.abs(p[key] - right[i][key])));
  }

  function forward(nu) {
    const radii = grid(231), a = model(nu);
    const reference = classical(a, radii, STEP / 2);
    const probe = grid(24);
    const coarse = classical(a, probe, STEP);
    const fine = classical(a, probe, STEP / 2);
    let lnn = [], maxRadial = null, maxDivided = null, warning = null;
    try {
      lnn = neural(a, radii, true);
      maxRadial = 0;
      maxDivided = 0;
      for (const pt of lnn) {
        const { D, N } = M.fields(a, pt.r, pt.H);
        maxRadial = Math.max(maxRadial, Math.abs((D * pt.Hp - N) / pt.H));
        if (Math.abs(pt.r - 1) >= .005 - 1e-12)
          maxDivided = Math.max(maxDivided, Math.abs(pt.Hp - N / D));
      }
    } catch (err) {
      warning = err.message;
    }
    const coarseCheck = { H: maxDiff(coarse, fine, "H"), Z: maxDiff(coarse, fine, "Z") };
    return { nu, lnn, reference, warning, maxRadial, maxDivided, coarseCheck,
      mismatch: lnn.length ? { H: maxDiff(lnn, reference, "H"), Z: maxDiff(lnn, reference, "Z") } : null };
  }

  const decimal = /^[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:e[+-]?\d+)?$/i;
  function parseCSV(raw) {
    if (raw.length > 64000) throw new Error("CSV exceeds 64,000 characters.");
    const lines = raw.trim().split(/\r?\n/).filter((l) => l.trim());
    if (lines.shift()?.split(",").map((x) => x.trim().toLowerCase()).join(",") !== "r,h,z")
      throw new Error("CSV header must be r,H,Z.");
    if (lines.length < 10 || lines.length > MAX_GAUGES) throw new Error("Supply 10–200 gauges.");
    const rows = lines.map((line, i) => {
      const fields = line.split(",").map((x) => x.trim());
      const [r, H, Z] = fields.map(Number);
      if (fields.length !== 3 || !fields.every((v) => decimal.test(v) && Number.isFinite(Number(v))))
        throw new Error("Gauge " + (i + 1) + " needs three finite numbers.");
      if (r < RMIN || r > RMAX || H <= 0) throw new Error("Gauge " + (i + 1) + ": require 0.85 ≤ r ≤ 2 and H > 0.");
      if (H > 1e6 || Math.abs(Z) > 1e6) throw new Error("Gauge " + (i + 1) + ": values exceed the dimensionless input limit (10⁶).");
      return { r, H, Z };
    }).sort((a, b) => a.r - b.r);
    if (rows.some((p, i) => i > 0 && p.r - rows[i - 1].r < 1e-8))
      throw new Error("Use distinct gauge radii separated by at least 10⁻⁸.");
    if (rows.filter((p) => p.r < 1).length < 2 || rows.filter((p) => p.r > 1).length < 2)
      throw new Error("Include at least two gauges on each side of r = 1.");
    return rows;
  }

  function noiseLevel(percent) {
    if (!Number.isFinite(percent) || percent < 0 || percent > 10) throw new Error("Noise level must be between 0% and 10%.");
    return percent / 100;
  }

  function scales(rows) {
    return [rms(rows.map((p) => p.H)), Math.max(.25, rms(rows.map((p) => p.Z)))];
  }

  function synthetic(nu, percent, seed = 8427) {
    const sigma = noiseLevel(percent);
    const gauge = predict(nu, grid(25), "classical");
    const scale = scales(gauge);
    let state = seed >>> 0;
    const rng = () => { state = (Math.imul(1664525, state) + 1013904223) >>> 0; return (state + .5) / 4294967296; };
    const gaussian = () => Math.sqrt(-2 * Math.log(rng())) * Math.cos(2 * Math.PI * rng());
    return ["r,H,Z", ...gauge.map((p) =>
      [p.r, p.H + sigma * scale[0] * gaussian(), p.Z + sigma * scale[1] * gaussian()]
        .map((v) => v.toFixed(12)).join(","))].join("\n");
  }

  function residuals(predicted, observed, scale) {
    return predicted.flatMap((p, i) => [(p.H - observed[i].H) / scale[0], (p.Z - observed[i].Z) / scale[1]]);
  }

  function jacobian(fun, x) {
    return x.map((u, i) => {
      const p = x.slice(), q = x.slice();
      p[i] = clamp(u + 2e-4); q[i] = clamp(u - 2e-4);
      const hi = fun(p), lo = fun(q);
      if (!hi || !lo) return null;
      return hi.map((v, j) => (v - lo[j]) / (p[i] - q[i]));
    });
  }

  const dot = (x, y) => x.reduce((s, v, i) => s + v * y[i], 0);

  function solve3(A, b) {
    const B = A.map((row, i) => [...row, b[i]]);
    for (let i = 0; i < 3; i++) {
      let k = i;
      for (let j = i + 1; j < 3; j++) if (Math.abs(B[j][i]) > Math.abs(B[k][i])) k = j;
      [B[i], B[k]] = [B[k], B[i]];
      if (Math.abs(B[i][i]) < 1e-25) return null;
      const pivot = B[i][i];
      for (let j = i; j < 4; j++) B[i][j] /= pivot;
      for (let l = 0; l < 3; l++) if (l !== i) {
        const f = B[l][i];
        for (let j = i; j < 4; j++) B[l][j] -= f * B[i][j];
      }
    }
    return B.map((r) => r[3]);
  }

  function optimize(fun, x, limit) {
    let r = fun(x), cost = r ? rms(r) : Infinity, damping = 1e-4, steps = 0;
    if (!r) return null;
    for (; steps < limit; steps++) {
      if (cost < 1e-10) break;
      const J = jacobian(fun, x);
      if (J.some((v) => !v)) break;
      const g = J.map((col) => dot(col, r));
      const gram = J.map((col) => J.map((other) => dot(col, other)));
      // Freeze coordinates when descending would move outside an active bound.
      g.forEach((v, i) => {
        if (x[i] <= 1e-10 && v > 0 || x[i] >= 1 - 1e-10 && v < 0) {
          for (let j = 0; j < 3; j++) gram[i][j] = gram[j][i] = i === j ? 1 : 0;
          g[i] = 0;
        }
      });
      if (Math.max(...g.map(Math.abs)) < 1e-12) break;
      for (let i = 0; i < 3; i++) gram[i][i] += damping * Math.max(1e-8, gram[i][i]);
      const d = solve3(gram, g.map((v) => -v));
      if (!d) break;
      const shrink = Math.min(1, .4 / Math.max(...d.map(Math.abs)));
      const trial = x.map((v, i) => clamp(v + d[i] * shrink));
      if (Math.max(...trial.map((v, i) => Math.abs(v - x[i]))) < 1e-11) break;
      const candidate = fun(trial), value = candidate ? rms(candidate) : Infinity;
      if (value < cost) {
        x = trial; r = candidate; cost = value;
        damping = Math.max(1e-10, damping / 3);
      } else {
        damping *= 7;
        if (damping > 1e8) break;
      }
    }
    return { x, nu: toPhysical(x), cost, steps };
  }

  // Eigenvalues of the 3×3 normalized information matrix by Jacobi rotations.
  function sensitivity(J) {
    if (J.some((c) => !c)) return { smallest: 0, ratio: 0 };
    const A = J.map((col) => J.map((other) => dot(col, other) / col.length));
    for (let iteration = 0; iteration < 30; iteration++) {
      const [i, j] = [[0, 1], [0, 2], [1, 2]].sort((p, q) =>
        Math.abs(A[q[0]][q[1]]) - Math.abs(A[p[0]][p[1]]))[0];
      if (Math.abs(A[i][j]) < 1e-18) break;
      const ang = .5 * Math.atan2(2 * A[i][j], A[j][j] - A[i][i]), c = Math.cos(ang), s = Math.sin(ang);
      const ii = A[i][i], jj = A[j][j], ij = A[i][j];
      for (let k = 0; k < 3; k++) if (k !== i && k !== j) {
        const x = A[k][i], y = A[k][j];
        A[k][i] = A[i][k] = c * x - s * y;
        A[k][j] = A[j][k] = s * x + c * y;
      }
      A[i][i] = c * c * ii + s * s * jj - 2 * s * c * ij;
      A[j][j] = s * s * ii + c * c * jj + 2 * s * c * ij;
      A[i][j] = A[j][i] = 0;
    }
    const sv = A.map((row, i) => Math.sqrt(Math.max(0, row[i]))).sort((a, b) => a - b);
    return { smallest: sv[0], ratio: sv[2] > 0 ? sv[0] / sv[2] : 0 };
  }

  function backward(csv, percent) {
    const rows = parseCSV(csv), sigma = noiseLevel(percent);
    const train = rows.filter((_, i) => i % 5 !== 1);
    const held = rows.filter((_, i) => i % 5 === 1);
    const scale = scales(train), radii = train.map((p) => p.r);
    const objective = (kind) => (x) => {
      try {
        const a = model(toPhysical(x));
        const p = kind === "lnn" ? neural(a, radii) : classical(a, radii);
        return residuals(p, train, scale);
      } catch {
        return null;
      }
    };
    const lnnObjective = objective("lnn"), classicalObjective = objective("classical");
    const center = [.5, .5, .5];
    const lnn = [center, [.25, .25, .65], [.75, .75, .35]].map((x) => optimize(lnnObjective, x, 32))
      .filter(Boolean).sort((a, b) => a.cost - b.cost)[0] || null;
    const refined = [[lnn?.x, "LNN warm start"], [center, "box center"]].filter(([x]) => x)
      .map(([x, start]) => { const candidate = optimize(classicalObjective, x, 58);
        return candidate ? { ...candidate, start } : null; })
      .filter(Boolean).sort((a, b) => a.cost - b.cost)[0];
    if (!refined) throw new Error("No classical fit stayed in the supported annular chart.");
    const ref = forward(refined.nu), a = model(refined.nu);
    const scores = (obs) => {
      const e = residuals(classical(a, obs.map((p) => p.r), STEP / 2), obs, scale);
      return { H: rms(e.filter((_, i) => i % 2 === 0)), Z: rms(e.filter((_, i) => i % 2 === 1)) };
    };
    const trainScore = scores(train), heldScore = scores(held);
    const tolerance = Math.max(FIT_FLOOR, 2.5 * sigma);
    const sens = sensitivity(jacobian(classicalObjective, refined.x));
    const noiseFloor = Math.max(FIT_FLOOR, sigma);
    const errors = [], cautions = [];
    if (Math.max(...Object.values(trainScore)) > tolerance) errors.push("Fit RMSE above limit.");
    if (Math.max(...Object.values(heldScore)) > tolerance) errors.push("Held-out RMSE above limit.");
    if (Math.max(ref.coarseCheck.H, ref.coarseCheck.Z) > 2e-6) errors.push("RK4 step-refinement screen failed.");
    if (!lnn) cautions.push("No LNN warm start passed the chart check.");
    if (sens.ratio < 1e-5 || sens.smallest * .25 < noiseFloor)
      cautions.push("Local sensitivity is too small to resolve all three parameters at the declared noise scale.");
    if (toUnit(refined.nu).some((u) => u < 1e-3 || u > 1 - 1e-3))
      cautions.push("A fitted parameter is near a box boundary.");
    const status = errors.length ? "rejected" : cautions.length ? "weak" : "supported";
    const equation = status === "rejected" ? null : {
      family: "E2: anchored annular Saint-Venant-Exner", g: 1, G: 1, f: 0, C1: 1, C2: 1,
      m: a.m, K: a.k, delta: a.delta, c: a.gamma, C3: a.c3, detJ: a.det,
      branch: "H_plus", depthAnchor: 1, bedAnchor: 0,
      continuity: "h_t + div(h w) = 0",
      momentum: "w_t + (w · grad) w + grad(h + B) = 0",
      exner: "B_t + div(Q) = 0",
      flux: "Q = |w|^(m - 1) (K w - grad B)",
      radialDomain: [RMIN, RMAX],
      quotient: ["D H' = N", "Z' = P_Z", "D = H - V^2", "N = H (S/r - P_Z)",
        "S = V^2 + W^2", "P_Z = K V - q_r S^((1-m)/2)", "q_r = C3/r - c r/2"],
      lift: ["h = H(r)", "B = Z(r) + c t", "V = 1/(r H)", "W = 1/r", "w = V e_r + W e_theta"]
    };
    return { status, equation, lnn, refined, forward: ref, train, held, trainScore, heldScore,
      errors, cautions, sigma, tolerance, scale, sensitivity: sens, source: weights.source, sourceSHA256: weights.sha256 };
  }

  function evaluateEvidenceLedger(regime = "transverse_parent_verified") {
    const presets = {
      transverse_parent_verified: {
        data_support: "synthetic_transverse_window (h, hu, hv, B, grad B)",
        symmetry_origin: "symbolically_verified (Gate 0-1: SO(2) + weight-3, obs Y rejected)",
        quotient_status: "quotient_verified (det M_G = r^6, det A_r != 0)",
        identifiability_status: "local_full_rank (I_eff > 0, delta = h_y B_x - h_x B_y != 0)",
        evolution_validity: "verified (-sym(D_p Phi) >= nu I_2, dual cloud/DOP853, Gronwall)",
        baseline_comparison: "passes_holdout_and_weak_residual (parent PDE exported)",
      },
      radial_quotient_only: {
        data_support: "radial_section_only (4 states a=(H,V,W,Z), no transverse B_x,B_y)",
        symmetry_origin: "assumed (<R, D> orbit invariants only)",
        quotient_status: "quotient_only",
        identifiability_status: "equivalence_class (transverse chi h J p annihilated)",
        evolution_validity: "quotient_rollout_only (parent well-posedness uncertified off-orbit)",
        baseline_comparison: "quotient_rollout_matched (parent PDE blocked)",
      },
      chi_equivalence_class: {
        data_support: "collinear_grad_h_grad_B (det[grad h, grad B] = 0)",
        symmetry_origin: "symbolically_verified (common SO(2) + weight-3 kernel)",
        quotient_status: "quotient_verified (single scalar q(H,V,W,Z) projected)",
        identifiability_status: "equivalence_class",
        evolution_validity: "ambient_section_kernel_degenerate (chi = 0 and chi != 0 indistinguishable)",
        baseline_comparison: "section_identical_parent_unidentified (parent PDE blocked)",
      },
      field_observable_only: {
        data_support: "observable_only",
        symmetry_origin: "unknown (observation kernel Y=h d_h-u d_u-v d_v fails continuity)",
        quotient_status: "rejected",
        identifiability_status: "insufficient_excitation (missing paired clock/co-located state)",
        evolution_validity: "non_pde_baseline_only (no coupled continuum spatial closure)",
        baseline_comparison: "group_holdout_scored_in_native_units",
      },
    };
    const columns = presets[regime] || presets.radial_quotient_only;
    const blockQuotient = columns.quotient_status === "quotient_only" || columns.quotient_status === "rejected";
    const blockIdent = columns.identifiability_status.startsWith("equivalence_class") ||
      columns.identifiability_status.startsWith("insufficient_excitation");
    const blockData = columns.data_support === "observable_only";
    const canExportParentPde = !(blockQuotient || blockIdent || blockData);
    const gateReason = canExportParentPde
      ? "Parent PDE export permitted: full rank off-orbit weak support and coercivity verified."
      : "Parent closure underdetermined on current orbit support; parent-PDE export disabled.";
    return { regime, columns, canExportParentPde, gateReason };
  }

  const api = { predict, forward, backward, parseCSV, synthetic, evaluateEvidenceLedger, BOX, RMIN, RMAX, sourceSHA256: weights.sha256 };
  if (node) module.exports = api; else root.SVEWorkflow = Object.freeze(api);
})(globalThis);
