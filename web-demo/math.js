/* Browser and Node share the same dependency-free numerical model. */
((root) => {
  "use strict";
  const LOCAL_RADIUS = 0.03;
  const SEED = 1e-5;
  const GRID = 0.0005;

  function anchor(m, k, delta) {
    if (![m, k, delta].every(Number.isFinite) || m < 1 || k <= 0)
      throw new RangeError("Expected finite m ≥ 1, k > 0, and δ.");
    const p = (m - 1) / 2;
    const threshold = 2 ** (p + 1) * (k * (m - 2) - 2 * (m + 1)) / 3;
    const gamma = threshold - delta;
    const c3 = gamma / 2 + 2 ** p * (k - 2);
    const NH = (p + 1) * (k - 2);
    const Nr = -6 + k + (2 * p - 1) * (k - 2) - gamma * 2 ** (-p);
    const det = -3 * 2 ** (-p) * delta;
    const tr = 2 + NH;
    const branches = [];
    if (det < 0) {
      const disc = Math.sqrt(tr * tr - 4 * det);
      const plus = tr >= 0 ? (tr + disc) / 2 : -2 * det / (disc - tr);
      const minus = det / plus;
      for (const [key, eigen, other] of [["plus", plus, minus], ["minus", minus, plus]]) {
        const slope = (eigen - 2) / 3;
        const a = 2 * p - 1;
        // rho^2 coefficients of N and D along H = 1 + slope * rho.
        const n2 = 12 + 6 * slope + 3 * slope ** 2 - k * (1 + slope + slope ** 2)
          + (k - 2) * (a * (a - 1) / 2 + a * p * slope + p * (p - 2) * slope ** 2 / 2)
          - gamma * 2 ** (-p) * (0.5 + a + p * slope) + slope * (Nr + NH * slope);
        const d2 = -(3 + 4 * slope + 3 * slope ** 2);
        const curvature = (n2 - slope * d2) / (2 * eigen - other);
        branches.push({ key, eigen, slope, curvature });
      }
    }
    return { m, k, delta, p, threshold, gamma, c3, NH, Nr, det, branches };
  }

  function fields(a, r, H) {
    const V = 1 / (r * H), W = 1 / r;
    const S = V * V + W * W, q = a.c3 / r - a.gamma * r / 2;
    const Zp = a.k * V - q * S ** (-a.p);
    return { V, W, S, q, Zp, D: H - V * V, N: H * (S / r - Zp), Fr: V / Math.sqrt(H) };
  }

  function derivatives(a, rho, H, expectedSign) {
    const r = 1 + rho, dh = H - 1, u = dh / rho;
    if (!(H > 1e-3 && r > 0)) throw new Error("Depth or radius left the positive chart.");
    const d = (2 + rho + u * r ** 2 * (3 + dh * (3 + dh))) / (r * H) ** 2;
    if (!(d * expectedSign > 1e-6)) throw new Error("Sonic guard tripped away from the anchor.");
    // Write N/H as a sum of differences from its exactly balanced anchor.
    const lr = Math.log1p(rho), lh = Math.log1p(dh);
    const hInv2 = Math.expm1(-2 * lh);
    const aLog = (2 * a.p - 1) * lr - a.p * Math.log1p(hInv2 / 2);
    const n = H * (2 * Math.expm1(-3 * lr) + hInv2 / r ** 3
      - a.k * Math.expm1(-lr - lh) + (a.k - 2) * Math.expm1(aLog)
      - a.gamma * 2 ** (-a.p) * rho * (1 + rho / 2) * Math.exp(aLog)) / rho;
    const { V, S, q, Zp } = fields(a, r, H);
    if (![n, Zp].every(Number.isFinite)) throw new Error("Non-finite local profile.");
    const Hp = n / d;
    const SH = -2 * V * V / H;
    const NH = n * rho / H + H * (SH / r + a.k * V / H - a.p * q * S ** (-a.p - 1) * SH);
    // Linearized derivative of N/D controls explicit RK stability on a stiff branch.
    return [Hp, Zp, Math.abs((NH - Hp * (1 - SH)) / (rho * d))];
  }

  function continueLocal(a, branch, maxStep = GRID / 2) {
    const targets = Array.from({ length: 2 * Math.round(LOCAL_RADIUS / GRID) + 1 },
      (_, i) => 1 + (i - Math.round(LOCAL_RADIUS / GRID)) * GRID);
    return continueProfile(a, branch, targets, maxStep);
  }

  function continueProfile(a, branch, radii, maxStep) {
    if (!(Number.isFinite(maxStep) && maxStep > 0)) throw new RangeError("Expected a positive step cap.");
    if (!radii.every((r) => Number.isFinite(r) && r > 0)) throw new RangeError("Expected positive radii.");
    const start = { r: 1, H: 1, Z: 0, Fr: 1 };
    const result = { ...branch, inner: [start], outer: [start], stops: [] };
    for (const direction of [-1, 1]) {
      const side = direction < 0 ? "inner" : "outer";
      let rho = direction * SEED;
      let H = 1 + branch.slope * rho + branch.curvature * rho ** 2;
      // Second-order bed seed: Z' = S/r - N/H and N/H = lambda * slope * rho + O(rho²).
      let Z = 2 * rho + (-6 - 2 * branch.slope - branch.eigen * branch.slope) * rho ** 2 / 2;
      const fun = (x, y) => derivatives(a, x, y, Math.sign(branch.eigen));
      let steps = 0;
      try {
        const targets = [...new Set(radii)].filter((r) => direction * (r - 1) > 0)
          .sort((x, y) => direction * (x - y));
        for (const r of targets) {
          const target = r - 1;
          if (Math.abs(target) < SEED) {
            const nearH = 1 + branch.slope * target + branch.curvature * target ** 2;
            const nearZ = 2 * target + (-6 - 2 * branch.slope - branch.eigen * branch.slope) * target ** 2 / 2;
            result[side].push({ r, H: nearH, Z: nearZ, Fr: fields(a, r, nearH).Fr });
            continue;
          }
          while (direction * (target - rho) > 1e-15) {
            if (++steps > 20000) throw new Error("Local step budget reached.");
            const b1 = fun(rho, H);
            const h = direction * Math.min(maxStep, Math.abs(rho) * 0.08, Math.abs(target - rho), 1.4 / b1[2]);
            if (Math.abs(h) < 1e-15) throw new Error("Step fell below the numerical floor.");
            const b2 = fun(rho + h / 2, H + h * b1[0] / 2);
            const b3 = fun(rho + h / 2, H + h * b2[0] / 2);
            const b4 = fun(rho + h, H + h * b3[0]);
            const nextH = H + h * (b1[0] + 2 * b2[0] + 2 * b3[0] + b4[0]) / 6;
            fun(rho + h, nextH);
            Z += h * (b1[1] + 2 * b2[1] + 2 * b3[1] + b4[1]) / 6;
            H = nextH;
            rho += h;
          }
          result[side].push({ r, H, Z, Fr: fields(a, r, H).Fr });
        }
      } catch (err) {
        result.stops.push(side + ": " + err.message);
      }
    }
    result.points = [...result.inner.slice(1).reverse(), ...result.outer];
    return result;
  }

  function drift(m, alpha, time, x) {
    // Dimensionless controls: x0=0 and U0=H0=kappa=g=1, Z0=0.
    const radicand = 1 - alpha * x;
    if (!(m >= 1 && radicand > 0)) return null;
    const U = radicand ** (1 / m), H = 1 / U, Z = 1.5 - H - U * U / 2;
    const B = Z + alpha * time;
    return { U, H, Z, B, surface: B + H, Q: U ** m, radicand };
  }

  function symmetry(m) {
    if (!(Number.isFinite(m) && m >= 1)) throw new RangeError("Expected m ≥ 1.");
    return m === 3 ? [5, 5, 5] : m === 1 ? [4, 4, 5] : [4, 4, 4];
  }

  const api = { anchor, fields, continueLocal, continueProfile, drift, symmetry, LOCAL_RADIUS, GRID };
  if (typeof module !== "undefined") module.exports = api;
  else root.SVEDemo = Object.freeze(api);
})(globalThis);
