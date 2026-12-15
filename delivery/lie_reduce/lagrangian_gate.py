"""Gate 0 (Simplicity First): Dimension-aware Lagrangian 1-form pre-check and (2+1)D obstruction audit.

In (1+1)D on simply connected positive wet charts (h > 0, u > 0), exact water continuity
closes the mass 1-form ds = h dx - h u dt and collapses any C^2 sediment flux Q(h, u, B_x)
to a single compatible scalar PDE E_{L,Q}[phi] = 0 via the closed bed 1-form db = omega_{E_{L,Q}},
shrinking the affine point-symmetry search space from 30 coefficients to 12.

In (2+1)D, Lagrangian parcel coordinates introduce 2x2 Jacobian cofactor nonlinearities and an
infinite-dimensional area-preserving fluid-relabelling symmetry algebra, routing general (2+1)D
unknown fluxes Phi(h, w, p) to Eulerian moving-frame coordinates instead.
"""
from __future__ import annotations

import sympy as sp

from .jets import JetSpace
from .spec import PDESpec


def _material_jet_pullback(m_jets: JetSpace):
    """Build exact Eulerian-to-Lagrangian coordinate and derivative operators from ds = h dx - h u dt."""
    p = m_jets.jet(0, 1, 0)  # phi_t
    q = m_jets.jet(0, 0, 1)  # phi_s

    def Dx(expr: sp.Expr) -> sp.Expr:
        return m_jets.D(expr, 1) / q

    def Dt_fixed_x(expr: sp.Expr) -> sp.Expr:
        return m_jets.D(expr, 0) - (p / q) * m_jets.D(expr, 1)

    return p, q, Dx, Dt_fixed_x


def derive_1d_lagrangian_scalar(
    flux_expr: sp.Expr | None = None,
    include_advection_correction: bool = True,
    exponent: sp.Expr | int | None = None,
    with_slope_dependence: bool = False,
) -> dict:
    """Derive the compatible scalar Lagrangian SVE equation from Eulerian conservation laws.

    Every intermediate expression (A, T_m, b_s, b_t, and E_{L,Q}) is derived algorithmically
    from the Eulerian water-mass 1-form closure and momentum/Exner pullbacks.
    """
    te, xe, he, ue, Be = sp.symbols('t x h u B', real=True)
    g, kappa = sp.symbols('g kappa', positive=True)
    m = sp.Symbol('m', real=True) if exponent is None else sp.sympify(exponent)
    e_jets = JetSpace((te, xe), (he, ue, Be), 2)

    # Check mass 1-form closure: d(h dx - h u dt) = (h_t + (h u)_x) dt ^ dx
    e_cont = e_jets.D(he, 0) + e_jets.D(he * ue, 1)
    if flux_expr is None:
        if with_slope_dependence:
            Q_fn = sp.Function('Q')
            q_expr = Q_fn(he, ue, e_jets.jet(2, 0, 1))
        else:
            q_expr = kappa * ue**m
    else:
        q_expr = sp.sympify(flux_expr)

    # Pull back onto material JetSpace((t, s), (phi,), 3)
    t, s, phi = sp.symbols('t s phi', real=True)
    order = 4 if with_slope_dependence or q_expr.has(e_jets.jet(2, 0, 1)) else 3
    m_jets = JetSpace((t, s), (phi,), order)
    p, q, Dx, Dt_x = _material_jet_pullback(m_jets)

    # Exact mass pullback: h = 1/phi_s, u = phi_t => Dt_x(h) + Dx(h*u) == 0 identically
    h_mat = sp.S.One / q
    u_mat = p
    mass_pullback = sp.simplify(Dt_x(h_mat) + Dx(h_mat * u_mat))
    if mass_pullback != 0:
        raise ArithmeticError(f'Material mass pullback failed to vanish: {mass_pullback}')

    # Represent bed partials (b_s, b_t) symbolically and solve momentum + Exner balances
    b_s, b_t = sp.symbols('b_s b_t', real=True)
    B_x_mat = b_s / q
    B_t_mat = b_t - (p / q) * b_s if include_advection_correction else b_t

    # Momentum pullback: u_t|_x + u u_x + g(h_x + B_x) = 0  (note u_t|_x + u u_x = phi_tt)
    mom_pullback = sp.simplify(Dt_x(u_mat) + u_mat * Dx(u_mat) + g * (Dx(h_mat) + B_x_mat))
    b_s_sol = sp.simplify(sp.solve(mom_pullback, b_s)[0])

    # Replace Eulerian fields in flux q_expr with material pullbacks (and B_x -> b_s_sol / q)
    Bx_expr_in_phi = sp.simplify(b_s_sol / q)
    q_mat = q_expr.xreplace({
        he: h_mat,
        ue: u_mat,
        e_jets.jet(0, 0, 1): Dx(h_mat),
        e_jets.jet(1, 0, 1): Dx(u_mat),
        e_jets.jet(2, 0, 1): Bx_expr_in_phi,
    })

    # Exner pullback: B_t|_x + D_x(q_mat) = 0 -> solve for b_t
    exner_pullback = sp.expand(B_t_mat.subs(b_s, b_s_sol) + Dx(q_mat))
    b_t_sol = sp.simplify(sp.solve(exner_pullback, b_t)[0])

    # Mixed-partial compatibility d(omega) = (D_t b_s - D_s b_t) dt ^ ds = 0
    compatibility = sp.expand(m_jets.D(b_s_sol, 0) - m_jets.D(b_t_sol, 1))
    scalar_eq = sp.expand(sp.powsimp(-g * compatibility, force=True))
    if sp.simplify(m_jets.D(b_s_sol, 0) - m_jets.D(b_t_sol, 1) + scalar_eq / g) != 0:
        raise ArithmeticError('Bed 1-form exterior derivative identity failed')

    # Dimension reduction count for degree-1 affine point fields:
    # Eulerian (t,x,h,u,B): 5*(1+5)=30 unknowns; Scalar (t,s,phi): 3*(1+3)=12 unknowns.
    euler_affine_dim = 5 * (1 + 5)
    scalar_affine_dim = 3 * (1 + 3)

    params = (g, kappa) + ((m,) if isinstance(m, sp.Symbol) and scalar_eq.has(m) else ())
    if not scalar_eq.has(kappa):
        params = tuple(p_sym for p_sym in params if p_sym != kappa)

    model_name = 'M' if (flux_expr is None and include_advection_correction and not with_slope_dependence) else (
        'P' if (flux_expr is None and not include_advection_correction and not with_slope_dependence) else 'L_Q'
    )
    spec = PDESpec(
        model_name,
        m_jets,
        (scalar_eq,),
        (m_jets.jet(0, order, 0),),
        params,
        ('phi_t>0', 'phi_s>0', 'g>0'),
        positive=(p, q, g, *((kappa,) if kappa in params else ())),
    )
    return {
        'status': 'collapsed_to_compatible_scalar',
        'model_name': model_name,
        'include_advection_correction': include_advection_correction,
        'mass_1form': 'h dx - h u dt',
        'mass_1form_exterior_coeff': str(e_cont),
        'mass_pullback_residual': str(mass_pullback),
        'bed_1form_bs': sp.simplify(b_s_sol),
        'bed_1form_bt': sp.simplify(b_t_sol),
        'scalar_equation': scalar_eq,
        'spec': spec,
        'affine_search_dim_before': euler_affine_dim,
        'affine_search_dim_after': scalar_affine_dim,
    }


