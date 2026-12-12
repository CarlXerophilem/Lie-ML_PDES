"""Independent prolongation and uniform Hessian-elimination rows for the scalar SVE pair."""

from collections import defaultdict
from itertools import combinations
from functools import lru_cache

import sympy as sp

t, s, y = sp.symbols('t s phi', real=True)
p, q, g, k = sp.symbols('p q g kappa', positive=True)
m = sp.Symbol('m', real=True)  # Claim domain is assessed as m >= 1 below.
a, b, c, d, e, f, h = sp.symbols('a b c d e f h', real=True)
T, X, U = [sp.Function(k0)(t, s, y) for k0 in ('tau', 'xi', 'eta')]
A, C = [sp.Function(k0)(t) for k0 in ('A', 'C')]
J = {
    (0, 0): y,
    (1, 0): p,
    (0, 1): q,
    (2, 0): a,
    (1, 1): b,
    (0, 2): c,
    (3, 0): d,
    (2, 1): e,
    (1, 2): f,
    (0, 3): h,
}


def D(F, i):
    return sp.diff(F, (t, s)[i]) + sum(
        sp.diff(F, v) * J[I[0] + (i == 0), I[1] + (i == 1)] for I, v in J.items() if sum(I) < 3
    )


def jet_coeffs():
    eta = {(0, 0): U}
    for I in tuple(J)[1:]:
        i = int(I[0] == 0)
        K = I[0] - (i == 0), I[1] - (i == 1)
        eta[I] = sp.expand(D(eta[K], i) - J[K[0] + 1, K[1]] * D(T, i) - J[K[0], K[1] + 1] * D(X, i))
    return eta


def exact_zero(expr):
    assert sp.expand(expr) == 0, expr


def check(model, eta):
    if not __debug__:
        raise RuntimeError("run without -O: certificate checks use assertions")
    if model not in ("P", "L"):
        raise ValueError(model)
    amplitude = q * a - g * c / q**2
    delta = D(amplitude, 0) - g * m * k * D(p ** (m - 1) * b / q, 1)
    if model == 'L':
        delta -= D(p * amplitude / q, 1)
    restriction = -delta.subs(d, 0) / q
    prolonged = sum(eta[I] * sp.diff(delta, v) for I, v in J.items())
    Q = 4 if model == 'P' else 5
    cleared = sp.expand(p**3 * q**Q * sp.expand(prolonged.subs(d, restriction)))
    keys = (a, b, c, e, f, h, q)
    rows = sp.Poly(cleared, *keys)
    support, witnesses = set(), defaultdict(list)
    term_count = 0
    for jets_q, coeff in rows.terms():
        powers = defaultdict(lambda: sp.S.Zero)
        for term in sp.Add.make_args(sp.expand(coeff)):
            exponent = sp.Poly(term.as_powers_dict().get(p, 0), m)
            alpha, beta = exponent.nth(1), exponent.nth(0)
            assert exponent.degree() <= 1 and alpha in (0, 1) and beta.is_Integer
            powers[alpha, beta] += term / p ** (alpha * m + beta)
        powers = {pair: sp.expand(v) for pair, v in powers.items() if sp.expand(v) != 0}
        assert all(not v.has(p) for v in powers.values())
        support.update(powers)
        term_count += len(powers)
        for (alpha, beta), (alpha2, beta2) in combinations(powers, 2):
            if alpha == alpha2:
                continue
            collision = (beta2 - beta) / (alpha - alpha2)
            if collision >= 1:
                witnesses[collision].append((jets_q, (alpha, beta), (alpha2, beta2)))
        if jets_q == (0, 1, 0, 0, 0, 0, Q):
            exact_zero(powers[0, 6] - (-1 if model == 'P' else 3) * sp.diff(T, y, y))
            exact_zero(powers[1, 1] + 2 * g * k * m * (m - 1) * (sp.diff(U, y, t) - sp.diff(X, s, t)))
            assert all(powers[ab].subs(m, 5) != 0 for ab in ((0, 6), (1, 1)))
    assert set(witnesses) == {1, 2, 3, 4, 5}
    assert term_count == (140 if model == 'P' else 153)
    assert len(rows.terms()) == (47 if model == 'P' else 52)
    # Exact rows of the same cleared residual, keeping all powers of p as functions.
    # Their vanishing gives projectability/separation without any p^m splitting.
    if model == 'P':
        stage_0 = {
            a * a * q**5: -4 * p**3 * sp.diff(T, y),
            a * a * q**4: -(p**3) * sp.diff(T, s),
            e * q**5: -3 * p**3 * (p * sp.diff(X, y) + sp.diff(X, t)),
            b * c: 8 * g * p**3 * (p * sp.diff(T, s) - sp.diff(U, s)),
        }
    else:
        stage_0 = {
            a * a * q**6: -3 * p**3 * sp.diff(T, y),
            a * c * q**2: -3 * g * p**3 * sp.diff(T, s),
            e * q**6: -2 * p**3 * (p * sp.diff(X, y) + sp.diff(X, t)),
            e * q**4: 2 * g * k * m * p ** (m + 2) * sp.diff(T, s)
            + 2 * g * p**3 * sp.diff(T, y)
            + p**4 * sp.diff(U, s),
            e * q**5: 2 * g * k * m * p ** (m + 2) * sp.diff(T, y) - p**3 * sp.diff(U, t),
        }
    for key, expected in stage_0.items():
        exact_zero(rows.coeff_monomial(key) - expected)
    T0, X0, U0 = T.func(t), X.func(s), U.func(t, y)
    subs = {T: T0, X: X0, U: U0}
    exact_zero(
        rows.coeff_monomial(f * q ** (Q - 2)).xreplace(subs).doit()
        - g * p**3 * (3 * sp.diff(U0, y) - 2 * sp.diff(T0, t) - sp.diff(X0, s))
    )
    # The previous row forces eta=A(t) phi+C(t), xi''=0, and 3A'=2tau''.
    subs[U] = A * y + C
    weight = 4 if model == 'P' else 3
    exact_zero(
        rows.coeff_monomial(a * q ** (Q + 1)).xreplace(subs).doit()
        - p**3 * (weight * sp.diff(A, t) - 3 * sp.diff(T0, t, t))
    )
    # Thus A'=tau''=xi''=0; the first-order p-polynomial below is multiplied by a nonzero p power.
    exact_zero(
        rows.coeff_monomial(f * q ** (Q - 1)).xreplace(subs).doit()
        + g
        * k
        * m
        * p ** (m + 1)
        * ((m - 3) * p * (A - sp.diff(T0, t)) + (m - 1) * (y * sp.diff(A, t) + sp.diff(C, t)))
    )
    if model == 'P':
        row = rows.coeff_monomial(b * q**Q).xreplace(subs).doit()
        trivial = {sp.diff(A, t): 0, sp.diff(A, t, t): 0, sp.diff(T0, t, t): 0}
        exact_zero(row.xreplace(trivial) - p**3 * sp.diff(C, t, t))
    return {
        'term_count': term_count,
        'group_count': len(rows.terms()),
        'support': tuple(sorted(support)),
        'unrestricted_resonances': tuple(sorted(witnesses)),
        'm5_groups': witnesses[5],
    }


@lru_cache(maxsize=2)
def verify_uniform_rows(model):
    return check(model, jet_coeffs())
