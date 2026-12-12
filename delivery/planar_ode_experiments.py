"""Unified reproducible CPU runner for Chapter 2-4 planar ODE, figure macros,
noisy backward discovery, and Lie-equivariance benchmarks.

Modes (--mode):
  forward   : SymPy-AST Briot-Bouquet Taylor, DOP853 continuation, 1D Chebyshev,
              joint-parameter LNN-PINN surrogate, and Appendix A controls
              -> delivery/logs/planar_ml/{planar_ode_results.json, planar_ode_grids.json, weights_lnn_pinn.npz}
  figures   : Export annulus_*.dat and numbers.tex macros from planar_ode_results.json
              -> draft/figures/planar/{annulus_*.dat, numbers.tex}
  discovery : Chapter 2 1D drift & cubic Laurent tables, Chapter 3 (r, H) saddle/node phase tables,
              Chapter 4 noisy backward discovery (0%-5%), and RK45 / SO(2) Lie-equivariance audits
              -> delivery/logs/data_discovery/discovery_results.json,
                 draft/figures/planar/{ch2,ch3,ch4}_*.dat, numbers_discovery.tex
  all       : Run forward -> figures -> discovery sequentially (default).
"""

import argparse
import json
import math
import os
import platform
import subprocess
import sys
import time
import numpy as np
import scipy
from scipy.integrate import cumulative_trapezoid, solve_ivp
from scipy.optimize import brentq, least_squares
import sympy
import torch

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

from planar import bench as B
from planar.classical import collocate, eval_cheb_side
from planar.model import (
    Anchor,
    compiled_planar_ast,
    gamma_star,
    reference,
    reference_w,
    taylor,
    taylor_deriv,
    taylor_eval,
)

torch.set_default_dtype(torch.float64)
torch.set_num_threads(1)

OUT_PLANAR = os.path.join(HERE, 'logs', 'planar_ml')
OUT_DISC = os.path.join(HERE, 'logs', 'data_discovery')
OUT_FIGS = os.path.join(HERE, '..', 'draft', 'figures', 'planar')
WEIGHTS_PATH = os.path.join(OUT_PLANAR, 'weights_lnn_pinn.npz')


def git_rev():
    try:
        return subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=HERE, text=True).strip()
    except Exception:
        return 'unknown'


def sci_tex(x, digits=2):
    x = float(x)
    if x == 0.0:
        return '0'
    exp = int(math.floor(math.log10(abs(x))))
    mant = x / (10.0**exp)
    if round(abs(mant), digits) >= 10.0:
        mant /= 10.0
        exp += 1
    if -2 <= exp <= 1:
        return f'{x:.{max(0, digits - exp)}f}'
    return f'{mant:.{digits}f}\\times 10^{{{exp}}}'


def write_dat(path, cols, rows):
    with open(path, 'w') as fh:
        fh.write(' '.join(cols) + '\n')
        for row in rows:
            vals = []
            for v in row:
                if v is None or (isinstance(v, float) and (np.isnan(v) or np.isinf(v))):
                    vals.append('nan')
                else:
                    vals.append(f'{float(v):.8e}')
            fh.write(' '.join(vals) + '\n')


def integrate_bed(M: Anchor, r_grid: np.ndarray, H_grid: np.ndarray) -> np.ndarray:
    """Integrate Z'(r) = P_Z(r, H(r)) from Z(1) = 0 on a sorted radial grid containing r = 1."""
    _, _, PZ = M.DN(r_grid, H_grid)
    Z_raw = cumulative_trapezoid(PZ, r_grid, initial=0.0)
    z_at_1 = float(np.interp(1.0, r_grid, Z_raw))
    return Z_raw - z_at_1


def prepare_tuples(raw_tuples):
    enriched = []
    for idx, raw in enumerate(raw_tuples):
        M, gamma, gs, det, br = B.tuple_model(raw, B.F_BEND)
        ell_m, lam_m, a_m = br[0]
        ell_p, lam_p, a_p = br[1]
        gate = M.solvability_gate()
        assert gate['gate_3_briot_bouquet_saddle'], f'Tuple {idx} failed Briot-Bouquet gate!'
        enriched.append(
            {
                'index': idx,
                **raw,
                'gamma': gamma,
                'gamma_star': gs,
                'det_J': det,
                'ell_minus': ell_m,
                'lam_minus': lam_m,
                'a_minus': a_m,
                'ell': ell_p,
                'lam': lam_p,
                'a': a_p,
                'model': M,
                'gate': gate,
            }
        )
    return enriched


def verify_smooth_annulus(tuples):
    """Confirm via DOP853 event detection that 100% of tuples traverse r in [0.85, 2.0] smoothly,
    and probe inward down to r = 0.50 to document where true second sonic points occur."""
    annulus_ok = 0
    inward_sonic_hits = []
    for t in tuples:
        M = t['model']
        r_out = reference(M, t['ell'], t['a'], +1, B.ANNULUS['sides'][1])
        r_in = reference(M, t['ell'], t['a'], -1, B.ANNULUS['sides'][-1])
        if r_out['reason'] == 'boundary_reached' and r_in['reason'] == 'boundary_reached':
            annulus_ok += 1
        # Only the stopping time is needed. An event at a step endpoint can
        # create duplicate interpolation nodes in older SciPy releases.
        probe = reference(M, t['ell'], t['a'], -1, B.INWARD_SONIC_PROBE_SMAX, dense_output=False)
        if probe['reason'] != 'boundary_reached':
            inward_sonic_hits.append(
                {
                    'index': t['index'],
                    'm': t['m'],
                    'kappa': t['kappa'],
                    'delta': t['delta'],
                    'r_stop': float(1.0 - probe['extent']),
                    'reason': probe['reason'],
                }
            )
    return {
        'total_tuples': len(tuples),
        'smooth_on_0p85_to_2p0': annulus_ok,
        'inward_probe_to_0p50_stops': len(inward_sonic_hits),
        'min_smooth_r_across_all_tuples': (
            float(min([h['r_stop'] for h in inward_sonic_hits] + [0.5])) if inward_sonic_hits else 0.5
        ),
        'stops_detail': inward_sonic_hits,
    }


def bowl_control():
    """Exact rotating moving-bed convex-bowl check (f > 0, V = 0, W = -fr/2, c > 0) for Appendix A."""
    f, g, G, c, E = 1.0, 1.0, 1.0, 0.1, 2.6
    r = np.linspace(0.6, 1.8, 241)
    worst = 0.0
    for m in (1.0, 1.5, 2.0, 3.0):
        Zp = c * (r ** (2.0 - m)) / (2.0 * G * ((0.5 * f) ** (m - 1.0)))
        Z = (c / (2.0 * G * ((0.5 * f) ** (m - 1.0)))) * (
            np.log(r) if m == 3.0 else (r ** (3.0 - m) - 1.0) / (3.0 - m)
        )
        H = E - Z - (f * f * r * r) / (8.0 * g)
        Hp = -Zp - (f * f * r) / (4.0 * g)
        W = -0.5 * f * r
        radial_mom = -(W * W) / r - f * W + g * (Hp + Zp)
        Q_r = (np.abs(W) ** (m - 1.0)) * (-G * Zp)
        exner_int = r * Q_r + 0.5 * c * r * r
        worst = max(worst, float(np.max(np.abs(radial_mom))), float(np.max(np.abs(exner_int))))
    return {
        'f': f,
        'g': g,
        'G': G,
        'c': c,
        'E': E,
        'm_tested': [1.0, 1.5, 2.0, 3.0],
        'max_residual_and_quadrature_diff': worst,
    }


def analytical_bounds_control(t0):
    """Verify the explicit analytical contraction & Cauchy/Laurent tail bounds of Chapter 4."""
    y_min = 15.0 / 16.0
    t_norm_bound = 3.0 * (1.0 / (24.0 * y_min**2)) + 0.75 * 0.25 * (
        (0.25**2) / y_min + 0.25 / (12.0 * y_min**3)
    )
    M = t0['model']
    ell, a = t0['ell'], t0['a']
    b = -a
    w_c = taylor(M, ell, a, K=16)
    ref_out = reference(M, ell, a, +1, 0.10)
    rho_small = np.linspace(1e-3, 0.05, 50)
    H_true = 1.0 + rho_small * (ell + reference_w(ref_out, rho_small))
    H_tay8 = 1.0 + rho_small * (ell + taylor_eval(w_c[:9], rho_small))
    actual_tail8 = float(np.max(np.abs(H_true - H_tay8)))
    R_loc = 0.25
    R_w = float(np.max([abs(w_c[k]) * (R_loc**k) for k in range(1, 17)]))
    theta = 0.05 / R_loc
    cauchy_bound8 = float(R_w * R_loc * (theta**9) / (1.0 - theta))
    return {
        'regular_Y4_certified_radius': 1.0 / 64.0,
        'laurent_T_norm_upper_bound': float(t_norm_bound),
        'briot_bouquet_b_tuple0': float(b),
        'tuple0_K8_actual_err_on_0p05': actual_tail8,
        'tuple0_K8_cauchy_majorant_on_0p05': cauchy_bound8,
        'majorant_holds': bool(actual_tail8 <= cauchy_bound8),
    }


