"""Compare browser checkpoint inference to PyTorch and RK4 to independent Radau."""

import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import torch
from scipy.integrate import solve_ivp

from check_reference import sympy_reference

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "delivery"))
from planar.bench import LNNPINN  # noqa: E402


def main():
    src = HERE.parent / "delivery/logs/planar_ml/weights_lnn_pinn.npz"
    net = LNNPINN(in_dim=4, width=32)
    with np.load(src, allow_pickle=False) as data, torch.no_grad():
        for key, param in {"A": net.inp.weight, "b": net.inp.bias, "W": net.W,
                           "d": net.d, "Theta": net.Theta}.items():
            param.copy_(torch.from_numpy(data[key]))
    net.eval()
    js = """const W = require('./workflow.js');
    console.log(JSON.stringify([[2.35,5.3,2.25],[1.5,2,1],[3.5,10,3]].map(W.forward)));"""
    results = json.loads(subprocess.check_output(["node", "-e", js], cwd=HERE, text=True))
    errs = np.zeros(5)
    for result in results:
        m, k, d = result["nu"]
        _, [(ell, _, curvature, z_second), _], fields = sympy_reference(m, k, d)
        r, H, R, Hp = (np.array([p[name] for p in result["lnn"]]) for name in ("r", "H", "R", "Hp"))
        rho = torch.tensor(r - 1, dtype=torch.float64, requires_grad=True)
        nu = torch.tensor([m - 2.5, (k - 6) / 4, d - 2], dtype=torch.float64).expand(len(r), -1)
        residual = net((rho - .425) / .575, nu)
        depth = 1 + rho * (ell + rho * residual)
        gradient, = torch.autograd.grad(depth.sum(), rho)
        errs[:3] = np.maximum(errs[:3], [np.max(np.abs(residual.detach().numpy() - R)),
                                        np.max(np.abs(depth.detach().numpy() - H)),
                                        np.max(np.abs(gradient.numpy() - Hp))])
        radii = np.array([p["r"] for p in result["reference"]])

        def rhs(radius, y):
            dc, mom, zp = fields(radius, y[0])
            return [mom / dc, zp]

        for sign in (-1, 1):
            idx = np.where(sign * (radii - 1) > 1e-10)[0][::sign]
            eps = sign * 1e-5
            y0 = [1 + eps * (ell + eps * curvature), eps * (2 + eps * z_second / 2)]
            sol = solve_ivp(rhs, (1 + eps, radii[idx[-1]]), y0, method="Radau",
                            t_eval=radii[idx], rtol=2e-11, atol=5e-13)
            if not sol.success:
                raise RuntimeError(sol.message)
            rk = np.array([[p["H"], p["Z"]] for p in result["reference"]])[idx].T
            errs[3:] = np.maximum(errs[3:], np.max(np.abs(rk - sol.y), axis=1))
    print("3 profiles over [0.85, 2.0]. Max discrepancies:")
    print("JS / Torch : R={:.3e}, H={:.3e}, H'={:.3e}".format(*errs[:3]))
    print("RK4 / Radau: H={:.3e}, Z={:.3e}".format(*errs[3:]))
    if max(errs[:3]) > 1e-11 or max(errs[3:]) > 2e-6:
        raise SystemExit("FAIL: numerical parity threshold exceeded.")


if __name__ == "__main__":
    main()
