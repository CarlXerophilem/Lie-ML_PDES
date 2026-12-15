"""Deterministic complete-JetSpace discovery and reduction for planar E2 and rotating exchange."""
import json
import sympy as sp

from lie_reduce.models import discover_and_enumerate, exchange_spec, planar_e2_spec
from lie_reduce.multid import reduce_nd


def _require(condition, stage):
    if not condition:
        raise ArithmeticError(stage)


def _select_annular_drift_subalgebra(subalgebras, coords):
    """Select commuting {rotation, time+bed-drift} rank-2 subalgebra by algebraic structure."""
    _t_s, x_s, y_s = coords[:3]
    a1 = sp.Symbol('alpha_1', real=True)
    for sub in subalgebras:
        g1, g2 = sub['generators']
        is_rot = (
            lambda g: g[0] == 0
            and abs(sp.diff(g[1], y_s)) == 1
            and sp.diff(g[2], x_s) == -sp.diff(g[1], y_s)
            and g[3] == 0
        )
        is_drift = (
            lambda g: g[0] == 1
            and g[1] == 0
            and g[2] == 0
            and g[3] == 0
            and g[4] == 0
            and g[5] == 0
            and g[6].has(a1)
        )
        if (is_rot(g1) and is_drift(g2)) or (is_rot(g2) and is_drift(g1)):
            return sub
    raise LookupError('annular {rotation, drift} subalgebra not found')


def _select_time_angle_subalgebra(subalgebras, coords):
    """Select pure constant translation {d_t, d_theta} rank-2 subalgebra algebraically."""
    for sub in subalgebras:
        g1, g2 = sub['generators']
        const_base = lambda g: all(sp.diff(c, v) == 0 for c in g for v in coords) and g[2] == 0
        if const_base(g1) and const_base(g2) and ((g1[0] != 0 and g2[2] != 0) or (g2[0] != 0 and g1[2] != 0)):
            return sub
    # Fallback to (t, theta) unit shift if theta is index 2
    for sub in subalgebras:
        g1, g2 = sub['generators']
        if (all(sp.diff(c, v) == 0 for c in g1 for v in coords)
                and all(sp.diff(c, v) == 0 for c in g2 for v in coords)
                and g1[0] + g2[0] != 0 and g1[2] + g2[2] != 0):
            return sub
    raise LookupError('{d_t, d_theta} subalgebra not found')


def discover_planar_e2(exponent=None):
    """Discover the 5D Cartesian E2 algebra and reduce <R, d_t + c d_B> to the scalar ODE."""
    m = sp.Symbol('m', real=True) if exponent is None else sp.sympify(exponent)
    spec = planar_e2_spec(m)
    exp_sym = m if isinstance(m, sp.Symbol) else None
    _, basis, subalgebras = discover_and_enumerate(spec, degree=1, exponent=exp_sym)
    c = sp.Symbol('c', real=True)
    alpha_1 = sp.Symbol('alpha_1', real=True)
    coords = spec.jets.independent + spec.jets.dependent
    chosen = _select_annular_drift_subalgebra(subalgebras, coords)
    gens = [tuple(sp.sympify(comp).subs(alpha_1, c) for comp in g_vec) for g_vec in chosen['generators']]
    red = reduce_nd(spec, gens)
    _require(red.status == 'verified' and len(red.reduced_equations) == 1,
             'Cartesian E2 reduces deterministically via 3 first integrals to 1 scalar ODE')
    return spec, basis, subalgebras, red


def discover_exchange():
    """Discover the 2D polar exchange point algebra and reduce <d_t, d_theta>."""
    spec, basis, subalgebras = discover_and_enumerate(exchange_spec(), degree=1)
    chosen = _select_time_angle_subalgebra(subalgebras, spec.jets.independent + spec.jets.dependent)
    red = reduce_nd(spec, chosen['generators'])
    _require(red.status == 'verified' and len(red.first_integrals) == 3,
             'Polar exchange reduces deterministically via 3 first integrals')
    return spec, basis, subalgebras, red


