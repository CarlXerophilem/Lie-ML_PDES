"""Exact and sampled checks for the anchored critical-point and jump note."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import sympy as sp
from scipy.integrate import quad, solve_ivp

R = sp.Rational


def exact_equal(a, b=0):
    """Fail closed on symbolic identities the checker cannot establish."""
    result = sp.simplify(sp.powsimp(sp.expand(a - b), force=True))
    if result != 0:
        raise AssertionError(f"Exact identity failed: {a} != {b}; difference {result}")


def primitives(r, h, m, k, gamma, c3hat):
    v, w = 1 / (r * h), 1 / r
    s = v**2 + w**2
    pz = k * v - (c3hat / r - gamma * r / 2) / s ** ((m - 1) / 2)
    return v, w, s, pz, h - v**2, h * (s / r - pz)


def critical_points():
    r, h, m, k, t = sp.symbols("r h m k t", positive=True)
    gamma, delta, shift = sp.symbols("gamma delta sigma", real=True)
    a = (m - 1) / 2
    alpha = 3 / 2**a
    trace = 2 + (m + 1) * (k - 2) / 2
    threshold = 2 ** (a + 1) * (k * (m - 2) - 2 * (m + 1)) / 3
    c3hat = gamma / 2 + 2**a * (k - 2)
    _, _, _, _, d, n = primitives(r, h, m, k, gamma, c3hat)
    at = {r: 1, h: 1}
    anchored = {gamma: threshold - delta}
    exact_equal(d.subs(at))
    exact_equal(n.subs(at))
    J = sp.Matrix([d, n]).jacobian([r, h]).subs(at)
    exact_equal(J[0, 1], 3)
    exact_equal(J.trace(), trace)
    exact_equal(J.det().subs(anchored), -alpha * delta)

    # x=r-1, y=D. F = D_r D + D_H N. On y=0, H=r^(-2/3).
    # t=r^(1/3) keeps the sonic-line differentiation tractable.
    sonic = (3 * n).subs({r: t**3, h: t**-2}).subs(anchored)
    coeffs = [sp.factor(sonic.diff(t, j).subs(t, 1)) for j in range(4)]
    exact_equal(coeffs[0])
    exact_equal(coeffs[1] / 3, alpha * delta)
    ts = [q.subs(delta, 0) for q in coeffs]
    b = (4 * m**2 + 22 * m + 18 - k * (2 * m**2 - m - 5)) / 3
    cubic = (
        -2
        * (4 * k * m**3 - 24 * k * m**2 + 3 * k * m + 49 * k - 8 * m**3 + 12 * m**2 + 264 * m + 244)
        / 27
    )
    exact_equal(ts[2] / 18, b)
    exact_equal(ts[3] / 162 - ts[2] / 27, cubic)
    k0 = 2 * (2 * m**2 + 11 * m + 9) / (2 * m**2 - m - 5)
    exact_equal(b.subs(k, k0))
    cubic_k0 = -4 * (m + 1) * (12 * m**3 + 44 * m**2 - 47 * m - 169) / (27 * (2 * m**2 - m - 5))
    exact_equal(cubic.subs(k, k0), cubic_k0)
    # Shift C3/G independently instead of reanchoring it.
    n_shifted = primitives(r, h, m, k, gamma, c3hat + shift)[-1]
    exact_equal((3 * n_shifted).subs(at), alpha * shift)

    nodes = node_checks(d, n, at, m, k, gamma, threshold, trace, alpha, r, h)
    examples = []
    x = sp.Symbol("x", real=True)
    for mm, kk, expected_order, expected_coefficient in [
        (sp.Integer(3), 6, 2, -2),
        (R(7, 2), 9, 3, R(120, 71)),
    ]:
        vals = {m: mm, k: kk}
        b0, d0, tr0 = (z.subs(vals) for z in (b, cubic, trace))
        coefficient = -b0 / tr0 if expected_order == 2 else -d0 / tr0
        exact_equal(coefficient, expected_coefficient)
        if expected_order == 3:
            exact_equal(b0)
        # Independent undivided residual check in (r,H), rather than (x,D).
        # Move the sonic Taylor polynomial off by coefficient/Delta_H at
        # the first contact term and check the required invariance jet.
        hjet = (1 + x) ** (-R(2, 3))
        hjet = hjet.series(x, 0, expected_order + 1).removeO()
        hjet += coefficient * x**expected_order / 3
        case = {**vals, gamma: threshold.subs(vals)}
        djet = d.subs(case).subs({r: 1 + x, h: hjet}).series(x, 0, expected_order + 1).removeO()
        njet = n.subs(case).subs({r: 1 + x, h: hjet}).series(x, 0, expected_order + 1).removeO()
        exact_equal(djet, coefficient * x**expected_order)
        residual = sp.expand(djet * hjet.diff(x) - njet)
        for order in range(expected_order + 1):
            exact_equal(residual.coeff(x, order))
        examples.append(
            {
                "m": str(mm),
                "k": kk,
                "delta": 0,
                "fast_H_slope": str((tr0 - 2) / 3),
                "slow_D_order": expected_order,
                "slow_D_coefficient": str(coefficient),
                "slow_H_taylor_polynomial": str(hjet),
                "undivided_residual_checked_through_order": expected_order,
            }
        )
    return {
        "trace": str(trace),
        "determinant": str(-alpha * delta),
        "normal_form_F_x": str(alpha * delta),
        "normal_form_F_y": str(trace),
        "critical_F_x2_coefficient": str(b),
        "critical_F_x3_coefficient": str(cubic),
        "k_at_vanishing_quadratic": str(k0),
        "cubic_at_vanishing_quadratic": str(cubic_k0),
        "independently_varying_C3_over_G_F_at_origin": str(alpha * shift),
        "zero_det_examples": examples,
        "node_checks": nodes,
    }


def node_checks(d, n, at, m, k, gamma, threshold, tr, alpha, r, h):
    q = sp.symbols("q", integer=True, positive=True)
    delta_q = -q * tr**2 / (alpha * (q + 1) ** 2)
    eig_s, eig_f = tr / (q + 1), q * tr / (q + 1)
    exact_equal(eig_s + eig_f, tr)
    exact_equal(eig_s * eig_f, -alpha * delta_q)
    ell2 = (eig_s.subs(q, 2) - 2) / 3
    gamma2 = threshold - delta_q.subs(q, 2)

    def d2_on_slope(z):
        return (z.diff(r, 2) + 2 * ell2 * z.diff(r, h) + ell2**2 * z.diff(h, 2)).subs(at)

    # R2 = [x^2] (D H' - N) for H=1+ell2*x.  No second-jet term
    # remains at q=2 because its multiplier is (2*lambda_s-lambda_f)=0.
    residual = ((ell2 * d2_on_slope(d) - d2_on_slope(n).subs(gamma, gamma2)) / 2).subs(m, 3)
    poly = 3 * k**3 - 4 * k**2 + 14 * k - 508
    exact_equal(residual, 2 * poly / 81)
    exact_equal(residual.subs(k, 6), R(160, 81))
    derivative = sp.Poly(poly.diff(k), k)
    if not (derivative.discriminant() < 0 and derivative.LC() > 0):
        raise AssertionError("Expected strictly increasing compatibility polynomial")
    if not (poly.subs(k, 5) < 0 < poly.subs(k, 6)):
        raise AssertionError("Expected compatible resonance root in (5,6)")
    root = sp.CRootOf(poly, 0)
    # Dissertation's node, independent of our resonance examples.
    vals = {m: R(5, 2), k: 6}
    T0, A0 = tr.subs(vals), alpha.subs(vals)
    eig_pair = [(T0 + sign * sp.sqrt(T0**2 - 8 * A0)) / 2 for sign in [-1, 1]]
    ratio = float((eig_pair[1] / eig_pair[0]).evalf())
    # At this point det=2*A0.  q*T^2/(q+1)^2 decreases for q>1.
    # Use fourth powers of positive quantities to certify the exact interval.
    exact_equal((2 * A0) ** 4, 162)
    if not ((21 * T0**2 / 22**2) ** 4 < 162 < (20 * T0**2 / 21**2) ** 4):
        raise AssertionError("Expected distinct real nonresonant dissertation node")
    return {
        "delta_q": str(delta_q),
        "integer_q_domain": "q >= 2, distinct real node",
        "q2_m3_residual_x2": str(2 * poly / 81),
        "obstructed_q2_m3_k6": {
            "delta": str(delta_q.subs({m: 3, k: 6, q: 2})),
            "residual_x2": "160/81",
        },
        "compatible_q2_m3_k_in_5_6": {"polynomial": str(poly), "k_approx": float(root.evalf())},
        "dissertation_m2p5_k6_delta_minus2": {
            "eigenvalues": [float(e.evalf()) for e in eig_pair],
            "lambda_fast_over_slow_sample": ratio,
            "lambda_fast_over_slow_certified_interval": [20, 21],
        },
    }


def jump_checks():
    """Stationary ring in the continuous-bed conservative momentum extension."""
    u, v, g, hc, h = sp.symbols("u v g hc h", positive=True)
    discharge2 = g * u * v * (u + v) / 2
    momentum = lambda depth, j2: j2 / depth + g * depth**2 / 2
    bernoulli = lambda depth, j2: j2 / (2 * depth**2) + g * depth
    exact_equal(momentum(v, discharge2), momentum(u, discharge2))
    exact_equal(bernoulli(u, discharge2) - bernoulli(v, discharge2), g * (v - u) ** 3 / (4 * u * v))
    exact_equal(
        momentum(h, g * hc**3) - momentum(hc, g * hc**3), g * (h - hc) ** 2 * (h + 2 * hc) / (2 * h)
    )

    h_minus, h_plus = R(1, 2), (sp.sqrt(65) - 1) / 4
    # Same model and anchor as the (m,k,delta)=(3,6,0) critical example;
    # do not use H=1 as either shock trace.
    m, k, gamma, c3hat = map(sp.sympify, (3, 6, R(-8, 3), R(20, 3)))
    rj = sp.Integer(1)
    p_slopes = []
    for depth in (h_minus, h_plus):
        vv, ww, s, p, _, _ = primitives(rj, depth, m, k, gamma, c3hat)
        exact_equal(depth * vv, 1)
        exact_equal(ww, 1)
        exact_equal(s ** ((m - 1) / 2) * (k * vv - p), 8)
        p_slopes.append(sp.simplify(p))
    exact_equal(momentum(h_plus, 1).subs(g, 1), momentum(h_minus, 1).subs(g, 1))
    energy_drop = ((h_plus - h_minus) ** 3 / (4 * h_minus * h_plus)).simplify()
    if not (h_minus < 1 < h_plus and energy_drop.is_positive):
        raise AssertionError("Expected ordered supercritical/subcritical traces")
    if sp.simplify(p_slopes[0] - p_slopes[1]) == 0:
        raise AssertionError("Expected a bed-slope kink, rather than a bed jump")

    rr, hh = sp.symbols("r H", positive=True)
    fields = sp.lambdify((rr, hh), primitives(rr, hh, m, k, gamma, c3hat), "numpy")
    gamma_f, c3_f = float(gamma), float(c3hat)

    def rhs(r, y):
        _, _, _, p, d, n = fields(r, y[0])
        return [n / d, p]

    endpoints = (0.995, 1.005)
    sample = []
    solns = []
    for edge, depth, sign in zip(endpoints, (h_minus, h_plus), (-1, 1), strict=True):

        def solve(tol):
            sol = solve_ivp(
                rhs,
                (1.0, edge),
                [float(depth), 0.0],
                method="DOP853",
                dense_output=True,
                rtol=tol,
                atol=tol / 100,
                max_step=0.001,
            )
            if not sol.success:
                raise AssertionError(sol.message)
            return sol.sol

        sol, ref = solve(1e-10), solve(2e-13)
        rr = np.linspace(edge, 1.0, 51)
        H, Z = ref(rr)
        vv, ww, ss, pp, dd, _ = fields(rr, H)
        if np.min(H) <= 0 or np.min(sign * dd) <= 0:
            raise AssertionError("Left and right IVPs must stay wet and nonsingular")
        tolerance_discrepancy = float(np.max(np.abs(sol(rr) - ref(rr))))
        mass_defect = float(np.max(np.abs(rr * H * vv - 1)))
        exner_defect = float(
            np.max(
                np.abs(
                    rr * ss ** float((m - 1) / 2) * (float(k) * vv - pp) + gamma_f * rr**2 / 2 - c3_f
                )
            )
        )
        if max(tolerance_discrepancy, mass_defect, exner_defect) > 1e-9:
            raise AssertionError("Local numerical patch failed consistency bounds")
        solns.append(ref)
        sample.append(
            {
                "edge": edge,
                "min_H_sampled": float(np.min(H)),
                "min_abs_D_sampled": float(np.min(np.abs(dd))),
                "mass_flux_defect": mass_defect,
                "sediment_flux_defect": exner_defect,
                "two_tolerance_depth_bed_discrepancy": tolerance_discrepancy,
            }
        )

    def source(r, sol):
        depth = sol(r)[0]
        _, w, _, p, _, _ = fields(r, depth)
        return depth * w**2 + depth**2 / 2 - r * depth * p

    def radial_flux(r, sol):
        depth = sol(r)[0]
        vv, _, _, _, _, _ = fields(r, depth)
        return r * (depth * vv**2 + depth**2 / 2)

    lo, hi = endpoints
    sl, sr = solns
    rad_def = radial_flux(hi, sr) - radial_flux(lo, sl)
    rad_def -= quad(source, lo, 1.0, args=(sl,), epsabs=1e-12, epsrel=1e-12)[0]
    rad_def -= quad(source, 1.0, hi, args=(sr,), epsabs=1e-12, epsrel=1e-12)[0]
    if abs(rad_def) > 1e-9:
        raise AssertionError(f"Integrated radial weak momentum defect {rad_def}")
    return {
        "weak_extension": "CDM-E2 (continuous bed, conservative water momentum)",
        "r_j": 1,
        "h_minus": str(h_minus),
        "h_plus": str(h_plus),
        "bed_slope_minus_plus": [str(s) for s in p_slopes],
        "water_and_sediment_normal_fluxes": [1, 8],
        "specific_energy_drop": str(energy_drop),
        "specific_energy_drop_approx": float(energy_drop.evalf()),
        "numerical_checks": sample,
        "integrated_radial_momentum_defect": float(abs(rad_def)),
        "global_matched_IBVP_or_jump_selection_proved": False,
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument(
        "--output",
        type=Path,
        default=Path(__file__).resolve().parents[1] / "logs/future_work/critical.json",
    )
    args = ap.parse_args()
    result = {
        "track": "critical",
        "scope": "anchored radial f=0 E2 and local stationary weak patch",
        "symbolic_checks": critical_points(),
        "jump_checks": jump_checks(),
        "status": "pass",
        "exact_smooth_claims_apply_to_full_E2_class": False,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print("critical: symbolic checks and local jump audit passed")


if __name__ == "__main__":
    main()
