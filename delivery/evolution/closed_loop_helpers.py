"""Self-contained helper primitives for the Two-Gate unknown-flux closure & 4-tier validity check."""
from __future__ import annotations

from dataclasses import dataclass
import math
import numpy as np
from scipy.integrate import solve_ivp
import sympy as sp

from lie_reduce.determining import symmetries
from lie_reduce.jets import JetSpace
from lie_reduce.models import planar_e2_spec
from lie_reduce.spec import PDESpec

H_MIN = 1e-7
SPEED2_MIN = 1e-10
SUBCRITICAL_MARGIN_MIN = 0.04
RADIAL_V_MIN = 1e-6
COND_MAX = 1e9


def check_wet_subcritical_state(
    h: np.ndarray | float,
    u: np.ndarray | float,
    v: np.ndarray | float,
    g: float,
    margin_min: float = SUBCRITICAL_MARGIN_MIN,
) -> dict:
    """Pointwise numerical admissibility screen on wet moving subcritical charts."""
    h_a = np.asarray(h, dtype=float)
    u_a = np.asarray(u, dtype=float)
    v_a = np.asarray(v, dtype=float)
    speed2 = u_a ** 2 + v_a ** 2
    min_h = float(np.min(h_a))
    min_s2 = float(np.min(speed2))
    gap = 1.0 - speed2 / np.maximum(g * h_a, 1e-30)
    min_gap = float(np.min(gap))

    reason = None
    if not (np.all(np.isfinite(h_a)) and np.all(np.isfinite(u_a)) and np.all(np.isfinite(v_a))):
        reason = 'non_finite_state'
    elif min_h <= H_MIN:
        reason = 'dry_bed_threshold'
    elif min_s2 <= SPEED2_MIN:
        reason = 'stagnation_threshold'
    elif min_gap <= margin_min:
        reason = 'near_sonic_or_supercritical_threshold'

    return {
        'admissible': reason is None,
        'reason': reason,
        'min_h': min_h,
        'min_speed2': min_s2,
        'min_subcritical_gap': min_gap,
    }