def flux_drift_control():
    """Verify Theorem 2.9 (closed-form drift wave) for non-power-law C^2 flux Q(u) = u^3 + 0.5*u*exp(-u/4)."""
    g, q0, alpha, U0 = 1.0, 1.2, 0.25, 1.1
    u = np.linspace(0.55, 1.1, 300)
    dQ = lambda v: 3.0 * v**2 + (0.5 - 0.125 * v) * np.exp(-0.25 * v)
    U_xi = -alpha / dQ(u)
    exner_res = alpha + dQ(u) * U_xi
    H_xi = -(q0 / (u * u)) * U_xi
    Z_xi = -(u + g * (-q0 / (u * u))) * U_xi
    mom_res = u * U_xi + g * (H_xi + Z_xi)
    return {
        'flux_law': 'Q(u) = u^3 + 0.5 * u * exp(-u/4)',
        'max_exner_residual': float(np.max(np.abs(exner_res))),
        'max_momentum_residual': float(np.max(np.abs(mom_res))),
        'min_dQ_du': float(np.min(dQ(u))),
    }


def run_forward():
    os.makedirs(OUT_PLANAR, exist_ok=True)
    t_start = time.perf_counter()

    ast = compiled_planar_ast()
    train_tuples = prepare_tuples(B.sample(B.BOX, B.N_TRAIN, B.SEED_TRAIN))
    test_tuples = prepare_tuples(B.sample(B.BOX, B.N_TEST, B.SEED_TEST))

    train_domain = verify_smooth_annulus(train_tuples)
    test_domain = verify_smooth_annulus(test_tuples)
    assert train_domain['smooth_on_0p85_to_2p0'] == B.N_TRAIN
    assert test_domain['smooth_on_0p85_to_2p0'] == B.N_TEST

    net, train_log = B.train_lnn_pinn(train_tuples, iters=B.LBFGS_ITERS, seed=B.SEED_TRAIN)
    np.savez(WEIGHTS_PATH, **net.export())

    s_near = np.linspace(1e-3, 0.10, 100)
    s_in = np.linspace(1e-3, B.ANNULUS['sides'][-1], 120)
    s_out = np.linspace(1e-3, B.ANNULUS['sides'][1], 240)
    rho_eval = np.concatenate([-s_in[::-1], s_out])
    r_eval = 1.0 + rho_eval

    test_records = []
    grids_payload = {}

    for t in test_tuples:
        M = t['model']
        ell, a = t['ell'], t['a']

        t0 = time.perf_counter()
        w_tay_coef = taylor(M, ell, a, K=16)
        tay_secs = time.perf_counter() - t0

        t0 = time.perf_counter()
        ref_in = reference(M, ell, a, -1, B.ANNULUS['sides'][-1])
        ref_out = reference(M, ell, a, +1, B.ANNULUS['sides'][1])
        dop_secs = time.perf_counter() - t0

        w_dop = np.concatenate(
            [
                reference_w(ref_in, s_in[::-1]),
                reference_w(ref_out, s_out),
            ]
        )
        H_dop = 1.0 + rho_eval * (ell + w_dop)
        Z_dop = integrate_bed(M, r_eval, H_dop)

        rho_near = np.concatenate([-s_near[::-1], s_near])
        r_near = 1.0 + rho_near
        w_dop_near = np.concatenate(
            [
                reference_w(ref_in, s_near[::-1]),
                reference_w(ref_out, s_near),
            ]
        )
        H_dop_near = 1.0 + rho_near * (ell + w_dop_near)
        Z_dop_near = integrate_bed(M, r_near, H_dop_near)
        w_tay_near = taylor_eval(w_tay_coef, rho_near)
        dw_tay_near = taylor_deriv(w_tay_coef, rho_near)
        H_tay_near = 1.0 + rho_near * (ell + w_tay_near)
        Z_tay_near = integrate_bed(M, r_near, H_tay_near)
        dH_tay_near = ell + w_tay_near + rho_near * dw_tay_near
        tay_near_pde = M.parent_pde_residuals(r_near, H_tay_near, dH_tay_near)

        w_tay_glob = taylor_eval(w_tay_coef, rho_eval)
        H_tay_glob = 1.0 + rho_eval * (ell + w_tay_glob)

        cheb_in = collocate(M, ell, -1, B.ANNULUS['sides'][-1], B.ANNULUS['cheb'][-1])
        cheb_out = collocate(M, ell, +1, B.ANNULUS['sides'][1], B.ANNULUS['cheb'][1])
        w_ci, dw_ci = eval_cheb_side(cheb_in['coeffs'], B.ANNULUS['sides'][-1], -1, -s_in[::-1])
        w_co, dw_co = eval_cheb_side(cheb_out['coeffs'], B.ANNULUS['sides'][1], +1, s_out)
        w_cheb = np.concatenate([w_ci, w_co])
        dw_cheb = np.concatenate([dw_ci, dw_co])
        H_cheb = 1.0 + rho_eval * (ell + w_cheb)
        Z_cheb = integrate_bed(M, r_eval, H_cheb)
        dH_cheb = ell + w_cheb + rho_eval * dw_cheb
        cheb_pde = M.parent_pde_residuals(r_eval, H_cheb, dH_cheb)
        cheb_defect = rho_eval * dw_cheb - M.frak_undivided(rho_eval, w_cheb, ell)

        t0 = time.perf_counter()
        pred = B.predict_profile_and_jet(net, t, rho_eval)
        lnn_query_secs = time.perf_counter() - t0
        H_lnn = pred['H']
        Z_lnn = integrate_bed(M, r_eval, H_lnn)
        lnn_pde = M.parent_pde_residuals(r_eval, H_lnn, pred['dH_dr'])

        probe_in = reference(
            M, ell, a, -1, B.INWARD_SONIC_PROBE_SMAX, dense_output=t['index'] in (0, 1)
        )
        ref_minus_in = reference(M, t['ell_minus'], t['a_minus'], -1, 0.15)
        ref_minus_out = reference(M, t['ell_minus'], t['a_minus'], +1, 0.15)

        rec = {
            'index': t['index'],
            'parameters': {
                'm': t['m'],
                'kappa': t['kappa'],
                'delta': t['delta'],
                'gamma': t['gamma'],
                'gamma_star': t['gamma_star'],
            },
            'crossing': {
                'det_J': t['det_J'],
                'ell_plus': ell,
                'a_plus': a,
                'ell_minus': t['ell_minus'],
                'a_minus': t['a_minus'],
            },
            'taylor_K16': {
                'near_0p9_1p1_max_H_err': float(np.max(np.abs(H_tay_near - H_dop_near))),
                'near_0p9_1p1_max_bed_Z_err': float(np.max(np.abs(Z_tay_near - Z_dop_near))),
                'near_0p9_1p1_max_pde_res': tay_near_pde['radial_momentum_max'],
                'global_0p85_2p0_max_H_err': float(np.max(np.abs(H_tay_glob - H_dop))),
                'H_at_r2': float(H_tay_glob[-1]),
                'seconds': tay_secs,
            },
            'dop853': {
                'inward_reason': ref_in['reason'],
                'outward_reason': ref_out['reason'],
                'nfev_total': ref_in['nfev'] + ref_out['nfev'],
                'seconds': dop_secs,
                'inward_probe_to_0p5_r_stop': float(1.0 - probe_in['extent']),
                'inward_probe_to_0p5_reason': probe_in['reason'],
            },
            'chebyshev_1d': {
                'N_in': cheb_in['N'],
                'N_out': cheb_out['N'],
                'converged': bool(cheb_in['success'] and cheb_out['success']),
                'max_H_diff_vs_dop853': float(np.max(np.abs(H_cheb - H_dop))),
                'max_bed_Z_diff_vs_dop853': float(np.max(np.abs(Z_cheb - Z_dop))),
                'max_defect': float(np.max(np.abs(cheb_defect))),
                'max_pde_res': cheb_pde['radial_momentum_max'],
                'nfev_total': cheb_in['nfev'] + cheb_out['nfev'],
                'seconds': cheb_in['seconds'] + cheb_out['seconds'],
            },
            'lnn_pinn_surrogate': {
                'max_H_err_vs_dop853': float(np.max(np.abs(H_lnn - H_dop))),
                'rms_H_err_vs_dop853': float(np.sqrt(np.mean((H_lnn - H_dop) ** 2))),
                'max_H_err_vs_chebyshev': float(np.max(np.abs(H_lnn - H_cheb))),
                'max_bed_Z_err_vs_dop853': float(np.max(np.abs(Z_lnn - Z_dop))),
                'max_defect': float(np.max(np.abs(pred['defect']))),
                'rms_defect': float(np.sqrt(np.mean(pred['defect'] ** 2))),
                'max_pde_res': lnn_pde['radial_momentum_max'],
                'rms_pde_res': lnn_pde['radial_momentum_rms'],
                'param_grad_norm_mean': pred['param_grad_norm_mean'],
                'query_seconds': lnn_query_secs,
            },
        }
        test_records.append(rec)

        if t['index'] in (0, 1):
            s_p = np.linspace(1e-3, probe_in['extent'], 160)
            w_p = reference_w(probe_in, s_p)
            r_p = 1.0 - s_p
            H_p = 1.0 - s_p * (ell + w_p)
            Dc_p, _, _ = M.DN(r_p, H_p)

            s_m = np.linspace(1e-3, 0.15, 80)
            r_m = np.concatenate([1.0 - s_m[::-1], [1.0], 1.0 + s_m])
            H_m = np.concatenate(
                [
                    1.0 - s_m[::-1] * (t['ell_minus'] + reference_w(ref_minus_in, s_m[::-1])),
                    [1.0],
                    1.0 + s_m * (t['ell_minus'] + reference_w(ref_minus_out, s_m)),
                ]
            )
            s_out1 = np.linspace(1e-3, 0.35, 90)
            r_out1 = 1.0 + s_out1
            H_out1 = 1.0 + s_out1 * (ell + reference_w(ref_out, s_out1))
            r_p_full = np.concatenate([r_p[::-1], [1.0], r_out1])
            H_p_full = np.concatenate([H_p[::-1], [1.0], H_out1])
            Dc_out1, _, _ = M.DN(r_out1, H_out1)
            Dc_p_full = np.concatenate([Dc_p[::-1], [0.0], Dc_out1])
            grids_payload[str(t['index'])] = {
                'r': r_eval.tolist(),
                'H_dop': H_dop.tolist(),
                'Z_dop': Z_dop.tolist(),
                'eta_dop': (H_dop + Z_dop).tolist(),
                'H_cheb': H_cheb.tolist(),
                'Z_cheb': Z_cheb.tolist(),
                'H_lnn': H_lnn.tolist(),
                'Z_lnn': Z_lnn.tolist(),
                'H_tay_plot': np.where(np.abs(H_tay_glob) <= 14.0, H_tay_glob, np.nan).tolist(),
                'inward_probe_r': r_p_full.tolist(),
                'inward_probe_H': H_p_full.tolist(),
                'inward_probe_Dc': Dc_p_full.tolist(),
                'branch_minus_r': r_m.tolist(),
                'branch_minus_H': H_m.tolist(),
            }

    tay_near_errs = [r['taylor_K16']['near_0p9_1p1_max_H_err'] for r in test_records]
    tay_near_Z_errs = [r['taylor_K16']['near_0p9_1p1_max_bed_Z_err'] for r in test_records]
    tay_glob_errs = [r['taylor_K16']['global_0p85_2p0_max_H_err'] for r in test_records]
    cheb_diffs = [r['chebyshev_1d']['max_H_diff_vs_dop853'] for r in test_records]
    cheb_Z_diffs = [r['chebyshev_1d']['max_bed_Z_diff_vs_dop853'] for r in test_records]
    cheb_pdes = [r['chebyshev_1d']['max_pde_res'] for r in test_records]
    cheb_secs = [r['chebyshev_1d']['seconds'] for r in test_records]
    dop_secs_all = [r['dop853']['seconds'] for r in test_records]
    lnn_errs = [r['lnn_pinn_surrogate']['max_H_err_vs_dop853'] for r in test_records]
    lnn_rms_errs = [r['lnn_pinn_surrogate']['rms_H_err_vs_dop853'] for r in test_records]
    lnn_Z_errs = [r['lnn_pinn_surrogate']['max_bed_Z_err_vs_dop853'] for r in test_records]
    lnn_defects = [r['lnn_pinn_surrogate']['max_defect'] for r in test_records]
    lnn_pdes = [r['lnn_pinn_surrogate']['max_pde_res'] for r in test_records]
    lnn_qsecs = [r['lnn_pinn_surrogate']['query_seconds'] for r in test_records]

    N_r_tot = B.ANNULUS['cheb'][1] + B.ANNULUS['cheb'][-1]
    M_param = 8
    scaling = {
        'N_r_modes': N_r_tot,
        'M_per_parameter': M_param,
        'p3_active_box': {
            'tensor_chebyshev_dof': int(N_r_tot * (M_param**3)),
            'lnn_pinn_params': B.n_params(B.LNNPINN(in_dim=4, width=32)),
        },
        'p6_unnormalized_f0': {
            'tensor_chebyshev_dof': int(N_r_tot * (M_param**6)),
            'lnn_pinn_params': B.n_params(B.LNNPINN(in_dim=7, width=32)),
        },
        'p9_full_preserved_symbols': {
            'tensor_chebyshev_dof': int(N_r_tot * (M_param**9)),
            'lnn_pinn_params': B.n_params(B.LNNPINN(in_dim=10, width=32)),
        },
    }

    summary = {
        'git_commit': git_rev(),
        'environment': {
            'python': platform.python_version(),
            'sympy': sympy.__version__,
            'numpy': np.__version__,
            'scipy': scipy.__version__,
            'torch': torch.__version__,
        },
        'reduced_ode_ast': {
            'discovered_lie_dim': ast['basis_dim'],
            'enumerated_rank2_subalgebras': ast['enumerated_subalgebras'],
            'preserved_parameters': ast['preserved_parameters'],
            'preserved_parameter_count': len(ast['preserved_parameters']),
            'first_integrals_count': len(ast['first_integrals']),
            'eliminated_profiles': ast['eliminated_profiles'],
            'gate_1_closed_form_quadrature': ast['has_closed_quadrature'],
            'det_J_f0_symbolic': str(ast['det_J_f0_expr']),
            'gamma_star_f0_symbolic': str(ast['gamma_star_f0_expr']),
        },
        'design': {
            'box': B.BOX,
            'f': B.F_BEND,
            'annulus_r': list(B.ANNULUS['r']),
            'near_window_r': list(B.NEAR_WINDOW),
            'n_train': B.N_TRAIN,
            'n_test': B.N_TEST,
            'seed_train': B.SEED_TRAIN,
            'seed_test': B.SEED_TEST,
        },
        'domain_verification': {
            'train': train_domain,
            'test': test_domain,
        },
        'summary_held_out': {
            'taylor_K16_near_median_H_err': float(np.median(tay_near_errs)),
            'taylor_K16_near_max_H_err': float(np.max(tay_near_errs)),
            'taylor_K16_near_median_bed_Z_err': float(np.median(tay_near_Z_errs)),
            'taylor_K16_global_median_H_err': float(np.median(tay_glob_errs)),
            'taylor_K16_global_max_H_err': float(np.max(tay_glob_errs)),
            'dop853_full_annulus_count': f'{B.N_TEST}/{B.N_TEST}',
            'dop853_mean_seconds_per_tuple': float(np.mean(dop_secs_all)),
            'chebyshev_converged_count': f"{sum(r['chebyshev_1d']['converged'] for r in test_records)}/{B.N_TEST}",
            'chebyshev_max_H_diff_vs_dop853': float(np.max(cheb_diffs)),
            'chebyshev_median_H_diff_vs_dop853': float(np.median(cheb_diffs)),
            'chebyshev_max_bed_Z_diff_vs_dop853': float(np.max(cheb_Z_diffs)),
            'chebyshev_median_bed_Z_diff_vs_dop853': float(np.median(cheb_Z_diffs)),
            'chebyshev_max_pde_res': float(np.max(cheb_pdes)),
            'chebyshev_mean_seconds_per_tuple': float(np.mean(cheb_secs)),
            'lnn_pinn_median_max_H_err': float(np.median(lnn_errs)),
            'lnn_pinn_worst_max_H_err': float(np.max(lnn_errs)),
            'lnn_pinn_median_rms_H_err': float(np.median(lnn_rms_errs)),
            'lnn_pinn_median_bed_Z_err': float(np.median(lnn_Z_errs)),
            'lnn_pinn_worst_bed_Z_err': float(np.max(lnn_Z_errs)),
            'lnn_pinn_median_max_defect': float(np.median(lnn_defects)),
            'lnn_pinn_worst_max_defect': float(np.max(lnn_defects)),
            'lnn_pinn_median_max_pde_res': float(np.median(lnn_pdes)),
            'lnn_pinn_worst_max_pde_res': float(np.max(lnn_pdes)),
            'lnn_pinn_mean_query_seconds_per_tuple': float(np.mean(lnn_qsecs)),
        },
        'lnn_pinn_training': train_log,
        'parameter_dimension_scaling': scaling,
        'held_out_tuples': test_records,
        'appendix_controls': {
            'convex_bowl_f_pos': bowl_control(),
            'general_c2_flux_drift': flux_drift_control(),
            'analytical_tail_bounds': analytical_bounds_control(test_tuples[0]),
        },
        'total_wall_seconds': float(time.perf_counter() - t_start),
    }

    with open(os.path.join(OUT_PLANAR, 'planar_ode_results.json'), 'w') as fh:
        json.dump(summary, fh, indent=2)
    with open(os.path.join(OUT_PLANAR, 'planar_ode_grids.json'), 'w') as fh:
        json.dump(grids_payload, fh)

    print(
        json.dumps(
            {
                'commit': summary['git_commit'][:7],
                'smooth_annulus_train': f"{train_domain['smooth_on_0p85_to_2p0']}/{B.N_TRAIN}",
                'smooth_annulus_test': f"{test_domain['smooth_on_0p85_to_2p0']}/{B.N_TEST}",
                'taylor_near_max_err': summary['summary_held_out']['taylor_K16_near_max_H_err'],
                'taylor_global_max_err': summary['summary_held_out']['taylor_K16_global_max_H_err'],
                'chebyshev_vs_dop853_max': summary['summary_held_out'][
                    'chebyshev_max_H_diff_vs_dop853'
                ],
                'lnn_pinn_median_max_H_err': summary['summary_held_out']['lnn_pinn_median_max_H_err'],
                'lnn_pinn_worst_max_H_err': summary['summary_held_out']['lnn_pinn_worst_max_H_err'],
                'lnn_pinn_worst_pde_res': summary['summary_held_out']['lnn_pinn_worst_max_pde_res'],
                'train_seconds': train_log['seconds'],
                'wall_seconds': summary['total_wall_seconds'],
            },
            indent=2,
        )
    )


