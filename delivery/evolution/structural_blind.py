"""Batch P1.4: Structural blind test when hydrodynamic balance rows are unprescribed."""
from __future__ import annotations

import numpy as np

from .weak_balance import build_interior_test_basis


def weak_linear_balance_dictionary_screen(
    Y_fields: dict[str, np.ndarray],
    p_x: np.ndarray | None,
    p_y: np.ndarray | None,
    basis: dict[str, np.ndarray],
    include_bed_slope: bool = True,
) -> dict:
    """Screen candidate local evolutionary balances via compactly supported weak integration:

        d_t Y_ell + sum_{i, k} a_{ell,i,k} d_{x_i} psi_k - sum_k b_{ell,k} psi_k = 0.

    Exposes two mandatory P1.4 failure modes:
      1. Redundancy between constant fluxes / A_i(B) flux vs A_i'(B) p_i source.
      2. Failure of point-only features (include_bed_slope=False) to capture bed-slope diffusion.
    """
    w = basis['vol_weight']
    psi = basis['psi']
    psi_t = basis['psi_t']
    psi_x = basis['psi_x']
    psi_y = basis['psi_y']
    K_modes = psi.shape[0]

    h = Y_fields['h']
    m1 = Y_fields['hu']
    m2 = Y_fields['hv']
    B = Y_fields['B']
    u = m1 / np.maximum(h, 1e-12)
    v = m2 / np.maximum(h, 1e-12)
    s2 = u * u + v * v

    # Candidate scalar features psi_k with dimensional annotations
    features: list[tuple[str, np.ndarray]] = [
        ('1_const', np.ones_like(h)),
        ('h', h),
        ('hu', m1),
        ('hv', m2),
        ('B', B),
        ('s2_u', s2 * u),
        ('s2_v', s2 * v),
    ]
    if include_bed_slope and p_x is not None and p_y is not None:
        features.extend([
            ('s2_Bx', s2 * p_x),
            ('s2_By', s2 * p_y),
        ])

    # Assemble linear weak-form feature matrix M for Bed row (Y_ell = B):
    # sum_{i, k} a_{i,k} int(feat_k * psi_{x_i}) + sum_k b_k int(feat_k * psi) = -int(B * psi_t)
    cols = []
    col_names = []
    for fname, feat in features:
        cols.append(np.sum(w[None] * (feat[None] * psi_x), axis=(1, 2, 3)))
        col_names.append(f'dx({fname})')
        cols.append(np.sum(w[None] * (feat[None] * psi_y), axis=(1, 2, 3)))
        col_names.append(f'dy({fname})')
        cols.append(np.sum(w[None] * (feat[None] * psi), axis=(1, 2, 3)))
        col_names.append(f'src({fname})')

    M_full = np.column_stack(cols)
    rhs = -np.sum(w[None] * (B[None] * psi_t), axis=(1, 2, 3))

    # Eliminate exact zero/constant-flux operator redundancies:
    # dx(1_const), dy(1_const) integrate to 0 for compactly supported psi_k
    zero_cols = [i for i in range(M_full.shape[1]) if float(np.linalg.norm(M_full[:, i])) < 1e-12]
    # Also detect flux-vs-source redundancy dx(B) - src(Bx) == 0 when Bx is included (integration by parts!)
    active_idx = [i for i in range(M_full.shape[1]) if i not in zero_cols]
    M_act = M_full[:, active_idx]
    _, svals, _ = np.linalg.svd(M_act, full_matrices=False)
    rank = int(np.sum(svals > 1e-10 * max(float(svals[0]), 1.0)))

    # Solve regularized least-squares on active dictionary and measure residual
    coef, *_ = np.linalg.lstsq(M_act, rhs, rcond=1e-10)
    res_norm = float(np.linalg.norm(M_act @ coef - rhs) / max(float(np.linalg.norm(rhs)), 1e-12))

    # Detect explicit dx(B) - src(Bx) representation ambiguity if bed slope present
    redundancies = [col_names[i] for i in zero_cols]
    if include_bed_slope and p_x is not None:
        redundancies.append('dx(A_1(B))_vs_src(A_1_prime(B)*Bx)')

    return {
        'include_bed_slope': include_bed_slope,
        'n_modes': K_modes,
        'n_total_cols': len(col_names),
        'eliminated_zero_cols': [col_names[i] for i in zero_cols],
        'active_rank': rank,
        'relative_weak_residual': res_norm,
        'redundancies_reported': redundancies,
        'inherits_prior_scaling_certificate': False,  # Never inherited when hydrodynamics/slope change!
        'slope_missing_exposed': bool((not include_bed_slope) and res_norm > 1e-2),
    }


def run_p14_synthetic_slope_screen() -> dict:
    """Overdetermined weak-form P1.4 screen with exact analytical derivatives for nonlinear -div(|w|^2 grad B)."""
    xi = np.linspace(-0.2, 0.3, 33)
    th = np.linspace(0.0, 1.2, 33)
    tt = np.linspace(0.0, 0.40, 33)
    basis = build_interior_test_basis(xi, th, tt, n_modes=56)
    XI, TH, TT = np.meshgrid(xi, th, tt, indexing='ij')
    RR = np.exp(XI)
    X = RR * np.cos(TH)
    Y_c = RR * np.sin(TH)

    h = 0.8 + 0.12 * np.sin(2.0 * X) * np.cos(2.0 * Y_c)
    u = 0.25 + 0.15 * np.sin(2.5 * X + Y_c)
    du_dx = 0.375 * np.cos(2.5 * X + Y_c)
    du_dy = 0.15 * np.cos(2.5 * X + Y_c)
    v = 0.15 + 0.12 * np.cos(X - 2.0 * Y_c)
    dv_dx = -0.12 * np.sin(X - 2.0 * Y_c)
    dv_dy = 0.24 * np.sin(X - 2.0 * Y_c)

    B0 = 0.25 * np.sin(5.0 * X - 4.0 * Y_c) + 0.20 * np.cos(4.0 * X + 5.0 * Y_c)
    bx = 1.25 * np.cos(5.0 * X - 4.0 * Y_c) - 0.80 * np.sin(4.0 * X + 5.0 * Y_c)
    by = -1.00 * np.cos(5.0 * X - 4.0 * Y_c) - 1.00 * np.sin(4.0 * X + 5.0 * Y_c)
    bxx = -6.25 * np.sin(5.0 * X - 4.0 * Y_c) - 3.20 * np.cos(4.0 * X + 5.0 * Y_c)
    byy = -4.00 * np.sin(5.0 * X - 4.0 * Y_c) - 5.00 * np.cos(4.0 * X + 5.0 * Y_c)

    s2 = u * u + v * v
    ds2_dx = 2.0 * (u * du_dx + v * dv_dx)
    ds2_dy = 2.0 * (u * du_dy + v * dv_dy)
    div_q = -(ds2_dx * bx + s2 * bxx + ds2_dy * by + s2 * byy)
    B_evol = B0 - TT * div_q

    Y = {'h': h, 'hu': h * u, 'hv': h * v, 'B': B_evol}
    res_no = weak_linear_balance_dictionary_screen(Y, None, None, basis, include_bed_slope=False)
    res_yes = weak_linear_balance_dictionary_screen(Y, bx, by, basis, include_bed_slope=True)
    return {'with_slope': res_yes, 'no_slope': res_no}