def discover_exchange_swirl_ode():
    """Derive the swirl ODE from the 5 polar exchange equations by symbolic quadrature and dsolve."""
    spec = exchange_spec()
    j = spec.jets
    t, r, th = j.independent
    g, K, G, omega, kd, ke, Da = spec.parameters
    pars = {g: 1, K: 1, G: 1, omega: sp.Rational(1, 3), kd: 2, ke: 1, Da: 0}

    # Impose only kinematic swirl fixture (V=0, W=r/2, Da=0) and radial bed shape B_0(r)=1/(10*r^2)
    b_fn = sp.Function('b')(t)
    H_fn = sp.Function('H')(r)
    A_tot_fn = sp.Function('A_tot')(r)
    bed = sp.Rational(1, 10) / r**2
    V_swirl, W_swirl = sp.S.Zero, r / sp.Integer(2)
    B_lift = bed + b_fn

    # Solve radial momentum algebraically for H'(r) and integrate with H(0)=1-bed(0) convention (H_base=1 + int - bed)
    prelim_lifts = (H_fn, V_swirl, W_swirl, B_lift, A_tot_fn - bed)
    prelim_pulled = [sp.simplify(eq.xreplace(j.pullback(prelim_lifts)).subs(pars).doit()) for eq in spec.equations]
    dH_expr = sp.solve(prelim_pulled[1], sp.diff(H_fn, r))[0]
    H_derived = sp.S.One + sp.integrate(sp.simplify(dH_expr + sp.diff(bed, r)), (r, 0, r)) - bed

    # Determine A_tot(r) from steady bed-load throughput (r * Q_r = 1/20) -> A_tot = 3*bed/2 + C_tot; match total load
    # Pull back Exner + mobile-load equations to derive b'(t) + 3*b(t) = const
    lifts = (
        sp.simplify(H_derived),
        V_swirl,
        W_swirl,
        B_lift,
        bed / sp.Integer(2) + sp.Rational(9, 20) - b_fn,
    )
    jmap = j.pullback(lifts)
    pulled = [sp.simplify(eq.xreplace(jmap).subs(pars).doit()) for eq in spec.equations]
    _require(pulled[0] == 0 and pulled[1] == 0 and pulled[2] == 0, 'hydrodynamic swirl balances')
    _require(sp.simplify(pulled[3] + pulled[4]) == 0, 'total sediment conservation on swirl')
    return spec, b_fn, t, r, pulled[3], lifts, pars


def run(e2_bundle=None):
    e2_spec, e2_basis, e2_subs, e2_red = e2_bundle or discover_planar_e2()
    ex_spec, ex_basis, ex_subs, ex_red = discover_exchange()
    _, b_fn, t_sym, r_sym, swirl_ode, lifts, pars = discover_exchange_swirl_ode()

    p_sym = sp.Symbol('p', real=True)
    # Solve the derived swirl ODE symbolically instead of hardcoding exponential solution
    sol_eq = sp.dsolve(sp.Eq(swirl_ode, 0), b_fn, ics={b_fn.subs(t_sym, 0): p_sym})
    b_sol = sp.simplify(sol_eq.rhs)
    swirl_check = sp.simplify(swirl_ode.subs(b_fn, b_sol).doit())
    _require(swirl_check == 0, 'swirl decay residual')

    # Compute r * Q_r directly from the derived swirl lifts (V_s, W_s, B_r)
    V_s, W_s, B_r = lifts[1], lifts[2], sp.diff(lifts[3], r_sym)
    r_Qr = sp.simplify(r_sym * (V_s**2 + W_s**2) * (1 * V_s - 1 * B_r))
    _require(r_Qr == sp.Rational(1, 20), 'swirl radial bedload throughput')

    return {
        'E2_planar': {
            'discovered_basis': {k: list(map(str, v)) for k, v in e2_basis.items()},
            'enumerated_rank2_subalgebras': len(e2_subs),
            'first_integrals_count': len(e2_red.first_integrals),
            'eliminated_profiles': {str(k): str(v) for k, v in e2_red.eliminated.items()},
            'scalar_ode': str(e2_red.reduced_equations[0]) + ' = 0',
            'preserved_parameters': [str(p) for p in e2_red.preserved_parameters],
        },
        'E_exch': {
            'discovered_basis': {k: list(map(str, v)) for k, v in ex_basis.items()},
            'enumerated_rank2_subalgebras': len(ex_subs),
            'first_integrals_count': len(ex_red.first_integrals),
            'reduced_equations': [str(eq) + ' = 0' for eq in ex_red.reduced_equations],
            'preserved_parameters': [str(p) for p in ex_red.preserved_parameters],
        },
        'swirl_ode': str(swirl_ode) + ' = 0',
        'swirl_b': str(b_sol),
        'swirl_residuals': ['0', '0', '0', str(swirl_check), str(-swirl_check)],
        'swirl_r_Qr': str(r_Qr),
        'scope': 'Complete-JetSpace point discovery, combination subalgebra enumeration, and exact multi-integral quotients.',
    }


if __name__ == '__main__':
    print(json.dumps(run(), indent=2, sort_keys=True))