def export_figures():
    """Export LaTeX macros (numbers.tex) and pgfplots .dat tables from planar_ode_results.json."""
    os.makedirs(OUT_FIGS, exist_ok=True)
    with open(os.path.join(OUT_PLANAR, 'planar_ode_results.json')) as fh:
        res = json.load(fh)
    with open(os.path.join(OUT_PLANAR, 'planar_ode_grids.json')) as fh:
        grids = json.load(fh)

    g0 = grids['0']
    write_dat(
        os.path.join(OUT_FIGS, 'annulus_solvers.dat'),
        ['r', 'H_dop', 'H_cheb', 'H_lnn', 'H_tay', 'Z_dop', 'Z_cheb', 'Z_lnn', 'eta_dop'],
        list(
            zip(
                g0['r'],
                g0['H_dop'],
                g0['H_cheb'],
                g0['H_lnn'],
                g0['H_tay_plot'],
                g0['Z_dop'],
                g0['Z_cheb'],
                g0['Z_lnn'],
                g0['eta_dop'],
            )
        ),
    )

    g1 = grids['1']
    write_dat(
        os.path.join(OUT_FIGS, 'annulus_sonic.dat'),
        ['r', 'H_plus', 'Dc'],
        list(zip(g1['inward_probe_r'], g1['inward_probe_H'], g1['inward_probe_Dc'])),
    )
    write_dat(
        os.path.join(OUT_FIGS, 'annulus_branch_minus.dat'),
        ['r', 'H_minus'],
        list(zip(g1['branch_minus_r'], g1['branch_minus_H'])),
    )

    held = sorted(res['held_out_tuples'], key=lambda rec: rec['parameters']['delta'])
    rows_err = []
    for idx_sorted, rec in enumerate(held, start=1):
        p = rec['parameters']
        rows_err.append(
            (
                idx_sorted,
                rec['index'],
                p['m'],
                p['kappa'],
                p['delta'],
                rec['taylor_K16']['near_0p9_1p1_max_H_err'],
                rec['taylor_K16']['global_0p85_2p0_max_H_err'],
                rec['chebyshev_1d']['max_H_diff_vs_dop853'],
                rec['chebyshev_1d']['max_pde_res'],
                rec['lnn_pinn_surrogate']['max_H_err_vs_dop853'],
                rec['lnn_pinn_surrogate']['max_defect'],
                rec['lnn_pinn_surrogate']['max_pde_res'],
                rec['lnn_pinn_surrogate']['max_bed_Z_err_vs_dop853'],
            )
        )
    write_dat(
        os.path.join(OUT_FIGS, 'annulus_errors.dat'),
        [
            'rank',
            'tuple_id',
            'm',
            'kappa',
            'delta',
            'tay_near_err',
            'tay_glob_err',
            'cheb_H_diff',
            'cheb_pde_res',
            'lnn_H_err',
            'lnn_defect',
            'lnn_pde_res',
            'lnn_Z_err',
        ],
        rows_err,
    )

    S = res['summary_held_out']
    T = res['lnn_pinn_training']
    D = res['domain_verification']
    SC = res['parameter_dimension_scaling']
    t0_p = res['held_out_tuples'][0]['parameters']
    t1_sonic = res['held_out_tuples'][1]['dop853']['inward_probe_to_0p5_r_stop']
    all_stops = D['train']['stops_detail'] + D['test']['stops_detail']
    max_r_stop = max(h['r_stop'] for h in all_stops) if all_stops else 0.5

    macros = {
        'NumGitCommitShort': res['git_commit'][:7],
        'NumPreservedParams': str(res['reduced_ode_ast']['preserved_parameter_count']),
        'NumTrainTuples': str(res['design']['n_train']),
        'NumTestTuples': str(res['design']['n_test']),
        'NumTotalTuples': str(res['design']['n_train'] + res['design']['n_test']),
        'NumNodesPerTuple': str(T['nodes_per_tuple']),
        'NumCollocTotal': f"{T['collocation_points']:,}",
        'NumLNNParams': f"{T['parameters']:,}",
        'NumLNNTrainSec': f"{T['seconds']:.1f}",
        'NumLNNTrainRMS': sci_tex(T['train_rms_defect'], 2),
        'NumLNNTrainMax': sci_tex(T['train_max_defect'], 2),
        'NumTayNearMed': sci_tex(S['taylor_K16_near_median_H_err'], 2),
        'NumTayNearMax': sci_tex(S['taylor_K16_near_max_H_err'], 2),
        'NumTayNearZMed': sci_tex(S['taylor_K16_near_median_bed_Z_err'], 2),
        'NumTayGlobMed': sci_tex(S['taylor_K16_global_median_H_err'], 2),
        'NumTayGlobMax': sci_tex(S['taylor_K16_global_max_H_err'], 2),
        'NumDOPFull': S['dop853_full_annulus_count'],
        'NumDOPMs': f"{1e3 * S['dop853_mean_seconds_per_tuple']:.1f}",
        'NumChebFull': S['chebyshev_converged_count'],
        'NumChebDiffMax': sci_tex(S['chebyshev_max_H_diff_vs_dop853'], 2),
        'NumChebDiffMed': sci_tex(S['chebyshev_median_H_diff_vs_dop853'], 2),
        'NumChebZMax': sci_tex(S['chebyshev_max_bed_Z_diff_vs_dop853'], 2),
        'NumChebZMed': sci_tex(S['chebyshev_median_bed_Z_diff_vs_dop853'], 2),
        'NumChebPDEMax': sci_tex(S['chebyshev_max_pde_res'], 2),
        'NumChebMs': f"{1e3 * S['chebyshev_mean_seconds_per_tuple']:.1f}",
        'NumLNNHMed': sci_tex(S['lnn_pinn_median_max_H_err'], 2),
        'NumLNNHWorst': sci_tex(S['lnn_pinn_worst_max_H_err'], 2),
        'NumLNNHRMSMed': sci_tex(S['lnn_pinn_median_rms_H_err'], 2),
        'NumLNNZMed': sci_tex(S['lnn_pinn_median_bed_Z_err'], 2),
        'NumLNNZWorst': sci_tex(S['lnn_pinn_worst_bed_Z_err'], 2),
        'NumLNNDefMed': sci_tex(S['lnn_pinn_median_max_defect'], 2),
        'NumLNNDefWorst': sci_tex(S['lnn_pinn_worst_max_defect'], 2),
        'NumLNNPDEMed': sci_tex(S['lnn_pinn_median_max_pde_res'], 2),
        'NumLNNPDEWorst': sci_tex(S['lnn_pinn_worst_max_pde_res'], 2),
        'NumLNNQueryMs': f"{1e3 * S['lnn_pinn_mean_query_seconds_per_tuple']:.2f}",
        'NumSonicStopsTotal': str(len(all_stops)),
        'NumMaxSonicStopR': f'{max_r_stop:.2f}',
        'NumTupleOneSonicR': f'{t1_sonic:.3f}',
        'NumTupleZeroM': f"{t0_p['m']:.2f}",
        'NumTupleZeroK': f"{t0_p['kappa']:.2f}",
        'NumTupleZeroD': f"{t0_p['delta']:.2f}",
        'NumChebDOFpThree': f"{SC['p3_active_box']['tensor_chebyshev_dof']:,}",
        'NumChebDOFpNine': sci_tex(SC['p9_full_preserved_symbols']['tensor_chebyshev_dof'], 2),
        'NumLNNpNine': f"{SC['p9_full_preserved_symbols']['lnn_pinn_params']:,}",
        'NumBowlMaxRes': sci_tex(
            res['appendix_controls']['convex_bowl_f_pos']['max_residual_and_quadrature_diff'], 1
        ),
        'NumFluxDriftRes': sci_tex(
            res['appendix_controls']['general_c2_flux_drift']['max_momentum_residual'], 1
        ),
        'NumTayEightErr': sci_tex(
            res['appendix_controls']['analytical_tail_bounds']['tuple0_K8_actual_err_on_0p05'], 2
        ),
        'NumTayEightBound': sci_tex(
            res['appendix_controls']['analytical_tail_bounds']['tuple0_K8_cauchy_majorant_on_0p05'], 2
        ),
    }
    with open(os.path.join(OUT_FIGS, 'numbers.tex'), 'w') as fh:
        fh.write(
            '% Auto-generated by delivery/planar_ode_experiments.py (--mode figures); do not hand-edit.\n'
        )
        for name, val in sorted(macros.items()):
            fh.write(f'\\providecommand{{\\{name}}}{{{val}}}\n')

    print('Wrote numbers.tex and annulus_*.dat tables to', OUT_FIGS)