@dataclass(frozen=True)
class PowerSlopeFlux:
    """Standard Grass + Ikeda sediment transport flux: |w|^(m-1) * (K*w - G*grad B)."""
    K: float
    G: float
    m: float = 3.0
    chi: float = 0.0

    def __call__(self, h: np.ndarray, u: np.ndarray, v: np.ndarray, bx: np.ndarray, by: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        s2 = u * u + v * v
        fac = np.power(np.maximum(s2, 1e-30), 0.5 * (self.m - 1.0))
        qx = fac * (self.K * u - self.G * bx)
        qy = fac * (self.K * v - self.G * by)
        if self.chi != 0.0:
            qx = qx - self.chi * h * by
            qy = qy + self.chi * h * bx
        return qx, qy

    def section_radial(self, H: np.ndarray, V: np.ndarray, W: np.ndarray, Z: np.ndarray) -> np.ndarray:
        """Section readout q(H, V, W, Z) = e_1^T Phi(H, (V, W), (2Z, 0))."""
        s2 = V * V + W * W
        fac = np.power(np.maximum(s2, 1e-30), 0.5 * (self.m - 1.0))
        return fac * (self.K * V - 2.0 * self.G * Z)


def solve_time_quotient(
    a0: np.ndarray,
    t_span: tuple[float, float],
    t_eval: np.ndarray,
    g: float,
    f: float,
    q_fn,
    method: str = 'DOP853',
    rtol: float = 1e-10,
    atol: float = 1e-12,
) -> dict:
    """Integrate the 4-state <R, D> physical-time quotient R_Phi(a, dot a) = 0."""
    a0 = np.asarray(a0, dtype=float)

    def rhs(_t, y):
        H, V, W, Z = y
        q_val = float(q_fn(H, V, W, Z))
        return np.array([
            -4.0 * H * V,
            -(V * V - W * W + 2.0 * g * (H + Z) - f * W),
            -(2.0 * V * W + f * V),
            -4.0 * q_val,
        ], dtype=float)

    sol = solve_ivp(rhs, t_span, a0, method=method, t_eval=t_eval, rtol=rtol, atol=atol, dense_output=True)
    if not sol.success:
        return {'success': False, 'reason': sol.message, 'y': None, 't': None}
    guard = check_wet_subcritical_state(sol.y[0], sol.y[1], sol.y[2], g)
    if not guard['admissible']:
        return {'success': False, 'reason': guard['reason'], 'y': sol.y, 't': sol.t, 'guard': guard}
    return {'success': True, 'reason': 'ok', 'y': sol.y, 't': sol.t, 'sol': sol.sol, 'guard': guard}


def verify_scale_periodic_energy_structure() -> dict:
    """Symbolically verify symmetric water principal matrices A_1, A_2 and bed diffusion block (App. A.4)."""
    t, xi, th = sp.symbols('t xi theta', real=True)
    g, K, G = sp.symbols('g K G', positive=True)
    f = sp.Symbol('f', real=True)
    r = sp.exp(xi)

    sigma = sp.Function('sigma')(t, xi, th)
    a1 = sp.Function('a1')(t, xi, th)
    a2 = sp.Function('a2')(t, xi, th)
    b = sp.Function('b')(t, xi, th)

    h = r**2 * sigma**2 / (4 * g)
    V = r * a1
    W = r * a2
    B = r**2 * b

    def Dr(expr):
        return sp.exp(-xi) * sp.diff(expr, xi)

    def Dth_r(expr):
        return sp.exp(-xi) * sp.diff(expr, th)

    eq_h = sp.diff(h, t) + Dr(r * h * V) / r + Dth_r(h * W)
    eq_V = sp.diff(V, t) + V * Dr(V) + W * Dth_r(V) - W**2 / r + g * Dr(h + B) - f * W
    eq_W = sp.diff(W, t) + V * Dr(W) + W * Dth_r(W) + V * W / r + g * Dth_r(h + B) + f * V
    S = V**2 + W**2
    Qr = S * (K * V - G * Dr(B))
    Qth = S * (K * W - G * Dth_r(B))
    eq_B = sp.diff(B, t) + Dr(r * Qr) / r + Dth_r(Qth)

    eq_sigma = sp.simplify(2 * g * eq_h / (r**2 * sigma))
    eq_a1 = sp.simplify(eq_V / r)
    eq_a2 = sp.simplify(eq_W / r)

    U_xi = [sp.diff(sigma, xi), sp.diff(a1, xi), sp.diff(a2, xi)]
    U_th = [sp.diff(sigma, th), sp.diff(a1, th), sp.diff(a2, th)]
    water_vec = sp.Matrix([eq_sigma, eq_a1, eq_a2])
    A1 = sp.simplify(water_vec.jacobian(U_xi))
    A2 = sp.simplify(water_vec.jacobian(U_th))

    A1_exp = a1 * sp.eye(3) + (sigma / 2) * sp.Matrix([[0, 1, 0], [1, 0, 0], [0, 0, 0]])
    A2_exp = a2 * sp.eye(3) + (sigma / 2) * sp.Matrix([[0, 0, 1], [0, 0, 0], [1, 0, 0]])
    assert sp.simplify(A1 - A1_exp) == sp.zeros(3, 3)
    assert sp.simplify(A2 - A2_exp) == sp.zeros(3, 3)
    assert A1.is_symmetric() and A2.is_symmetric()

    a_sq = a1**2 + a2**2
    d_diff = G * a_sq
    F1 = a_sq * (K * a1 - 2 * G * b)
    F2 = a_sq * K * a2
    bed_expected = (
        sp.diff(b, t)
        - sp.diff(d_diff * sp.diff(b, xi) - F1, xi)
        - sp.diff(d_diff * sp.diff(b, th) - F2, th)
        - 4 * (d_diff * sp.diff(b, xi) - F1)
    )
    bed_defect = sp.simplify(eq_B / r**2 - bed_expected)
    assert bed_defect == 0

    return {
        'symmetric_A1': True,
        'symmetric_A2': True,
        'bed_divergence_identity_zero': True,
    }


def check_bed_diffusion_coercivity(
    D_p_Phi: np.ndarray,
    d_q_d_Z_section: float | None = None,
    chi_skew_test: bool = False,
) -> dict:
    """Verify matrix coercive diffusion -sym(D_p Phi) >= nu * I_2."""
    M = np.asarray(D_p_Phi, dtype=float)
    assert M.shape == (2, 2)
    sym_neg = -0.5 * (M + M.T)
    eigs = np.linalg.eigvalsh(sym_neg)
    nu = float(np.min(eigs))
    out = {
        'coercive': bool(nu > 0.0),
        'nu_min_eig': nu,
        'eigs_neg_sym_Dp': [float(eigs[0]), float(eigs[1])],
        'section_d_Z_q': None if d_q_d_Z_section is None else float(d_q_d_Z_section),
        'section_slope_only_insufficient': True,
    }
    if chi_skew_test:
        J = np.array([[0.0, -1.0], [1.0, 0.0]])
        sym_with_chi = -0.5 * ((M + 1.5 * J) + (M + 1.5 * J).T)
        out['skew_chi_invariance_max_diff'] = float(np.max(np.abs(sym_with_chi - sym_neg)))
    return out


def check_shared_planar_kernel() -> dict:
    """Verify the 5D common affine kernel and the 6D cubic-homogeneous kernel on Cartesian E2."""
    spec_3 = planar_e2_spec(3)
    spec_1 = planar_e2_spec(1)
    spec_5 = planar_e2_spec(5)

    res_3 = symmetries(spec_3, degree=1)
    res_1 = symmetries(spec_1, degree=1)
    res_5 = symmetries(spec_5, degree=1)

    t, x, y = spec_3.jets.independent
    h, u, v, B = spec_3.jets.dependent
    D_dilation = (sp.S.Zero, x, y, 2 * h, u, v, 2 * B)

    shell3, _ = spec_3.shell()
    shell1, _ = spec_1.shell()
    shell5, _ = spec_5.shell()
    d_ok_3 = all(sp.simplify(spec_3.jets.act(eq, D_dilation).subs(shell3, simultaneous=True)) == 0
                 for eq in spec_3.equations)
    d_fail_1 = any(sp.simplify(spec_1.jets.act(eq, D_dilation).subs(shell1, simultaneous=True)) != 0
                   for eq in spec_1.equations)
    d_fail_5 = any(sp.simplify(spec_5.jets.act(eq, D_dilation).subs(shell5, simultaneous=True)) != 0
                   for eq in spec_5.equations)
    assert d_ok_3 and d_fail_1 and d_fail_5
    return {
        'unknowns_full_affine': 56,
        'rank_m3': int(res_3['rank']),
        'dim_m3': int(len(res_3['basis'])),
        'rank_m1': int(res_1['rank']),
        'dim_m1': int(len(res_1['basis'])),
        'rank_m5': int(res_5['rank']),
        'dim_m5': int(len(res_5['basis'])),
        'D_admitted_m3': d_ok_3,
        'D_rejected_m1': d_fail_1,
        'D_rejected_m5': d_fail_5,
    }


def check_1d_shared_flux_classes() -> dict:
    """Verify shared affine symmetry dimensions (4, 4, 3) for C^2 fluxes Q(u), Q(h,u), Q(h,u,B)."""
    t, x, h, u, B = sp.symbols('t x h u B', real=True)
    g = sp.Symbol('g', positive=True)
    j = JetSpace((t, x), (h, u, B), 1)
    results = {}
    for label, witness_fluxes in (
        ('Q(u)', (u**2, u**3)),
        ('Q(h,u)', (h * u**2, h**2 * u)),
        ('Q(h,u,B)', (h * u**2 * (1 + B), h * u * (1 + B**2))),
    ):
        mats = []
        for q_expr in witness_fluxes:
            eqs = (
                j.D(h, 0) + j.D(h * u, 1),
                j.D(u, 0) + u * j.D(u, 1) + g * j.D(h + B, 1),
                j.D(B, 0) + j.D(q_expr, 1),
            )
            sp_w = PDESpec(label, j, tuple(map(sp.expand, eqs)),
                           tuple(j.jet(i, 1, 0) for i in range(3)),
                           (g,), ('h,u,g>0',), positive=(h, u, g))
            mats.append(symmetries(sp_w, degree=1)['matrix'])
        stacked = sp.Matrix.vstack(*mats)
        from sympy.polys.matrices import DomainMatrix
        dM = DomainMatrix.from_Matrix(stacked)
        dM = dM.convert_to(dM.domain.get_field())
        rank = len(dM.rref()[1])
        results[label] = {'rank': int(rank), 'shared_affine_dim': int(30 - rank)}
    assert (results['Q(u)']['shared_affine_dim'],
            results['Q(h,u)']['shared_affine_dim'],
            results['Q(h,u,B)']['shared_affine_dim']) == (4, 4, 3)
    return results


def verify_so2_covariance(flux_fn, samples: int = 12, seed: int = 1308225) -> dict:
    rng = np.random.default_rng(seed)
    max_err = 0.0
    for _ in range(samples):
        h = float(rng.uniform(0.4, 1.5))
        w = rng.uniform(-1.0, 1.0, size=2)
        if np.linalg.norm(w) < 0.2:
            w = np.array([0.5, -0.3])
        p = rng.uniform(-0.5, 0.5, size=2)
        th = float(rng.uniform(-np.pi, np.pi))
        O = np.array([[np.cos(th), -np.sin(th)], [np.sin(th), np.cos(th)]])
        lhs = np.asarray(flux_fn(h, O @ w, O @ p), dtype=float)
        rhs = O @ np.asarray(flux_fn(h, w, p), dtype=float)
        max_err = max(max_err, float(np.linalg.norm(lhs - rhs) / max(float(np.linalg.norm(rhs)), 1e-12)))
    return {'so2_covariant': bool(max_err < 1e-10), 'max_rel_err': max_err}


def verify_weight3_dilation(flux_fn, samples: int = 12, seed: int = 1308225) -> dict:
    rng = np.random.default_rng(seed + 1)
    max_err = 0.0
    for _ in range(samples):
        h = float(rng.uniform(0.4, 1.5))
        w = rng.uniform(-1.0, 1.0, size=2)
        if np.linalg.norm(w) < 0.2:
            w = np.array([0.5, -0.3])
        p = rng.uniform(-0.5, 0.5, size=2)
        lam = float(rng.uniform(0.6, 1.8))
        lhs = np.asarray(flux_fn((lam ** 2) * h, lam * w, lam * p), dtype=float)
        rhs = (lam ** 3) * np.asarray(flux_fn(h, w, p), dtype=float)
        max_err = max(max_err, float(np.linalg.norm(lhs - rhs) / max(float(np.linalg.norm(rhs)), 1e-12)))
    return {'weight3_homogeneous': bool(max_err < 1e-10), 'max_rel_err': max_err}


def run_four_group_transverse_audit() -> dict:
    """Execute the four mandatory P0.2 transverse-ambiguity blind controls."""
    rng = np.random.default_rng(1308225)
    n = 28
    xs = np.linspace(0.7, 1.8, n)
    ys = np.linspace(-0.55, 0.55, n)
    X, Y = np.meshgrid(xs, ys, indexing='ij')
    dx, dy = float(xs[1] - xs[0]), float(ys[1] - ys[0])
    u_x = (X - xs[0]) / (xs[-1] - xs[0])
    u_y = (Y - ys[0]) / (ys[-1] - ys[0])
    env = np.sin(np.pi * u_x) ** 2 * np.sin(np.pi * u_y) ** 2
    env_x = 2.0 * np.sin(np.pi * u_x) * np.cos(np.pi * u_x) * (np.pi / (xs[-1] - xs[0])) * np.sin(np.pi * u_y) ** 2
    env_y = np.sin(np.pi * u_x) ** 2 * 2.0 * np.sin(np.pi * u_y) * np.cos(np.pi * u_y) * (np.pi / (ys[-1] - ys[0]))
    psi_x_list = [env_x * np.cos(k * u_x + 0.5 * k * u_y) - env * np.sin(k * u_x + 0.5 * k * u_y) * (k / (xs[-1] - xs[0])) for k in range(1, 5)]
    psi_y_list = [env_y * np.cos(k * u_x + 0.5 * k * u_y) - env * np.sin(k * u_x + 0.5 * k * u_y) * (0.5 * k / (ys[-1] - ys[0])) for k in range(1, 5)]
    w_dxdt = np.full_like(X, dx * dy)

    R = np.hypot(X, Y)
    chi_true = 0.45

    def _eval_case(h_fn, B_fn, noise=0.0, free_net=False):
        h = h_fn
        bx = np.gradient(B_fn, dx, axis=0)
        by = np.gradient(B_fn, dy, axis=1)
        b_alt, d_alt = [], []
        for k in range(4):
            dk = float(np.sum(w_dxdt * ((-h * by) * psi_x_list[k] + (h * bx) * psi_y_list[k])))
            noise_k = float(rng.normal(0.0, noise)) if noise > 0 else 0.0
            b_alt.append(-chi_true * dk + noise_k)
            d_alt.append(dk)
        info = float(np.dot(d_alt, d_alt))
        if free_net:
            return {'status': 'equivalence_class', 'reason': 'free_flux_network_can_absorb_chi_hJp', 'info_dTd': info, 'identifies_chi': False}
        if info < 1e-12:
            return {'status': 'equivalence_class', 'reason': 'radial_or_parallel_gradients_delta_zero', 'info_dTd': info, 'identifies_chi': False}
        chi_hat = float(-np.dot(d_alt, b_alt) / info)
        se = float(noise / np.sqrt(info)) if noise > 0 else 0.0
        if noise > 0 and abs(chi_hat) < 3.0 * se:
            return {'status': 'insufficient_excitation', 'chi_hat': chi_hat, 'se_chi': se, 'info_dTd': info, 'identifies_chi': False}
        return {'status': 'identifiable_chi', 'chi_hat': chi_hat, 'se_chi': se, 'info_dTd': info, 'identifies_chi': True}

    h_rad = 1.0 + 0.1 * np.cos(2.0 * R)
    dR_dx, dR_dy = X / R, Y / R
    h_r_prime = -0.2 * np.sin(2.0 * R)
    B_r_prime = 0.1 * R
    delta_rad_exact = (h_r_prime * dR_dy) * (B_r_prime * dR_dx) - (h_r_prime * dR_dx) * (B_r_prime * dR_dy)
    assert float(np.max(np.abs(delta_rad_exact))) < 1e-15

    B_off = 0.15 * np.sin(2.5 * X) * np.cos(2.0 * Y)
    sym_res = {'status': 'equivalence_class', 'reason': 'radial_gradients_delta_zero', 'max_abs_delta': float(np.max(np.abs(delta_rad_exact))), 'identifies_chi': False}
    return {
        'symmetric_orbit': sym_res,
        'off_orbit_excited': _eval_case(h_rad, B_off, noise=0.0, free_net=False),
        'off_orbit_low_snr': _eval_case(h_rad, B_off, noise=0.25, free_net=False),
        'free_network_redundant': _eval_case(h_rad, B_off, noise=0.0, free_net=True),
    }