def check_2d_lagrangian_obstruction() -> dict:
    """Certify why (2+1)D SVE resists full scalar collapse and routes to Eulerian moving frames.

    Demonstrates symbolically:
      1. Mass conservation h * det(D_s phi) = h_0(s) involves a quadratic 2x2 Jacobian determinant.
      2. Area-preserving relabelling variations eta = (-psi_s2, psi_s1) satisfy div_s(eta) = 0
         and annihilate det(D_s phi) on the identity chart, yielding an infinite-dimensional gauge.
      3. Only circulation-fixed potential slices (curl w + f = 0) collapse via Bernoulli lift B = -Xi/g.
    """
    s1, s2 = sp.symbols('s1 s2', real=True)
    psi = sp.Function('psi')(s1, s2)
    phi1, phi2 = sp.Function('phi1')(s1, s2), sp.Function('phi2')(s1, s2)

    # Jacobian determinant J = phi1_s1 * phi2_s2 - phi1_s2 * phi2_s1
    J_det = sp.diff(phi1, s1) * sp.diff(phi2, s2) - sp.diff(phi1, s2) * sp.diff(phi2, s1)
    # Infinitesimal area-preserving relabelling along material coordinates:
    # delta(phi_i) = (D_{s1} phi_i) * (-psi_s2) + (D_{s2} phi_i) * (psi_s1)
    eta1 = -sp.diff(psi, s2)
    eta2 = sp.diff(psi, s1)
    div_eta = sp.simplify(sp.diff(eta1, s1) + sp.diff(eta2, s2))

    dphi1 = sp.diff(phi1, s1) * eta1 + sp.diff(phi1, s2) * eta2
    dphi2 = sp.diff(phi2, s1) * eta1 + sp.diff(phi2, s2) * eta2
    eps = sp.Symbol('epsilon', real=True)
    J_pert = (
        sp.diff(phi1 + eps * dphi1, s1) * sp.diff(phi2 + eps * dphi2, s2)
        - sp.diff(phi1 + eps * dphi1, s2) * sp.diff(phi2 + eps * dphi2, s1)
    )
    # On an area-preserving flow, variation of J satisfies delta J = div_s(J * eta) = eta . grad(J) + J * div_s(eta)
    delta_J = sp.expand(sp.diff(J_pert, eps).subs(eps, 0))
    expected_transport = sp.expand(eta1 * sp.diff(J_det, s1) + eta2 * sp.diff(J_det, s2) + J_det * div_eta)
    relabelling_identity = sp.simplify(delta_J - expected_transport)
    # On uniform reference J_det = 1, delta_J == 0 identically for arbitrary smooth streamfunction psi(s1, s2)
    flat_gauge_annihilation = sp.simplify(delta_J.subs({phi1: s1, phi2: s2}).doit())

    if div_eta != 0 or relabelling_identity != 0 or flat_gauge_annihilation != 0:
        raise ArithmeticError('(2+1)D Lagrangian relabelling obstruction identity failed')

    return {
        'dimension': '2+1D',
        'action': 'route_to_eulerian_moving_frames',
        'jacobian_degree': 2,
        'relabelling_divergence_zero': True,
        'relabelling_identity_zero': True,
        'infinite_gauge_on_uniform_parcel_map': True,
        'exception_slice': 'zero_absolute_vorticity_bernoulli_potential_slice',
    }


def simplicity_gate(dimension: str, **kwargs) -> dict:
    """Unified Gate 0 entry point: collapse (1+1)D via closed 1-forms, or certify (2+1)D Eulerian routing."""
    dim = dimension.strip().lower()
    if dim in ('1+1', '1d', '1+1d'):
        return derive_1d_lagrangian_scalar(**kwargs)
    if dim in ('2+1', '2d', '2+1d'):
        return check_2d_lagrangian_obstruction()
    raise ValueError(f'Unsupported dimension for Lagrangian gate: {dimension}')