# ---------------------------------------------------------------------------
# Discovery & Equivariance Benchmark Helpers (consolidated)
# ---------------------------------------------------------------------------
def load_trained_lnn():
    """Load the committed trained LNN-PINN weights without retraining."""
    net = B.LNNPINN(in_dim=4, width=32)
    data = np.load(WEIGHTS_PATH)
    with torch.no_grad():
        net.inp.weight.copy_(torch.tensor(data['A'], dtype=torch.float64))
        net.inp.bias.copy_(torch.tensor(data['b'], dtype=torch.float64))
        net.W.copy_(torch.tensor(data['W'], dtype=torch.float64))
        net.d.copy_(torch.tensor(data['d'], dtype=torch.float64))
        net.Theta.copy_(torch.tensor(data['Theta'], dtype=torch.float64))
    net.eval()
    return net


def generate_ch2_data():
    g, C, alpha, U0 = 1.0, 1.2, 0.25, 1.1
    E = 0.5 * U0**2 / g + C / U0

    u_grid = np.linspace(0.45, U0, 140)[::-1]
    x_pow = (U0**3 - u_grid**3) / alpha
    Q_np = lambda v: v**3 + 0.5 * v * np.exp(-0.25 * v)
    x_np = (Q_np(U0) - Q_np(u_grid)) / alpha

    x_common = np.linspace(0.0, 4.5, 120)
    rows_drift = []
    for x in x_common:
        up = float(np.interp(x, x_pow, u_grid))
        hp = C / up
        zp = E - hp - 0.5 * up**2 / g
        un = float(np.interp(x, x_np, u_grid))
        hn = C / un
        zn = E - hn - 0.5 * un**2 / g
        rows_drift.append((x, up, hp, zp, hp + zp, un, hn, zn, hn + zn))
    write_dat(
        os.path.join(OUT_FIGS, 'ch2_drift_1d.dat'),
        ['x', 'U_pow', 'H_pow', 'Z_pow', 'eta_pow', 'U_c2', 'H_c2', 'Z_c2', 'eta_c2'],
        rows_drift,
    )

    N_max = 18

    def poly_mul(a, b, deg):
        out = np.zeros(deg + 1)
        for i in range(deg + 1):
            if a[i] != 0.0:
                out[i:] += a[i] * b[: deg + 1 - i]
        return out

    def poly_inv(a, deg):
        q = np.zeros(deg + 1)
        inv0 = 1.0 / a[0]
        for k in range(deg + 1):
            s = -np.dot(a[1 : k + 1], q[k - 1 :: -1]) if k > 0 else 1.0
            q[k] = s * inv0
        return q

    def poly_deriv(a):
        out = np.zeros_like(a)
        out[:-1] = a[1:] * np.arange(1, len(a))
        return out

    c = np.zeros(N_max + 1)
    c[0] = 1.0
    for _ in range(N_max + 4):
        invY = poly_inv(c, N_max)
        invY2 = poly_mul(invY, invY, N_max)
        invY3 = poly_mul(invY2, invY, N_max)
        v = poly_deriv(c)
        v2 = poly_mul(v, v, N_max)
        term_shift = -poly_mul(v2, invY, N_max) + (1.0 / 12.0) * poly_mul(v, invY3, N_max)
        rhs = -(1.0 / 24.0) * invY2
        rhs[1:] += term_shift[:-1]
        v_new = np.zeros(N_max + 1)
        for k in range(N_max):
            v_new[k] = 3.0 * rhs[k] / (3.0 * k + 1.0)
        c_new = np.zeros(N_max + 1)
        c_new[0] = 1.0
        for k in range(1, N_max + 1):
            c_new[k] = v_new[k - 1] / k
        c = c_new

    assert abs(c[1] / 3.0 - (-1.0 / 24.0)) < 1e-14, f'c1/3={c[1]/3.0}'
    assert abs(c[2] / 7.0 - (-1.0 / 512.0)) < 1e-14, f'c2/7={c[2]/7.0}'

    sigmas = np.linspace(0.15, 0.65, 50)
    rows_laurent = []
    for s in sigmas:
        F_ref = -1.0 / s + sum((c[n] / (4 * n - 1)) * (s ** (4 * n - 1)) for n in range(1, N_max + 1))
        F_1 = -1.0 / s + (c[1] / 3.0) * (s**3)
        F_2 = F_1 + (c[2] / 7.0) * (s**7)
        F_4 = -1.0 / s + sum((c[n] / (4 * n - 1)) * (s ** (4 * n - 1)) for n in range(1, 5))
        theta = 4.0 * (s**4)
        bnd_2 = (17.0 / (16.0 * s)) * (theta**3) / (11.0 * (1.0 - theta))
        bnd_4 = (17.0 / (16.0 * s)) * (theta**5) / (19.0 * (1.0 - theta))
        rows_laurent.append((s, abs(F_ref - F_1), abs(F_ref - F_2), bnd_2, abs(F_ref - F_4), bnd_4))
    write_dat(
        os.path.join(OUT_FIGS, 'ch2_laurent_err.dat'),
        ['sigma', 'err_N1', 'err_N2', 'bnd_N2', 'err_N4', 'bnd_N4'],
        rows_laurent,
    )
    return {'c1_over_3': float(c[1] / 3.0), 'c2_over_7': float(c[2] / 7.0)}


