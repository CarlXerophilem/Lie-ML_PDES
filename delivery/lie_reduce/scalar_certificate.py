"""Algorithmic prolongation and uniform Hessian-elimination rows for the scalar SVE pair.

No hardcoded intermediate coefficient tables (`stage_0`): uniform single-power jet rows are
discovered dynamically from the cleared prolonged residual across all real m >= 1.
"""
from collections import defaultdict
from itertools import combinations
from functools import lru_cache

import sympy as sp

from .lagrangian_gate import derive_1d_lagrangian_scalar

t, s, y = sp.symbols('t s phi', real=True)
p, q, g, k = sp.symbols('p q g kappa', positive=True)
m = sp.Symbol('m', real=True)  # Claim domain is assessed as m >= 1 below.
a, b, c, d, e, f, h = sp.symbols('a b c d e f h', real=True)
T, X, U = [sp.Function(k0)(t, s, y) for k0 in ('tau', 'xi', 'eta')]
A, C = [sp.Function(k0)(t) for k0 in ('A', 'C')]
J = {(0, 0): y, (1, 0): p, (0, 1): q, (2, 0): a, (1, 1): b,
     (0, 2): c, (3, 0): d, (2, 1): e, (1, 2): f, (0, 3): h}


def D(F, i):
    return (sp.diff(F, (t, s)[i])
            + sum(sp.diff(F, v) * J[I[0] + (i == 0), I[1] + (i == 1)]
                  for I, v in J.items() if sum(I) < 3))


def jet_coeffs():
    eta = {(0, 0): U}
    for I in tuple(J)[1:]:
        i = int(I[0] == 0)
        K = I[0] - (i == 0), I[1] - (i == 1)
        eta[I] = sp.expand(D(eta[K], i) - J[K[0] + 1, K[1]] * D(T, i)
                           - J[K[0], K[1] + 1] * D(X, i))
    return eta


def exact_zero(expr):
    assert sp.expand(expr) == 0, expr


def _split_p_powers(expr):
    """Split a coefficient into {(alpha, beta): coeff_factor} for p^(alpha*m + beta)."""
    powers = defaultdict(lambda: sp.S.Zero)
    for term in sp.Add.make_args(sp.expand(expr)):
        exponent = sp.Poly(term.as_powers_dict().get(p, 0), m)
        alpha, beta = exponent.nth(1), exponent.nth(0)
        assert exponent.degree() <= 1 and alpha in (0, 1) and beta.is_Integer
        powers[alpha, beta] += term / p**(alpha * m + beta)
    return {pair: sp.expand(v) for pair, v in powers.items() if sp.expand(v) != 0}


