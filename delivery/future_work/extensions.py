"""Local annular checks and a separate wet fixed-bed Riemann benchmark."""

import json

import numpy as np
import sympy as sp
from scipy.integrate import solve_ivp
from scipy.optimize import brentq

from critical import primitives, exact_equal
from ibvp import Params, hydro_faces, face_contribution


def resonance(q):
    """Exact slow-graph compatibility at m=3 on the anchored f=0 slice."""
    if q not in (2, 3, 4):
        raise ValueError("tested orders are 2, 3 and 4")
    x, k, h, slope = sp.symbols("x k h slope")
    r = 1 + x
    lam = 2 * (k - 1) / (q + 1)
    gamma = 4 * (k - 8) / 3 + 2 * q * lam**2 / 3
    *_, d, n = primitives(r, h, sp.Integer(3), k, gamma, gamma / 2 + 2 * (k - 2))
    residual = sp.cancel(2 * r**3 * h**2 * (1 + h**2) * (d * slope - n))
    # Taylor-expand the polynomial once. Only jets through q can affect order q.
    terms = sp.Poly(residual, x, h, slope).terms()
    H = 1 + (lam - 2) * x / 3
    for j in range(2, q + 1):
        powers = [sp.Poly(1, x)]
        jet = sp.Poly(H, x)
        modulus = sp.Poly(x ** (j + 1), x, domain=jet.domain)
        for _ in range(max(index[1] for index, _ in terms)):
            powers.append((powers[-1] * jet).rem(modulus))
        coeff = sum(c * (powers[b] * jet.diff() ** e).nth(j - a) for (a, b, e), c in terms if a <= j)
        if j < q:
            H += sp.cancel(-coeff / (4 * (j - q) * lam)) * x**j
    obstruction = sp.factor(coeff / 4)
    numerator, denominator = sp.fraction(obstruction)
    if sp.Poly(denominator, k).count_roots(2, 10):
        raise ValueError("pole in parameter interval")
    roots = sp.Poly(numerator, k).intervals(inf=2, sup=10, eps=sp.Rational(1, 10**8))
    if q == 2:
        exact_equal(obstruction, 2 * (3 * k**3 - 4 * k**2 + 14 * k - 508) / 81)
    return dict(
        q=q,
        obstruction=str(obstruction),
        k6=str(obstruction.subs(k, 6)),
        compatible_intervals=[[str(a), str(b), mult] for (a, b), mult in roots],
    )


def jump():
    """Match two boundary depths with free outer bed datum, prescribed inner bed."""

    def rhs(r, y):
        *_, p, d, n = primitives(r, y[0], 3, 6, -8 / 3, 20 / 3)
        return n / d, p

    def branch(edge, h, other):
        ivp = solve_ivp(
            rhs,
            (edge, other),
            [h, 0.0],
            method="DOP853",
            dense_output=True,
            rtol=1e-12,
            atol=1e-14,
            max_step=0.001,
        )
        if not ivp.success:
            raise ValueError(ivp.message)
        return ivp.sol

    a, b = 0.995, 1.005
    left, right = branch(a, 0.5, b), branch(b, 1.77, a)
    grid = np.linspace(a, b, 201)
    lo, hi = left(grid)[0], right(grid)[0]
    if not np.all((0 < lo) & (lo < grid ** (-2 / 3)) & (grid ** (-2 / 3) < hi)):
        raise ValueError("invalid hydraulic traces")

    def mismatch(r):
        u, v = left(r)[0], right(r)[0]
        return (u - v) * ((u + v) / 2 - 1 / (r * r * u * v))

    radius = brentq(mismatch, a, b, xtol=1e-14)
    u, z = left(radius)
    v, datum = right(radius)
    return dict(
        radius=radius,
        edge_mismatch=[mismatch(a), mismatch(b)],
        momentum_defect=abs(mismatch(radius)),
        outer_bed=z - datum,
        inner_trace=u,
        outer_trace=v,
        energy_drop=(v - u) ** 3 / (4 * u * v),
    )


def wet_step(n):
    """Compare the isolated flat-bed hydro flux against the exact wet dam break."""
    p = Params()
    g, dx, end = p.g, 4 / n, 0.25
    x = (np.arange(n) + 0.5) * dx - 2
    q = np.zeros((n, 4))
    q[:, 0] = np.where(x < 0, 2.0, 1.0)
    t = 0.0
    while t < end:
        l, r, speed = hydro_faces(q, 0, p)
        dt = min(end - t, 0.45 * dx / speed)
        q[:, :3] += dt * face_contribution(l, r, 0, dx)
        if not np.all(q[:, 0] > 0):
            raise ValueError("lost wetness")
        t += dt
    c = np.sqrt(2 * g)
    h = brentq(lambda z: 2 * (c - np.sqrt(g * z)) - (z - 1) * np.sqrt(g * (1 + 1 / z) / 2), 1, 2)
    u = 2 * (c - np.sqrt(g * h))
    xi = x / end
    exact = np.select(
        [xi < -c, xi < u - np.sqrt(g * h), xi < h * u / (h - 1)],
        [2.0, (2 * c - xi) ** 2 / (9 * g), h],
        default=1.0,
    )
    return dict(
        cells=n,
        depth_mae_m=float(np.mean(abs(q[:, 0] - exact))),
        volume_defect=abs(dx * q[:, 0].sum() - 6),
    )


if __name__ == "__main__":
    print(
        json.dumps(
            dict(
                resonances=[resonance(q) for q in (2, 3, 4)],
                jump=jump(),
                wet_step=[wet_step(n) for n in (100, 200, 400)],
            ),
            indent=2,
        )
    )