def generate_ch3_phase_data():
    m0, k0 = 2.5, 6.0
    gs = gamma_star(m0, k0, 0.0)
    M_sad = Anchor(m0, k0, gs - 2.0, 0.0)
    det_sad, br_sad = M_sad.slopes()
    ell_m, lam_m, a_m = br_sad[0]
    ell_p, lam_p, a_p = br_sad[1]

    r_grid = np.linspace(0.68, 1.42, 120)
    H_sonic = r_grid ** (-2.0 / 3.0)
    H_null = []
    for rv in r_grid:
        try:
            hn = brentq(lambda hv: float(M_sad.DN(rv, hv)[1]), 0.45, 2.2)
            H_null.append(hn)
        except ValueError:
            H_null.append(np.nan)

    ref_p_in = reference(M_sad, ell_p, a_p, -1, 0.30)
    ref_p_out = reference(M_sad, ell_p, a_p, +1, 0.42)
    ref_m_in = reference(M_sad, ell_m, a_m, -1, 0.30)
    ref_m_out = reference(M_sad, ell_m, a_m, +1, 0.42)

    s_in = np.linspace(1e-3, min(0.28, ref_p_in['extent'] * 0.98), 45)
    s_out = np.linspace(1e-3, min(0.42, ref_p_out['extent'] * 0.98), 65)
    rho_p = np.concatenate([-s_in[::-1], [0.0], s_out])
    H_p = np.concatenate(
        [
            1.0 - s_in[::-1] * (ell_p + reference_w(ref_p_in, s_in[::-1])),
            [1.0],
            1.0 + s_out * (ell_p + reference_w(ref_p_out, s_out)),
        ]
    )
    r_p = 1.0 + rho_p
    Fr_p = 1.0 / (r_p * (H_p**1.5))

    sm_in = np.linspace(1e-3, min(0.28, ref_m_in['extent'] * 0.98), 45)
    sm_out = np.linspace(1e-3, min(0.42, ref_m_out['extent'] * 0.98), 65)
    rho_m = np.concatenate([-sm_in[::-1], [0.0], sm_out])
    H_m = np.concatenate(
        [
            1.0 - sm_in[::-1] * (ell_m + reference_w(ref_m_in, sm_in[::-1])),
            [1.0],
            1.0 + sm_out * (ell_m + reference_w(ref_m_out, sm_out)),
        ]
    )
    r_m = 1.0 + rho_m

    write_dat(
        os.path.join(OUT_FIGS, 'ch3_phase_curves.dat'),
        ['r', 'H_sonic', 'H_null'],
        list(zip(r_grid, H_sonic, H_null)),
    )
    write_dat(
        os.path.join(OUT_FIGS, 'ch3_phase_sep_plus.dat'),
        ['r', 'H_plus', 'Fr_plus'],
        list(zip(r_p, H_p, Fr_p)),
    )
    write_dat(os.path.join(OUT_FIGS, 'ch3_phase_sep_minus.dat'), ['r', 'H_minus'], list(zip(r_m, H_m)))

    def rhs_desing(tau, y):
        rv, hv = y
        if rv < 0.55 or rv > 1.55 or hv < 0.55 or hv > 1.65:
            return [0.0, 0.0]
        dc, nv, _ = M_sad.DN(rv, hv)
        return [float(dc), float(nv)]

    seeds_orbits = [(0.95, 1.12), (1.05, 0.88), (0.88, 1.06), (1.12, 0.94)]
    for idx, (r0, h0) in enumerate(seeds_orbits):
        sol_f = solve_ivp(rhs_desing, (0.0, 1.2), [r0, h0], max_step=0.01, rtol=1e-9, atol=1e-11)
        sol_b = solve_ivp(rhs_desing, (0.0, -1.2), [r0, h0], max_step=0.01, rtol=1e-9, atol=1e-11)
        rr = np.concatenate([sol_b.y[0][::-1], sol_f.y[0][1:]])
        hh = np.concatenate([sol_b.y[1][::-1], sol_f.y[1][1:]])
        mask = (rr >= 0.70) & (rr <= 1.40) & (hh >= 0.68) & (hh <= 1.46)
        rr, hh = rr[mask], hh[mask]
        sel = np.linspace(0, len(rr) - 1, min(45, len(rr))).astype(int)
        write_dat(
            os.path.join(OUT_FIGS, f'ch3_orbit_{idx}.dat'), ['r', 'H'], list(zip(rr[sel], hh[sel]))
        )

    M_fold = Anchor(m0, k0, gs + 2.0, 0.0)
    Dr, DH, Nr, NH = [float(fn(m0, k0, gs + 2.0, 0.0)) for fn in M_fold._ast['jac_fns']]
    tr_fold = Dr + NH
    det_fold = Dr * NH - DH * Nr
    disc_fold = tr_fold**2 - 4.0 * det_fold
    eigs_fold = np.linalg.eigvals(np.array([[Dr, DH], [Nr, NH]]))

    return {
        'm': m0,
        'k': k0,
        'gamma_star': float(gs),
        'saddle': {
            'delta': 2.0,
            'det_J': float(det_sad),
            'ell_plus': float(ell_p),
            'ell_minus': float(ell_m),
            'lam_plus': float(lam_p),
            'lam_minus': float(lam_m),
        },
        'non_saddle_contrast': {
            'delta': -2.0,
            'det_J': float(det_fold),
            'trace_J': float(tr_fold),
            'discriminant': float(disc_fold),
            'eigenvalues_real': [float(z.real) for z in eigs_fold],
            'eigenvalues_imag': [float(z.imag) for z in eigs_fold],
        },
    }