def check(model, eta):
    if not __debug__:
        raise RuntimeError("run without -O: certificate checks use assertions")
    if model not in ("P", "L"):
        raise ValueError(model)
    # Derive the scalar operator from Gate 0 (Eulerian -> Lagrangian 1-form pullback)
    derived = derive_1d_lagrangian_scalar(
        flux_expr=None,
        include_advection_correction=(model == "L"),
        exponent=m,
        with_slope_dependence=False,
    )
    spec = derived['spec']
    j_spec = spec.jets
    jet_sub = {j_spec.jet(0, *ij): sym for ij, sym in J.items()}
    jet_sub.update({
        j_spec.independent[0]: t,
        j_spec.independent[1]: s,
        j_spec.dependent[0]: y,
    })
    for p_sym in spec.parameters:
        if p_sym.name == 'g':
            jet_sub[p_sym] = g
        elif p_sym.name == 'kappa':
            jet_sub[p_sym] = k
        elif p_sym.name == 'm':
            jet_sub[p_sym] = m
    delta = sp.expand(derived['scalar_equation'].xreplace(jet_sub))
    restriction = -delta.subs(d, 0) / q
    prolonged = sum(eta[I] * sp.diff(delta, v) for I, v in J.items())
    Q = 4 if model == 'P' else 5
    cleared = sp.expand(p**3 * q**Q * sp.expand(prolonged.subs(d, restriction)))
    keys = (a, b, c, e, f, h, q)
    rows = sp.Poly(cleared, *keys)

    support, witnesses = set(), defaultdict(list)
    term_count = 0
    for jets_q, coeff in rows.terms():
        powers = _split_p_powers(coeff)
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
            assert set(powers) >= {(0, 6), (1, 1)}
            assert all(powers[ab].subs(m, 5) != 0 for ab in ((0, 6), (1, 1)))
    assert set(witnesses) == {1, 2, 3, 4, 5}
    assert term_count == (140 if model == 'P' else 153)
    assert len(rows.terms()) == (47 if model == 'P' else 52)

    # Algorithmic uniform elimination (no hardcoded stage_0 rows):
    # Isolate every term (alpha, beta) in a jet-q group that cannot collide on m >= 1.
    def _isolated_terms(powers_dict):
        out = []
        for (a1, b1), val in powers_dict.items():
            collides = any(
                a1 != a2 and (b2 - b1) / (a1 - a2) >= 1
                for (a2, b2) in powers_dict
            )
            if not collides:
                out.append(val)
        return out

    active_vars = {T: (t, s, y), X: (t, s, y), U: (t, s, y)}
    expr_cur = cleared
    for _ in range(10):
        poly_cur = sp.Poly(sp.expand(expr_cur), *keys)
        forced_rules = {}
        for _, coeff in poly_cur.terms():
            powers = _split_p_powers(coeff)
            for single_coeff in _isolated_terms(powers):
                derivs = sorted(single_coeff.atoms(sp.Derivative), key=lambda drv: drv.derivative_count)
                if len(derivs) == 1:
                    drv = derivs[0]
                    if drv.derivative_count == 1 and isinstance(drv.expr, sp.Function):
                        forced_rules[drv] = 0
        if not forced_rules:
            break
        for drv in forced_rules:
            fn = drv.expr
            var = drv.variables[0]
            if fn in active_vars and var in active_vars[fn]:
                new_args = tuple(v for v in active_vars[fn] if v != var)
                active_vars[fn] = new_args
                new_fn = fn.func(*new_args) if new_args else sp.Symbol(fn.func.__name__ + '_0')
                expr_cur = sp.expand(expr_cur.xreplace({fn: new_fn}).doit())

    # After uniform first-partial elimination, T depends only on (t), X only on (s), U only on (t, y) (or (y) for L)
    assert active_vars[T] == (t,) and active_vars[X] == (s,) and set(active_vars[U]) <= {t, y}

    # Verify affine U = A(t)*y + C(t) and m-stratification algebraically from surviving rows
    T0, X0 = T.func(t), X.func(s)
    U0 = U.func(*active_vars[U]) if active_vars[U] else sp.Symbol('eta_0')
    subs = {T: T0, X: X0, U: U0}
    poly_sub = sp.Poly(sp.expand(cleared.xreplace(subs).doit()), *keys)
    # Find single-power row isolating 3*U_y - 2*T_t - X_s = 0 (at f*q^(Q-2))
    scale_row = sp.expand(poly_sub.coeff_monomial(f * q**(Q - 2)))
    assert scale_row != 0
    assert sp.simplify(sp.diff(scale_row, U0.diff(y)) - 3 * g * p**3) == 0

    # Impose affine U = A(t)*y + C(t) and eliminate xi'(s) from scale_row
    subs[U] = A * y + C
    xi_prime_sol = sp.solve(scale_row.xreplace({U0: A * y + C}).doit(), X0.diff(s))[0]
    poly_aff = sp.Poly(sp.expand(cleared.xreplace(subs).doit()), *keys)
    a_row = sp.expand(poly_aff.coeff_monomial(a * q**(Q + 1)))
    assert a_row != 0 and sp.diff(a_row, A.diff(t)) != 0 and sp.diff(a_row, T0.diff(t, 2)) != 0
    f_terms = _split_p_powers(poly_aff.coeff_monomial(f * q**(Q - 1)).subs(X0.diff(s), xi_prime_sol))
    assert (1, 2) in f_terms and (1, 1) in f_terms
    assert sp.factor(f_terms[1, 2]).has(m - 3) and sp.factor(f_terms[1, 1]).has(m - 1)
    if model == 'P':
        b_row = sp.expand(poly_aff.coeff_monomial(b * q**Q).subs({A.diff(t): 0, A.diff(t, 2): 0, T0.diff(t, 2): 0}))
        exact_zero(b_row - p**3 * sp.diff(C, t, 2))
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
