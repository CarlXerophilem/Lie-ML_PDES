"""Independent exact witnesses for the compact-dissertation quality review."""

import json
import platform

import sympy as s


def rank_counterexample():
    """Regular evolution u_t=u**m-1 on u>0, affine in (t,u), no x component."""
    m, t, u = s.symbols("m t u", positive=True)
    a, b, c, d, e, f = coeff = s.symbols("a b c d e f")
    tau, eta = a + b * t + c * u, d + e * t + f * u
    F = u**m - 1
    Dt = lambda v: s.diff(v, t) + F * s.diff(v, u)
    on_shell = eta.diff(t) + F * eta.diff(u) - F * Dt(tau) - eta * F.diff(u)
    split = [-c, -m * e, -m * d, e - f + b - c, f - b + 2 * c - m * f]
    powers = [u ** (2 * m), t * u ** (m - 1), u ** (m - 1), s.Integer(1), u**m]
    assert s.simplify(s.expand(on_shell - s.Add(*(v * w for v, w in zip(split, powers))))) == 0
    M = s.Matrix(split).jacobian(coeff)
    determinant = s.factor(M[:, 1:].det())
    assert determinant in (m**3, -(m**3))
    true_rows = s.Poly(on_shell.subs(m, 1), t, u).coeffs()
    M1 = s.Matrix(true_rows).jacobian(coeff)
    assert M1.rank() == 4
    special = on_shell.subs({m: 1, a: 0, b: 0, c: 0, d: -1, e: 0, f: 1})
    assert s.simplify(special) == 0
    return {
        "equation": "u_t = u**m - 1",
        "original_exponents": ["0", "m"],
        "generic_minor_without_roots_on_m_ge_1": str(determinant),
        "generic_rank_m_gt_1": 5,
        "specialized_rank_m_eq_1": 4,
        "extra_generator_m_eq_1": "(u-1) d/du",
    }


def saddle_majorant_counterexample():
    """Pointwise controls do not imply the claimed coefficient-norm ball bound."""
    r, q = s.symbols("r q", real=True)
    psi = s.chebyshevt(5, r) / 2
    assert s.expand(psi) == 8 * r**5 - 10 * r**3 + s.Rational(5, 2) * r
    # |T'_5(r)| <= 25 suffices but not for the required small bound.
    # T_5(r)/r is 16s^2 - 20s + 5 with s=r^2 in [0,1], extrema 5, 1, -5/4.
    z = s.Symbol("z", real=True)
    polynomial = 16 * z * z - 20 * z + 5
    z_mid = s.solve(polynomial.diff(z), z)[0]
    pointwise_bound = max(abs(polynomial.subs(z, t)) for t in (0, 1, z_mid)) / 2
    assert pointwise_bound == s.Rational(5, 2)
    Tzero = s.integrate(q * psi.subs(r, q * r), (q, 0, 1))
    norm = sum(abs(t) for t in s.Poly(Tzero, r).coeffs())
    assert norm == s.Rational(167, 42) and norm > 1 and pointwise_bound / 3 < 1
    return {
        "parameters": {"b": 2, "R": 1, "Rw": 1, "K0": str(pointwise_bound), "L": 0},
        "stated_self_mapping_bound": str(pointwise_bound / 3),
        "actual_norm_of_image_of_zero": str(norm),
    }


def material_and_laurent():
    t, x = s.symbols("t x", real=True)
    g, w = s.symbols("g w", positive=True)
    phi = t + x + x**3 / 6
    A = phi.diff(x) * phi.diff(t, 2) - g * phi.diff(x, 2) / phi.diff(x) ** 2
    Tm = phi.diff(t, x) / phi.diff(x)
    P = A.diff(t) - Tm.diff(x)
    L = P - (phi.diff(t) * A / phi.diff(x)).diff(x)
    assert (
        P == 0 and s.cancel(L - 8 * g * (2 - 5 * x * x) / (2 + x * x) ** 4) == 0 and L.subs(x, 0) == g
    )
    p = w / x**2
    A_s = s.expand(2 * x * p * p + 4 * x * x * p * p.diff(x) - g * p.diff(x) / (p * p))
    J_s = s.expand(8 * x * x * p * (p + x * p.diff(x)))
    assert s.expand(-2 * A_s - s.Rational(3, 4) * J_s.diff(x)) == -4 * g * x / w
    return {
        "material_witness_E_L_at_s_zero": str(L.subs(x, 0)),
        "leading_power_cancelled_in_cubic_reduced_eq": -3,
        "leading_A_sigma": str(A_s),
        "leading_J_sigma_prime": str(J_s.diff(x)),
    }


def swirl_specialization():
    """Compare the continued throughflow formulas with the prescribed swirl bowl."""
    r, f, G, g, H = s.symbols("r f G g H", positive=True)
    m, c, K, C1, C2, C3 = s.symbols("m c K C1 C2 C3", real=True)
    V, W, qr = C1 / (r * H), C2 / r - f * r / 2, C3 / r - c * r / 2
    S = V**2 + W**2
    PZ = (K * V - qr * S ** (-(m - 1) / 2)) / G
    D = g * H - V**2
    N = H * (S / r + f * W - g * PZ)
    zero_flow = {C1: 0, C2: 0, C3: 0}
    bowl_slope = c * r ** (2 - m) / (2 * G * (f / 2) ** (m - 1))
    assert s.powsimp(s.simplify(PZ.subs(zero_flow) - bowl_slope)) == 0
    assert s.simplify(D.subs(zero_flow) - g * H) == 0
    assert s.simplify((N / D + PZ).subs(zero_flow) + f**2 * r / (4 * g)) == 0
    W_prescribed = s.Function("W")(r)
    theta_balance = V * s.diff(r * W_prescribed + f * r**2 / 2, r)
    assert theta_balance.subs(C1, 0) == 0
    return {
        "zero_throughflow_matches_bowl": True,
        "azimuthal_balance_does_not_determine_swirl_at_V_zero": True,
    }


def main():
    print(
        json.dumps(
            {
                "python": platform.python_version(),
                "sympy": s.__version__,
                "general_rank_lemma": rank_counterexample(),
                "pointwise_vs_majorant": saddle_majorant_counterexample(),
                "material_and_laurent": material_and_laurent(),
                "swirl_specialization": swirl_specialization(),
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