def _fit_smooth_nn(r_obs, H_obs, Z_obs, seed=0):
    torch.manual_seed(seed)
    r_mid, r_half = 1.425, 0.575
    H_mu, H_sd = float(np.mean(H_obs)), max(float(np.std(H_obs)), 1e-6)
    Z_mu, Z_sd = float(np.mean(Z_obs)), max(float(np.std(Z_obs)), 1e-6)
    x_t = torch.tensor(((r_obs - r_mid) / r_half)[:, None], dtype=torch.float64)
    y_t = torch.tensor(
        np.column_stack([(H_obs - H_mu) / H_sd, (Z_obs - Z_mu) / Z_sd]), dtype=torch.float64
    )
    net = torch.nn.Sequential(
        torch.nn.Linear(1, 20),
        torch.nn.Tanh(),
        torch.nn.Linear(20, 20),
        torch.nn.Tanh(),
        torch.nn.Linear(20, 2),
    )
    opt_a = torch.optim.Adam(net.parameters(), lr=3e-2)
    for _ in range(150):
        opt_a.zero_grad()
        pred = net(x_t)
        loss = torch.mean((pred - y_t) ** 2) + 1e-4 * sum(torch.mean(p**2) for p in net.parameters())
        loss.backward()
        opt_a.step()

    opt_l = torch.optim.LBFGS(net.parameters(), lr=1.0, max_iter=35, line_search_fn='strong_wolfe')

    def closure():
        opt_l.zero_grad()
        pred = net(x_t)
        loss = torch.mean((pred - y_t) ** 2) + 1e-4 * sum(torch.mean(p**2) for p in net.parameters())
        loss.backward()
        return loss

    opt_l.step(closure)

    x_ev = torch.tensor(((r_obs - r_mid) / r_half)[:, None], dtype=torch.float64, requires_grad=True)
    y_ev = net(x_ev)
    (dH_dx,) = torch.autograd.grad(y_ev[:, 0].sum(), x_ev, create_graph=False, retain_graph=True)
    (dZ_dx,) = torch.autograd.grad(y_ev[:, 1].sum(), x_ev, create_graph=False)
    H_hat = H_mu + H_sd * y_ev[:, 0].detach().numpy()
    Z_hat = Z_mu + Z_sd * y_ev[:, 1].detach().numpy()
    dH_dr = (H_sd / r_half) * dH_dx[:, 0].detach().numpy()
    dZ_dr = (Z_sd / r_half) * dZ_dx[:, 0].detach().numpy()
    return H_hat, Z_hat, dH_dr, dZ_dr


def _lnn_forward_HZ(net, r_grid, m_val, k_val, delta_val):
    t = {'m': float(m_val), 'kappa': float(k_val), 'delta': float(delta_val)}
    M, gamma, gs, det, br = B.tuple_model(t, B.F_BEND)
    ell = float(br[1][0])
    rho = r_grid - 1.0
    rh = (rho - B.ANNULUS['rc']) / B.ANNULUS['rs']
    with torch.no_grad():
        rh_t = torch.tensor(rh, dtype=torch.float64)
        nu_t = torch.tensor([B.nu_hat(t)] * len(rho), dtype=torch.float64)
        R_val = net(rh_t, nu_t).numpy()
    H = 1.0 + rho * (ell + rho * R_val)
    Z = integrate_bed(M, r_grid, np.maximum(H, 0.05))
    return H, Z


def _cheb_forward_HZ(r_grid, m_val, k_val, delta_val, n_in=12, n_out=20):
    t = {'m': float(m_val), 'kappa': float(k_val), 'delta': float(delta_val)}
    M, gamma, gs, det, br = B.tuple_model(t, B.F_BEND)
    ell = float(br[1][0])
    cheb_in = collocate(M, ell, -1, B.ANNULUS['sides'][-1], n_in)
    cheb_out = collocate(M, ell, +1, B.ANNULUS['sides'][1], n_out)
    rho = r_grid - 1.0
    H = np.empty_like(r_grid)
    in_mask = rho < 0.0
    out_mask = rho > 0.0
    zero_mask = rho == 0.0
    if np.any(in_mask):
        wi, _ = eval_cheb_side(cheb_in['coeffs'], B.ANNULUS['sides'][-1], -1, rho[in_mask])
        H[in_mask] = 1.0 + rho[in_mask] * (ell + wi)
    if np.any(out_mask):
        wo, _ = eval_cheb_side(cheb_out['coeffs'], B.ANNULUS['sides'][1], +1, rho[out_mask])
        H[out_mask] = 1.0 + rho[out_mask] * (ell + wo)
    if np.any(zero_mask):
        H[zero_mask] = 1.0
    Z = integrate_bed(M, r_grid, np.maximum(H, 0.05))
    return H, Z


def run_backward_discovery(net):
    raw_test = B.sample(B.BOX, B.N_TEST, B.SEED_TEST)
    r_obs = np.linspace(0.85, 2.0, 25)

    truth = []
    for idx, raw in enumerate(raw_test):
        M, gamma, gs, det, br = B.tuple_model(raw, B.F_BEND)
        ell, lam, a = br[1]
        ref_in = reference(M, ell, a, -1, B.ANNULUS['sides'][-1])
        ref_out = reference(M, ell, a, +1, B.ANNULUS['sides'][1])
        H_true = np.empty_like(r_obs)
        for j, rv in enumerate(r_obs):
            rh = rv - 1.0
            if abs(rh) < 1e-12:
                H_true[j] = 1.0
            elif rh < 0.0:
                H_true[j] = 1.0 + rh * (ell + float(reference_w(ref_in, np.array([-rh]))[0]))
            else:
                H_true[j] = 1.0 + rh * (ell + float(reference_w(ref_out, np.array([rh]))[0]))
        Z_true = integrate_bed(M, r_obs, H_true)
        truth.append(
            {
                'index': idx,
                'nu_true': np.array([raw['m'], raw['kappa'], raw['delta']], dtype=float),
                'H_true': H_true,
                'Z_true': Z_true,
                'H_rms': float(np.sqrt(np.mean(H_true**2))),
                'Z_rms': float(np.sqrt(np.mean(Z_true**2))),
            }
        )

    lb = np.array([1.5, 2.0, 1.0])
    ub = np.array([3.5, 10.0, 3.0])
    nu_center = np.array([2.5, 6.0, 2.0])
    nu_span = np.array([2.0, 8.0, 2.0])
    noise_levels = [0.0, 0.005, 0.01, 0.02, 0.05]
    seeds_all = [101, 202]

    summary_rows = []
    detailed = {}

    for sig in noise_levels:
        nn_p_errs, nn_H_errs, nn_Z_errs, nn_times = [], [], [], []
        lnn_p_errs, lnn_H_errs, lnn_Z_errs, lnn_times = [], [], [], []
        cheb_p_errs, cheb_H_errs, cheb_Z_errs, cheb_times = [], [], [], []
        seeds = [seeds_all[0]] if sig == 0.0 else seeds_all

        for seed in seeds:
            rng = np.random.default_rng(seed + int(round(sig * 10000)))
            for tr in truth:
                H_obs = tr['H_true'] + rng.normal(0.0, sig * tr['H_rms'], size=len(r_obs))
                Z_obs = tr['Z_true'] + rng.normal(0.0, sig * tr['Z_rms'], size=len(r_obs))
                nu_true = tr['nu_true']
                scale_H = tr['H_rms']
                scale_Z = max(tr['Z_rms'], 0.25)

                t0 = time.perf_counter()
                H_nn, Z_nn, dH_nn, dZ_nn = _fit_smooth_nn(r_obs, H_obs, Z_obs, seed=seed + tr['index'])
                H_nn_safe = np.maximum(H_nn, 0.10)

                def res_nn_raw(nu):
                    m_v, k_v, d_v = nu
                    gs_v = gamma_star(m_v, k_v, 0.0)
                    M_v = Anchor(m_v, k_v, gs_v - d_v, 0.0)
                    Dc_v, N_v, PZ_v = M_v.DN(r_obs, H_nn_safe)
                    r1 = (Dc_v * dH_nn - N_v) / (H_nn_safe * scale_H)
                    r2 = (dZ_nn - PZ_v) / scale_Z
                    return np.concatenate([r1, r2])

                sol_nn = least_squares(res_nn_raw, nu_center, bounds=(lb, ub), max_nfev=40)
                t_nn = time.perf_counter() - t0
                nu_nn = sol_nn.x
                nn_p_errs.append(float(np.linalg.norm((nu_nn - nu_true) / nu_span) / np.sqrt(3.0)))
                nn_H_errs.append(float(np.max(np.abs(H_nn - tr['H_true']))))
                nn_Z_errs.append(float(np.max(np.abs(Z_nn - tr['Z_true']))))
                nn_times.append(t_nn)

                t0 = time.perf_counter()

                def res_lie_lnn(nu):
                    Hp, Zp = _lnn_forward_HZ(net, r_obs, nu[0], nu[1], nu[2])
                    return np.concatenate([(Hp - H_obs) / scale_H, (Zp - Z_obs) / scale_Z])

                sol_lnn = least_squares(
                    res_lie_lnn, nu_center, bounds=(lb, ub), max_nfev=40, diff_step=1e-4
                )
                t_lnn = time.perf_counter() - t0
                nu_lnn = sol_lnn.x
                H_lnn_rec, Z_lnn_rec = _lnn_forward_HZ(net, r_obs, nu_lnn[0], nu_lnn[1], nu_lnn[2])
                lnn_p_errs.append(float(np.linalg.norm((nu_lnn - nu_true) / nu_span) / np.sqrt(3.0)))
                lnn_H_errs.append(float(np.max(np.abs(H_lnn_rec - tr['H_true']))))
                lnn_Z_errs.append(float(np.max(np.abs(Z_lnn_rec - tr['Z_true']))))
                lnn_times.append(t_lnn)

                t0 = time.perf_counter()

                def res_lie_cheb(nu):
                    try:
                        Hp, Zp = _cheb_forward_HZ(r_obs, nu[0], nu[1], nu[2], n_in=12, n_out=20)
                        if not (np.all(np.isfinite(Hp)) and np.all(np.isfinite(Zp))):
                            return np.full(2 * len(r_obs), 1e3)
                        return np.concatenate([(Hp - H_obs) / scale_H, (Zp - Z_obs) / scale_Z])
                    except Exception:
                        return np.full(2 * len(r_obs), 1e3)

                sol_cheb = least_squares(
                    res_lie_cheb,
                    nu_lnn,
                    bounds=(lb, ub),
                    max_nfev=10,
                    ftol=1e-8,
                    xtol=1e-8,
                    diff_step=1e-4,
                )
                t_cheb = (time.perf_counter() - t0) + t_lnn
                nu_cheb = sol_cheb.x
                H_cheb_rec, Z_cheb_rec = _cheb_forward_HZ(
                    r_obs, nu_cheb[0], nu_cheb[1], nu_cheb[2], n_in=16, n_out=28
                )
                cheb_p_errs.append(float(np.linalg.norm((nu_cheb - nu_true) / nu_span) / np.sqrt(3.0)))
                cheb_H_errs.append(float(np.max(np.abs(H_cheb_rec - tr['H_true']))))
                cheb_Z_errs.append(float(np.max(np.abs(Z_cheb_rec - tr['Z_true']))))
                cheb_times.append(t_cheb)

        rec = {
            'noise_pct': 100.0 * sig,
            'nn_raw_med_param_err': float(np.median(nn_p_errs)),
            'nn_raw_med_H_err': float(np.median(nn_H_errs)),
            'nn_raw_med_Z_err': float(np.median(nn_Z_errs)),
            'nn_raw_mean_ms': float(1e3 * np.mean(nn_times)),
            'lie_lnn_med_param_err': float(np.median(lnn_p_errs)),
            'lie_lnn_med_H_err': float(np.median(lnn_H_errs)),
            'lie_lnn_med_Z_err': float(np.median(lnn_Z_errs)),
            'lie_lnn_mean_ms': float(1e3 * np.mean(lnn_times)),
            'lie_cheb_med_param_err': float(np.median(cheb_p_errs)),
            'lie_cheb_med_H_err': float(np.median(cheb_H_errs)),
            'lie_cheb_med_Z_err': float(np.median(cheb_Z_errs)),
            'lie_cheb_mean_ms': float(1e3 * np.mean(cheb_times)),
        }
        detailed[f'{100.0 * sig:.1f}pct'] = rec
        summary_rows.append(
            (
                rec['noise_pct'],
                rec['nn_raw_med_param_err'],
                rec['lie_lnn_med_param_err'],
                rec['lie_cheb_med_param_err'],
                rec['nn_raw_med_Z_err'],
                rec['lie_lnn_med_Z_err'],
                rec['lie_cheb_med_Z_err'],
                rec['nn_raw_med_H_err'],
                rec['lie_lnn_med_H_err'],
                rec['lie_cheb_med_H_err'],
            )
        )
        print(
            f"[Noise {rec['noise_pct']:4.1f}%] param_err: NN-Raw={rec['nn_raw_med_param_err']:.3e} "
            f"| Lie-LNN={rec['lie_lnn_med_param_err']:.3e} | Lie-Cheb={rec['lie_cheb_med_param_err']:.3e} "
            f"|| bed_Z_err: NN={rec['nn_raw_med_Z_err']:.3e} | LNN={rec['lie_lnn_med_Z_err']:.3e} | Cheb={rec['lie_cheb_med_Z_err']:.3e}"
        )

    write_dat(
        os.path.join(OUT_FIGS, 'ch4_discovery_noise.dat'),
        [
            'noise_pct',
            'nn_param',
            'lnn_param',
            'cheb_param',
            'nn_Z',
            'lnn_Z',
            'cheb_Z',
            'nn_H',
            'lnn_H',
            'cheb_H',
        ],
        summary_rows,
    )
    return detailed


