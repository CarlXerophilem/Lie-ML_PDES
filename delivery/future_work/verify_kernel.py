"""Replay an exact affine upper bound and the flat-bed Fourier stability certificate."""

from __future__ import annotations

from itertools import product
from pathlib import Path
import argparse
import hashlib
import json
import platform
import random

import numpy as np
import sympy as s
from scipy.linalg import expm

from kernel import B, COMMON, H, U, V, X, Y, emit, symbolic_residuals


def affine_rows(m, count=10):
    """Evaluate point prolongation on rational on-shell jets. All rows are necessary."""
    ind = [(i, d - i) for d in range(4) for i in range(d, -1, -1)]
    jet = {(a, *ij): s.Symbol(f"q{a}{ij[0]}{ij[1]}") for a, ij in product(range(4), ind)}

    def u(a, i=0, j=0):
        return jet[a, i, j]

    def Dx(expr, i, j):
        return sum(s.diff(expr, z) * u(a, p + i, q + j) for (a, p, q), z in jet.items() if p + q < 3)

    g, K, G, f = s.symbols("g K G f")
    h, xvel, yvel, b = [u(a) for a in range(4)]
    A = (xvel**2 + yvel**2) ** ((m - 1) // 2)
    F = s.Matrix(
        [
            -xvel * u(0, 1) - yvel * u(0, 0, 1) - h * (u(1, 1) + u(2, 0, 1)),
            -xvel * u(1, 1) - yvel * u(1, 0, 1) - g * (u(0, 1) + u(3, 1)) + f * yvel,
            -xvel * u(2, 1) - yvel * u(2, 0, 1) - g * (u(0, 0, 1) + u(3, 0, 1)) - f * xvel,
            -Dx(A * (K * xvel - G * u(3, 1)), 1, 0) - Dx(A * (K * yvel - G * u(3, 0, 1)), 0, 1),
        ]
    )
    keys = [k for k in jet if sum(k[1:]) < 2] + [(3, 2, 0), (3, 0, 2)]
    jac = F.jacobian([jet[k] for k in keys])
    args = list(jet.values()) + [g, K, G, f]
    code = s.lambdify(args, [*F, Dx(F[3], 1, 0), Dx(F[3], 0, 1), *jac], modules="math")
    rng = random.Random(4011)
    rows = []
    for _ in range(count):
        vals = {k: rng.randint(-3, 3) for k in jet}
        vals[0, 0, 0] = rng.randint(1, 4)
        if vals[1, 0, 0] == vals[2, 0, 0] == 0:
            vals[1, 0, 0] = 1
        evals = code(*vals.values(), *(rng.randint(1, 4) for _ in range(4)))
        if any(type(a) is not int for a in evals):
            raise ArithmeticError("exact integer witness expected")
        time = evals[:4]
        state = [1, *(rng.randint(-3, 3) for _ in range(3)), *(vals[a, 0, 0] for a in range(4))]
        first = [
            [
                0,
                *(int(j == i) for j in range(3)),
                *(time[a] if i == 0 else vals[a, int(i == 1), int(i == 2)] for a in range(4)),
            ]
            for i in range(3)
        ]

        def basis(block, coeffs, scale=1):
            return {block * 8 + k: scale * v for k, v in enumerate(coeffs) if v}

        def add(out, term, scale=1):
            for k, v in term.items():
                out[k] = out.get(k, 0) + scale * v
            return out

        def prolong(a, i=None, order=1):
            if i is None:
                return basis(3 + a, state)
            der = first[i]
            out = basis(3 + a, der)
            for k in range(3):
                add(out, basis(k, der), -first[k][4 + a])
            if order == 2:
                # The only second derivatives in F are B_xx and B_yy.
                di = (int(i == 1), int(i == 2))
                d2 = [0] * 4 + [vals[b, 2 * di[0], 2 * di[1]] for b in range(4)]
                mixed = [evals[3 + i], vals[a, 1 + di[0], di[1]], vals[a, di[0], 1 + di[1]]]
                out = basis(3 + a, d2)
                for k in range(3):
                    add(out, basis(k, d2), -first[k][4 + a])
                    add(out, basis(k, der), -2 * mixed[k])
            return out

        prolong_keys = [prolong(a, None if i + j == 0 else 1 if i else 2, i + j) for a, i, j in keys]
        for a in range(4):
            row = prolong(a, 0)
            for j, p in enumerate(prolong_keys):
                add(row, p, -evals[6 + a * len(keys) + j])
            rows.append([row.get(i, 0) for i in range(56)])
    return s.Matrix(rows)


def affine_certificate():
    # Use more than 56 constraints; deterministic seeded integer jets choose witnesses only.
    cubic, linear = affine_rows(3, 20), affine_rows(1, 20)
    stack = cubic.col_join(linear)

    def vector(terms):
        v = s.zeros(56, 1)
        for block, coordinate, value in terms:
            v[block * 8 + coordinate] = value
        return v

    translations = [vector([(i, 0, 1)]) for i in (0, 1, 2, 6)]
    rotation = vector([(1, 3, -1), (2, 2, 1), (4, 6, -1), (5, 5, 1)])
    dilation = vector([(1, 2, 1), (2, 3, 1), (3, 4, 2), (4, 5, 1), (5, 6, 1), (6, 7, 2)])
    five = s.Matrix.hstack(*translations, rotation)
    assert cubic * five == s.zeros(cubic.rows, 5) and linear * five == s.zeros(linear.rows, 5)
    assert cubic * dilation == s.zeros(cubic.rows, 1) and linear * dilation != s.zeros(linear.rows, 1)
    rc, rs = len(cubic.rref()[1]), len(stack.rref()[1])
    assert (rc, rs) == (50, 51)
    return {
        "unknowns": 56,
        "cubic_rank": rc,
        "stacked_rank": rs,
        "m_witnesses": [3, 1],
        "cubic_and_linear_jet_samples": [20, 20],
        "generators": list(COMMON),
        "certificate_type": "exact rational on-shell jet upper bound plus finite transformation proof",
        "scope": "shared parameter-independent affine fields, not fixed-tuple or unrestricted completeness",
    }


def fourier_certificate():
    a, h, g, b, j, D, k = s.symbols("a h g b chi D k", real=True)
    A = s.Matrix([[a, h, 0], [g, a, g], [0, b, 0]])
    P = s.diag(g / h, 1, g / b)
    assert P * A == A.T * P
    E = s.diag(0, 0, 1)
    assert P * E == E * P
    q = j / (a + s.I * k * D)
    particular = s.Matrix([-q, 0, q])
    moving = -s.I * k * (A - a * s.eye(3)) - D * k * k * E
    defect = (moving * particular - s.Matrix([0, 0, s.I * k * j])).applyfunc(s.simplify)
    assert defect == s.zeros(3, 1)

    rng = np.random.default_rng(7361)
    worst_real = 0.0
    worst_ratio = 0.0
    negative_control_growth = 0.0
    samples = 180
    for i in range(samples):
        h0, g0, K, G, speed = np.exp(rng.uniform(-1, 1, 5))
        m = rng.uniform(1, 4)
        theta = (i % 8) * np.pi / 4 if i % 2 else rng.uniform(-np.pi, np.pi)
        proj, cross = speed * np.cos(theta), speed * np.sin(theta)
        k0 = 10 ** rng.uniform(-3, 3)
        t0 = 10 ** rng.uniform(-3, 1)
        b0 = K * speed ** (m - 1) * (1 + (m - 1) * (proj / speed) ** 2)
        d0 = G * speed ** (m - 1)
        j0 = K * speed ** (m - 1) * (m - 1) * proj * cross / speed**2
        A0 = np.array([[proj, h0, 0, 0], [g0, proj, g0, 0], [0, b0, 0, j0], [0, 0, 0, proj]])
        L = -1j * k0 * A0 - d0 * k0 * k0 * np.diag([0, 0, 1, 0])
        worst_real = max(worst_real, float(np.linalg.eigvals(L).real.max()))
        Pw = np.diag(np.sqrt([g0 / h0, 1, g0 / b0, 1]))
        transfer = (K * speed ** (m - 1) * (m - 1) / speed) * np.sqrt(g0 / h0 + g0 / b0)
        bound = 1 + 2 * transfer
        norm = np.linalg.norm(Pw @ expm(L * t0) @ np.linalg.inv(Pw), 2)
        worst_ratio = max(worst_ratio, float(norm / bound))
        if i == 0:
            L_bad = -1j * k0 * A0 + d0 * k0 * k0 * np.diag([0, 0, 1, 0])
            negative_control_growth = float(np.linalg.eigvals(L_bad).real.max())
    assert worst_real < 1e-7 and worst_ratio <= 1 + 1e-7 and negative_control_growth > 0
    return {
        "scope": "linearized E2, f=0, constant h>0 and nonzero velocity on a flat bed, R2 or periodic",
        "finite_wavenumber_samples": samples,
        "seed": 7361,
        "max_nonnegative_real_part": worst_real,
        "max_observed_norm_over_proved_bound": worst_ratio,
        "backward_diffusion_control_growth": negative_control_growth,
    }


def closure_check(sh_config):
    from ibvp import Params, mobility

    vals = [
        s.Rational(str(sh_config[key]))
        for key in (
            "g",
            "Cd",
            "porosity",
            "diameter",
            "density_ratio",
            "threshold",
            "amplitude",
            "slope",
        )
    ]
    mass, mom, bt, qs = symbolic_residuals("shields", vals)
    z = X / 100 + Y**2 / 100
    lake = {H: 2 - z, U: 0, V: 0, B: z}
    for e in (mass, *mom, bt, *qs):
        assert s.simplify(e.xreplace(lake).doit()) == 0
    g, cd, p, d, sr, tc, amp, slope = map(float, vals)
    params = Params(
        g=g,
        porosity=p,
        drag=cd,
        density_ratio=sr,
        grain_m=d,
        theta_critical=tc,
        bedload_coeff=amp,
        slope_coeff=slope,
    )
    maximum = 0.0
    # At rest, inactive with nonzero speed, and two active cases including oblique flow.
    for u, v in [(0, 0), (0.02, 0.03), (1.3, 0), (1.4, -0.7)]:
        w = np.array([u, v], dtype=float)
        mg, dr = mobility(w, params)
        expected = mg * (dr - slope * np.array([0.01, 0.02]))
        actual = qs.xreplace({U: s.Rational(str(u)), V: s.Rational(str(v)), B: z}).doit()
        actual = np.asarray(actual.subs({X: 1, Y: 1}), dtype=float).reshape(2)
        maximum = max(maximum, float(np.max(np.abs(actual - expected))))
    assert maximum < 1e-14
    return {
        "exact_symbolic_lake_at_rest": True,
        "fv_mobility_cases": 4,
        "max_sampled_flux_difference": maximum,
    }


def main():
    from ibvp import __file__ as ibvp_path

    root = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=root.parent / "logs/future_work",
        help="Directory for the certificate and two example models",
    )
    out = parser.parse_args().output_dir
    out.mkdir(parents=True, exist_ok=True)
    e2_config = json.loads((root / "e2_params.json").read_text(encoding="utf-8"))
    sh_config = json.loads((root / "shields_params.json").read_text(encoding="utf-8"))
    assert emit("e2", e2_config, "open_annulus")["annular_reduction"]["base_rank"] == 2
    assert emit("shields", sh_config, "closed_rectangle")["field_calibrated"] is False
    for config in (
        dict(e2_config, G=-1),
        dict(e2_config, model_score=0),
        dict(e2_config, m=float("nan")),
    ):
        try:
            emit("e2", config)
        except (ValueError, TypeError):
            pass
        else:
            raise AssertionError("invalid/untrusted coefficient input admitted")
    out.joinpath("example_e2.json").write_text(
        json.dumps(emit("e2", e2_config, "open_annulus"), indent=2) + "\n", encoding="utf-8"
    )
    out.joinpath("example_shields.json").write_text(
        json.dumps(emit("shields", sh_config, "closed_rectangle"), indent=2) + "\n", encoding="utf-8"
    )
    evidence = {
        "affine": affine_certificate(),
        "fourier": fourier_certificate(),
        "closure_consistency": closure_check(sh_config),
        "python": platform.python_version(),
        "numpy": np.__version__,
        "sympy": s.__version__,
        "implementations_sha256": {
            p.name: hashlib.sha256(p.read_bytes()).hexdigest()
            for p in (
                Path(__file__),
                root / "kernel.py",
                Path(ibvp_path),
                root / "e2_params.json",
                root / "shields_params.json",
            )
        },
    }
    out.joinpath("kernel.json").write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(evidence, indent=2))


if __name__ == "__main__":
    main()
