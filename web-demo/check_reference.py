"""Independently compare the live profiles with SymPy derivatives and SciPy Radau."""

import json
import subprocess
from pathlib import Path

import numpy as np
from scipy.integrate import solve_ivp
import sympy as sp

DEMO = Path(__file__).resolve().parent


JS = """
const M = require('./math.js');
const tuples = [[2.5,6,2], [1.5,2,1], [3.5,10,0.25]];
console.log(JSON.stringify(tuples.map(t => {
  const a = M.anchor(...t);
  return {tuple:t, a, curves:a.branches.map(b => M.continueLocal(a,b))};
})));
"""


def sympy_reference(m, k, delta):
    m, k, delta = (sp.Rational(str(x)) for x in (m, k, delta))
    r, h = sp.symbols("r H", positive=True)
    c, c3 = sp.symbols("c C3", real=True)
    base = {r: 1, h: 1}
    V, W, q = 1 / (r * h), 1 / r, c3 / r - c * r / 2
    S = V**2 + W**2
    Zp = k * V - q * S ** ((1 - m) / 2)
    D, N = h - V**2, h * (S / r - Zp)
    c3_value = sp.solve(N.subs(base), c3)[0]
    N, Zp = (expr.subs(c3, c3_value) for expr in (N, Zp))
    jac = sp.Matrix([D, N]).jacobian([r, h]).subs(base)
    critical = sp.solve(jac.det(), c)[0]
    c_value = critical - delta
    jac = np.asarray(jac.subs(c, c_value), float)
    eig, vec = np.linalg.eig(jac)
    D, N, Zp = (expr.subs(c, c_value) for expr in (D, N, Zp))
    d2, n2 = (np.asarray(sp.hessian(expr, [r, h]).subs(base), float) for expr in (D, N))
    grad_z = np.asarray([sp.diff(Zp, v).subs(base) for v in (r, h)], float)
    branch_data = []
    for index in np.argsort(eig)[::-1]:
        eigen = eig[index]
        tangent = vec[:, index] / vec[0, index]
        ell = tangent[1]
        curvature = 0.5 * tangent @ (n2 - ell * d2) @ tangent / (2 * eigen - eig[1 - index])
        branch_data.append((ell, eigen, curvature, float(grad_z @ tangent)))
    return np.linalg.det(jac), branch_data, sp.lambdify((r, h), (D, N, Zp), "numpy")


def main():
    runs = json.loads(subprocess.check_output(["node", "-e", JS], cwd=DEMO, text=True))
    err_h, err_z = 0.0, 0.0
    profiles, nodes = 0, 0
    for run in runs:
        det, branches, evaluate = sympy_reference(*run["tuple"])
        np.testing.assert_allclose(run["a"]["det"], det, rtol=0, atol=1e-12)
        for (ell, eigen, curvature, z_second), curve in zip(branches, run["curves"], strict=True):
            np.testing.assert_allclose([curve["slope"], curve["eigen"]], [ell, eigen], rtol=0, atol=1e-12)
            np.testing.assert_allclose(curve["curvature"], curvature, rtol=0, atol=1e-11)
            if curve["stops"]:
                raise RuntimeError(f"Unexpected browser guard: {curve['stops']}")
            profiles += 1
            for side, key in [(-1, "inner"), (1, "outer")]:
                rows = curve[key][1:]
                r, h_js, z_js = (np.array([p[name] for p in rows]) for name in ("r", "H", "Z"))
                rho = side * 5e-6
                start = [1 + ell * rho + curvature * rho**2, 2 * rho + 0.5 * z_second * rho**2]

                def rhs(r, y):
                    d, n, zp = evaluate(r, y[0])
                    return [n / d, zp]

                ref = solve_ivp(rhs, (1 + rho, r[-1]), start, t_eval=r, method="Radau",
                                max_step=1e-3, rtol=2e-11, atol=5e-13)
                if not ref.success:
                    raise RuntimeError(f"Radau did not reach the endpoint: {ref.message}")
                err_h = max(err_h, float(np.max(np.abs(h_js - ref.y[0]))))
                err_z = max(err_z, float(np.max(np.abs(z_js - ref.y[1]))))
                nodes += len(rows)
    print(f"{profiles} profiles, {nodes} off-anchor points: max |dH|={err_h:.3e}, max |dZ|={err_z:.3e}")
    if max(err_h, err_z) > 2e-8:
        raise SystemExit("FAIL: local browser profiles exceeded the comparison tolerance.")


if __name__ == "__main__":
    main()