def run_equivariance_analysis(net):
    g_val, kap_val = 1.0, 0.125

    def cubic_ode(x, y):
        U, H, Z = y
        Up = (2.0 * Z) / (3.0 * kap_val * U * U)
        Hp = (2.0 * H - H * Up) / U
        Zp = -(U * (Up - 1.0)) / g_val - Hp
        return [Up, Hp, Zp]

    y0 = np.array([0.70, 0.08, 0.06], dtype=float)
    x0, x1 = 1.0, 1.8
    x_eval = np.linspace(x0, x1, 41)

    eps_grid = np.linspace(-1.0, 1.0, 21)
    tols = [1e-4, 1e-6, 1e-8, 1e-10]
    eq_rows = []
    eq_summary = {}

    for tol in tols:
        sol0 = solve_ivp(
            cubic_ode, (x0, x1), y0, method='RK45', t_eval=x_eval, rtol=tol, atol=tol * 1e-2
        )
        Y0_traj = sol0.y
        errs_tol = []
        times_tol = []
        for eps in eps_grid:
            s = math.exp(eps)
            y0_t = np.array([s * y0[0], (s**2) * y0[1], (s**2) * y0[2]])
            x_t = s * x_eval
            t_s = time.perf_counter()
            sol_t = solve_ivp(
                cubic_ode, (s * x0, s * x1), y0_t, method='RK45', t_eval=x_t, rtol=tol, atol=tol * 1e-2
            )
            times_tol.append(time.perf_counter() - t_s)
            Y_transformed = np.vstack([s * Y0_traj[0], (s**2) * Y0_traj[1], (s**2) * Y0_traj[2]])
            rel_err = float(np.linalg.norm(sol_t.y - Y_transformed) / np.linalg.norm(sol_t.y))
            errs_tol.append(rel_err)
        eq_summary[f'tol_{tol:.0e}'] = {
            'max_equiv_err': float(np.max(errs_tol)),
            'med_equiv_err': float(
                np.median([e for e, ep in zip(errs_tol, eps_grid) if abs(ep) > 1e-9])
            ),
            'mean_ms': float(1e3 * np.mean(times_tol)),
            'errs': errs_tol,
        }
        print(
            f"[m=3 Scaling Equivariance tol={tol:.0e}] med={eq_summary[f'tol_{tol:.0e}']['med_equiv_err']:.3e}, max={eq_summary[f'tol_{tol:.0e}']['max_equiv_err']:.3e}"
        )

    for idx, eps in enumerate(eps_grid):
        eq_rows.append(
            (
                eps,
                max(eq_summary['tol_1e-04']['errs'][idx], 1e-16),
                max(eq_summary['tol_1e-06']['errs'][idx], 1e-16),
                max(eq_summary['tol_1e-08']['errs'][idx], 1e-16),
                max(eq_summary['tol_1e-10']['errs'][idx], 1e-16),
            )
        )
    write_dat(
        os.path.join(OUT_FIGS, 'ch4_equivariance_scaling.dat'),
        ['eps', 'err_1e4', 'err_1e6', 'err_1e8', 'err_1e10'],
        eq_rows,
    )

    t0_raw = B.sample(B.BOX, B.N_TEST, B.SEED_TEST)[0]
    M0, gamma0, gs0, det0, br0 = B.tuple_model(t0_raw, B.F_BEND)
    ell0, _, a0 = br0[1]
    ref_in0 = reference(M0, ell0, a0, -1, B.ANNULUS['sides'][-1])
    ref_out0 = reference(M0, ell0, a0, +1, B.ANNULUS['sides'][1])

    def eval_true_H(r_arr):
        out = np.empty_like(r_arr)
        for j, rv in enumerate(r_arr):
            rh = rv - 1.0
            if abs(rh) < 1e-12:
                out[j] = 1.0
            elif rh < 0:
                out[j] = 1.0 + rh * (ell0 + float(reference_w(ref_in0, np.array([-rh]))[0]))
            else:
                out[j] = 1.0 + rh * (ell0 + float(reference_w(ref_out0, np.array([rh]))[0]))
        return out

    rng_c = np.random.default_rng(42)
    r_samp = rng_c.uniform(0.85, 2.0, 96)
    th_samp = rng_c.uniform(-np.pi, np.pi, 96)
    xy_samp = np.column_stack([r_samp * np.cos(th_samp), r_samp * np.sin(th_samp)])
    H_samp = eval_true_H(r_samp)
    H_c_mu, H_c_sd = float(np.mean(H_samp)), float(np.std(H_samp))

    torch.manual_seed(42)
    cart_net = torch.nn.Sequential(
        torch.nn.Linear(2, 32),
        torch.nn.Tanh(),
        torch.nn.Linear(32, 32),
        torch.nn.Tanh(),
        torch.nn.Linear(32, 1),
    )
    X_c = torch.tensor(xy_samp / 2.0, dtype=torch.float64)
    Y_c = torch.tensor(((H_samp - H_c_mu) / H_c_sd)[:, None], dtype=torch.float64)
    opt_c = torch.optim.Adam(cart_net.parameters(), lr=1e-2)
    for _ in range(400):
        opt_c.zero_grad()
        loss_c = torch.mean((cart_net(X_c) - Y_c) ** 2)
        loss_c.backward()
        opt_c.step()
    opt_cl = torch.optim.LBFGS(
        cart_net.parameters(), lr=1.0, max_iter=60, line_search_fn='strong_wolfe'
    )

    def closure_c():
        opt_cl.zero_grad()
        loss_c = torch.mean((cart_net(X_c) - Y_c) ** 2)
        loss_c.backward()
        return loss_c

    opt_cl.step(closure_c)

    r_probe = np.linspace(0.85, 2.0, 30)
    xy_base = np.column_stack([r_probe, np.zeros_like(r_probe)])
    with torch.no_grad():
        H_cart_base = (
            H_c_mu + H_c_sd * cart_net(torch.tensor(xy_base / 2.0, dtype=torch.float64)).numpy()[:, 0]
        )
    H_lnn_base, _ = _lnn_forward_HZ(
        net, np.hypot(xy_base[:, 0], xy_base[:, 1]), t0_raw['m'], t0_raw['kappa'], t0_raw['delta']
    )

    angles_deg = np.linspace(-180.0, 180.0, 37)
    rot_rows = []
    cart_rot_errs = []
    quot_rot_errs = []
    for deg in angles_deg:
        rad = math.radians(deg)
        c_a, s_a = math.cos(rad), math.sin(rad)
        xy_rot = np.column_stack(
            [c_a * xy_base[:, 0] - s_a * xy_base[:, 1], s_a * xy_base[:, 0] + c_a * xy_base[:, 1]]
        )
        with torch.no_grad():
            H_cart_rot = (
                H_c_mu
                + H_c_sd * cart_net(torch.tensor(xy_rot / 2.0, dtype=torch.float64)).numpy()[:, 0]
            )
        r_rot = np.hypot(xy_rot[:, 0], xy_rot[:, 1])
        H_lnn_rot, _ = _lnn_forward_HZ(net, r_rot, t0_raw['m'], t0_raw['kappa'], t0_raw['delta'])
        e_cart = float(np.linalg.norm(H_cart_rot - H_cart_base) / np.linalg.norm(H_cart_base))
        e_quot = float(np.linalg.norm(H_lnn_rot - H_lnn_base) / np.linalg.norm(H_lnn_base))
        cart_rot_errs.append(e_cart)
        quot_rot_errs.append(e_quot)
        rot_rows.append((deg, max(e_cart, 1e-16), max(e_quot, 1e-16)))

    write_dat(
        os.path.join(OUT_FIGS, 'ch4_equivariance_rotation.dat'),
        ['angle_deg', 'cart_mlp_err', 'lie_quot_err'],
        rot_rows,
    )
    print(
        f"[SO(2) Rotation Equivariance] Cartesian MLP max={max(cart_rot_errs):.3e} | Lie-Quotient max={max(quot_rot_errs):.3e}"
    )
    return {
        'm3_scaling_rk45': eq_summary,
        'so2_rotation': {
            'cart_mlp_max_err': float(max(cart_rot_errs)),
            'cart_mlp_med_err': float(
                np.median([e for e, a in zip(cart_rot_errs, angles_deg) if abs(a) > 1e-9])
            ),
            'lie_quot_max_err': float(max(quot_rot_errs)),
        },
    }


def export_discovery_macros(disc, eqv, ch3):
    d0 = disc['0.0pct']
    d1 = disc['1.0pct']
    d2 = disc['2.0pct']
    d5 = disc['5.0pct']
    macros = {
        'NumDiscNNZeroP': sci_tex(d0['nn_raw_med_param_err'], 2),
        'NumDiscLNNZeroP': sci_tex(d0['lie_lnn_med_param_err'], 2),
        'NumDiscChebZeroP': sci_tex(d0['lie_cheb_med_param_err'], 2),
        'NumDiscNNOneP': sci_tex(d1['nn_raw_med_param_err'], 2),
        'NumDiscLNNOneP': sci_tex(d1['lie_lnn_med_param_err'], 2),
        'NumDiscChebOneP': sci_tex(d1['lie_cheb_med_param_err'], 2),
        'NumDiscNNTwoP': sci_tex(d2['nn_raw_med_param_err'], 2),
        'NumDiscLNNTwoP': sci_tex(d2['lie_lnn_med_param_err'], 2),
        'NumDiscChebTwoP': sci_tex(d2['lie_cheb_med_param_err'], 2),
        'NumDiscNNFiveP': sci_tex(d5['nn_raw_med_param_err'], 2),
        'NumDiscLNNFiveP': sci_tex(d5['lie_lnn_med_param_err'], 2),
        'NumDiscChebFiveP': sci_tex(d5['lie_cheb_med_param_err'], 2),
        'NumDiscNNTwoZ': sci_tex(d2['nn_raw_med_Z_err'], 2),
        'NumDiscLNNTwoZ': sci_tex(d2['lie_lnn_med_Z_err'], 2),
        'NumDiscChebTwoZ': sci_tex(d2['lie_cheb_med_Z_err'], 2),
        'NumDiscNNFiveZ': sci_tex(d5['nn_raw_med_Z_err'], 2),
        'NumDiscLNNFiveZ': sci_tex(d5['lie_lnn_med_Z_err'], 2),
        'NumDiscChebFiveZ': sci_tex(d5['lie_cheb_med_Z_err'], 2),
        'NumDiscLNNMs': f"{d2['lie_lnn_mean_ms']:.1f}",
        'NumDiscChebMs': f"{d2['lie_cheb_mean_ms']:.0f}",
        'NumDiscNNMs': f"{d2['nn_raw_mean_ms']:.0f}",
        'NumEqScaleLoose': sci_tex(eqv['m3_scaling_rk45']['tol_1e-04']['max_equiv_err'], 2),
        'NumEqScaleTight': sci_tex(eqv['m3_scaling_rk45']['tol_1e-10']['max_equiv_err'], 2),
        'NumEqCartMax': sci_tex(eqv['so2_rotation']['cart_mlp_max_err'], 2),
        'NumEqQuotMax': sci_tex(eqv['so2_rotation']['lie_quot_max_err'], 2),
        'NumPhaseDetSad': f"{ch3['saddle']['det_J']:.2f}",
        'NumPhaseDetFold': f"{ch3['non_saddle_contrast']['det_J']:.2f}",
        'NumPhaseEllPlus': f"{ch3['saddle']['ell_plus']:.3f}",
        'NumPhaseEllMinus': f"{ch3['saddle']['ell_minus']:.3f}",
    }
    path = os.path.join(OUT_FIGS, 'numbers_discovery.tex')
    with open(path, 'w') as fh:
        fh.write(
            '% Auto-generated by delivery/planar_ode_experiments.py (--mode discovery); do not hand-edit.\n'
        )
        for k, v in sorted(macros.items()):
            fh.write(f'\\providecommand{{\\{k}}}{{{v}}}\n')
    print('Wrote', path)


def run_discovery():
    t_start = time.perf_counter()
    os.makedirs(OUT_DISC, exist_ok=True)
    os.makedirs(OUT_FIGS, exist_ok=True)

    print('1. Generating Chapter 2 exact 1D drift & cubic Laurent data...')
    ch2 = generate_ch2_data()

    print('2. Generating Chapter 3 (r, H) saddle vs. node phase portrait data...')
    ch3 = generate_ch3_phase_data()

    print('3. Running Chapter 4 Backward Discovery Channel (noisy observations)...')
    net = load_trained_lnn()
    disc = run_backward_discovery(net)

    print('4. Running Chapter 4 Forward Lie-Equivariance Analysis...')
    eqv = run_equivariance_analysis(net)

    export_discovery_macros(disc, eqv, ch3)

    payload = {
        'elapsed_seconds': float(time.perf_counter() - t_start),
        'chapter2_checks': ch2,
        'chapter3_phase_portrait': ch3,
        'chapter4_backward_discovery': disc,
        'chapter4_equivariance': eqv,
    }
    out_json = os.path.join(OUT_DISC, 'discovery_results.json')
    with open(out_json, 'w') as fh:
        json.dump(payload, fh, indent=2)
    print(f'Completed discovery suite in {payload["elapsed_seconds"]:.1f}s -> {out_json}')


def main(argv=None):
    global OUT_PLANAR, OUT_DISC, OUT_FIGS, WEIGHTS_PATH
    parser = argparse.ArgumentParser(
        description='Unified CPU benchmark runner for planar ODEs, figure macros, and backward discovery.'
    )
    parser.add_argument(
        '--mode',
        choices=['all', 'forward', 'figures', 'discovery'],
        default='all',
        help='Which stage(s) to execute (default: all).',
    )
    parser.add_argument(
        '--output-root',
        help='Use a separate directory for planar_ml, data_discovery and figures. '
        'Run forward first when using a new directory.',
    )
    args = parser.parse_args(argv)
    if args.output_root:
        OUT_PLANAR = os.path.join(args.output_root, 'planar_ml')
        OUT_DISC = os.path.join(args.output_root, 'data_discovery')
        OUT_FIGS = os.path.join(args.output_root, 'figures')
        WEIGHTS_PATH = os.path.join(OUT_PLANAR, 'weights_lnn_pinn.npz')
    if args.mode in ('all', 'forward'):
        run_forward()
    if args.mode in ('all', 'figures'):
        export_figures()
    if args.mode in ('all', 'discovery'):
        run_discovery()


if __name__ == '__main__':
    main()
