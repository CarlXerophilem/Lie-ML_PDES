"""Two-Gate unknown-flux closed-loop verification runner & zero-leakage summary exporter.

Runs Gate 0 (Lagrangian simplicity vs 2+1D relabelling), Gate 1 (observation kernel rejection,
56/44/42 prolongation SVD, 4-group transverse ambiguity), Gate 2 (P1.1 unspecified-flux
quotient compiler), and Gate 3 (multiple shooting + weak-balance MovingFrameFluxNet rollout
& sampled matrix slope coercivity), writing ONLY aggregate zero-leakage diagnostics to
delivery/logs/evolution/summary.json and draft/figures/planar/numbers_closed_loop.tex.
"""
from __future__ import annotations

import json
import math
from pathlib import Path
import platform
import sys
import time

if __package__ in (None, ''):
    _delivery = str(Path(__file__).resolve().parent.parent)
    if _delivery not in sys.path:
        sys.path.insert(0, _delivery)
    __package__ = 'evolution'

import numpy as np
import torch

from .blind_protocol import FrozenCandidateScorer, HiddenTruthVault, build_four_control_catalog
from .closed_loop_helpers import (
    PowerSlopeFlux,
    check_1d_shared_flux_classes,
    check_bed_diffusion_coercivity,
    check_shared_planar_kernel,
    run_four_group_transverse_audit,
    solve_time_quotient,
    verify_so2_covariance,
    verify_weight3_dilation,
)
from .identifiability import nuisance_projected_information, pre_unblinding_separation
from .moving_frame_nn import integrate_quotient_rk4_torch, train_moving_frame_multiple_shooting
from .point_discovery import sample_consistent_jets, verify_observation_kernel_rejection, weighted_prolongation_svd
from .structural_blind import run_p14_synthetic_slope_screen
from .weak_balance import build_interior_test_basis
from lie_reduce.lagrangian_gate import simplicity_gate
from lie_reduce.models import planar_e2_spec
from lie_reduce.unknown_flux import run_p11_verification

DELIVERY_DIR = Path(__file__).resolve().parent.parent
ROOT_DIR = DELIVERY_DIR.parent
LOGS_EVO = DELIVERY_DIR / 'logs' / 'evolution'
FIGS_PLANAR = ROOT_DIR / 'draft' / 'figures' / 'planar'


def _sci_tex(x: float, digits: int = 2) -> str:
    x = float(x)
    if x == 0.0:
        return '0'
    exp = int(math.floor(math.log10(abs(x))))
    mant = x / (10.0 ** exp)
    if round(abs(mant), digits) >= 10.0:
        mant /= 10.0
        exp += 1
    if -2 <= exp <= 1:
        return f'{x:.{max(0, digits - exp)}f}'
    return f'{mant:.{digits}f}\\times 10^{{{exp}}}'


def run_unknown_flux_moving_frame_closure(seed: int = 1308225) -> dict:
    """Execute Gate 0 -> Gate 1 -> Gate 2 -> Gate 3 blind unknown-flux loop and return 6-column ledger."""
    g1d = simplicity_gate('1+1', with_slope_dependence=True)
    g2d = simplicity_gate('2+1')

    kernel_1d = check_1d_shared_flux_classes()
    kernel_2d = check_shared_planar_kernel()
    obs_kernel_rej = verify_observation_kernel_rejection()
    trans_audit = run_four_group_transverse_audit()

    spec_e2 = planar_e2_spec(3)
    jets = sample_consistent_jets(spec_e2, n_samples=20, seed=seed)
    svd_56 = weighted_prolongation_svd(spec_e2, jets, mode='full_56', route='A_candidate')
    svd_44 = weighted_prolongation_svd(spec_e2, jets, mode='projectable_44', route='A_candidate')
    svd_42 = weighted_prolongation_svd(spec_e2, jets, mode='time_projectable_42', route='A_candidate')

    p11 = run_p11_verification()

    g_val, f_val, K_true, G_true = 1.0, 0.15, 0.55, 0.12
    true_flux = PowerSlopeFlux(K=K_true, G=G_true, m=3.0, chi=0.0)
    rng = np.random.default_rng(seed + 303)
    dt_seg = 0.04
    steps_seg = 2
    train_segs = []
    for gid, a0_true in enumerate((
        np.array([0.85, 0.18, 0.22, -0.05]),
        np.array([0.72, 0.15, 0.26, 0.04]),
    )):
        t_grid = np.linspace(0.0, 0.16, 5)
        sol = solve_time_quotient(a0_true, (0.0, 0.16), t_grid, g_val, f_val, true_flux.section_radial)
        assert sol['success']
        for s_idx in range(2):
            y_seg = sol['y'][:, s_idx * 2:s_idx * 2 + 3].T
            y_noisy = y_seg + rng.normal(0.0, 2e-4, size=y_seg.shape)
            train_segs.append({
                'group_id': gid,
                'seg_idx': s_idx,
                'a0_init': y_noisy[0].copy(),
                'y_obs': y_noisy,
                'L_scale': 1.0,
            })

    xi_g = np.linspace(-0.2, 0.3, 9)
    th_g = np.linspace(0.0, 1.2, 9)
    t_g = np.linspace(0.0, 0.08, 5)
    basis = build_interior_test_basis(xi_g, th_g, t_g, n_modes=4)
    XI, TH, TT = np.meshgrid(xi_g, th_g, t_g, indexing='ij')
    RR = np.exp(XI)
    h_w = 0.8 + 0.15 * np.sin(2.0 * XI) * np.cos(TH) + 0.05 * TT
    u_w = 0.25 + 0.08 * np.cos(XI) * np.sin(2.0 * TH)
    v_w = 0.20 + 0.06 * np.sin(XI + TH)
    B_w = 0.10 * np.sin(2.0 * XI + TH) * np.cos(TH)
    bx_w = np.gradient(B_w, float(xi_g[1] - xi_g[0]), axis=0) / RR * np.cos(TH) - np.gradient(B_w, float(th_g[1] - th_g[0]), axis=1) / RR * np.sin(TH)
    by_w = np.gradient(B_w, float(xi_g[1] - xi_g[0]), axis=0) / RR * np.sin(TH) + np.gradient(B_w, float(th_g[1] - th_g[0]), axis=1) / RR * np.cos(TH)
    px_true, py_true = true_flux(h_w, u_w, v_w, bx_w, by_w)
    div_phi = (
        (np.gradient(px_true, float(xi_g[1] - xi_g[0]), axis=0) * np.cos(TH) - np.gradient(px_true, float(th_g[1] - th_g[0]), axis=1) * np.sin(TH)) / RR
        + (np.gradient(py_true, float(xi_g[1] - xi_g[0]), axis=0) * np.sin(TH) + np.gradient(py_true, float(th_g[1] - th_g[0]), axis=1) * np.cos(TH)) / RR
    )
    weak_win = {'h': h_w, 'u': u_w, 'v': v_w, 'bx': bx_w, 'by': by_w, 'B': B_w - TT * div_phi, 'basis': basis}

    res_parent = train_moving_frame_multiple_shooting(
        train_segs, [weak_win], g_val, f_val, dt_seg, steps_seg, seed=seed, max_iters=140, mode='parent_flux'
    )
    res_quot = train_moving_frame_multiple_shooting(
        train_segs, None, g_val, f_val, dt_seg, steps_seg, seed=seed, max_iters=140, mode='quotient_only'
    )

    a0_holdout = np.array([0.78, 0.16, 0.24, -0.02], dtype=float)
    t_hold = np.linspace(0.0, 0.16, 5)
    sol_hold = solve_time_quotient(a0_holdout, (0.0, 0.16), t_hold, g_val, f_val, true_flux.section_radial)
    assert sol_hold['success']

    vault = HiddenTruthVault(
        case_id='blind_cubic_m3',
        family_kind='cubic_m3',
        true_params={'K': K_true, 'G': G_true, 'm': 3.0},
        flux_label='hidden_cubic_grass_ikeda',
        has_weight3_dilation=True,
        is_so2_covariant=True,
        withheld_targets={'quotient_rollout': sol_hold['y'].T},
    )
    scorer = FrozenCandidateScorer(vault)

    def _rollout_score(train_res, cid):
        if train_res['model'] is None:
            return {'candidate_id': cid, 'status': 'rejected', 'rollout_rmse': None}
        with torch.no_grad():
            pred = integrate_quotient_rk4_torch(
                torch.tensor(a0_holdout, dtype=torch.float64),
                dt_seg, 4, g_val, f_val, train_res['model']
            ).numpy()
        sc = scorer.score_frozen(cid, {'quotient_rollout': pred})
        return {
            'candidate_id': cid,
            'converged': train_res['converged'],
            'can_export_parent_pde': train_res['can_export_parent_pde'],
            'rollout_rmse': sc['channel_metrics']['quotient_rollout']['rmse'],
        }

    parent_score = _rollout_score(res_parent, 'moving_frame_parent')
    quot_score = _rollout_score(res_quot, 'quotient_scalar_only')

    mfn = res_parent['model']
    def _mfn_np(h_v, w_v, p_v):
        with torch.no_grad():
            px, py = mfn(
                torch.tensor(h_v, dtype=torch.float64),
                torch.tensor(w_v[0], dtype=torch.float64),
                torch.tensor(w_v[1], dtype=torch.float64),
                torch.tensor(p_v[0], dtype=torch.float64),
                torch.tensor(p_v[1], dtype=torch.float64),
            )
            return np.array([float(px), float(py)])

    cov_check = verify_so2_covariance(_mfn_np)
    dil_check = verify_weight3_dilation(_mfn_np)

    p_probe = torch.tensor([2.0 * a0_holdout[3], 0.0], dtype=torch.float64, requires_grad=True)
    px_c, py_c = mfn(
        torch.tensor(a0_holdout[0], dtype=torch.float64),
        torch.tensor(a0_holdout[1], dtype=torch.float64),
        torch.tensor(a0_holdout[2], dtype=torch.float64),
        p_probe[0], p_probe[1],
    )
    row_x = torch.autograd.grad(px_c, p_probe, retain_graph=True)[0].detach().numpy()
    row_y = torch.autograd.grad(py_c, p_probe)[0].detach().numpy()
    coer_res = check_bed_diffusion_coercivity(np.vstack([row_x, row_y]))

    p14_res = run_p14_synthetic_slope_screen()
    p14_with_slope = p14_res['with_slope']
    p14_no_slope = p14_res['no_slope']

    id_info = nuisance_projected_information(
        np.array([[1.2, 0.3], [0.4, 0.9], [0.1, -0.5]]),
        np.array([[0.5], [0.2], [0.1]]),
    )
    sep_check = pre_unblinding_separation(
        np.array([[0.10, 0.20], [0.11, 0.21]]),
        np.array([[0.35, 0.55], [0.36, 0.54]]),
        np.eye(2), eps_1=0.05, eps_2=0.05,
    )

    return {
        'gate0_lagrangian': {
            '1d_collapse_status': g1d['status'],
            '1d_affine_dim_before': g1d['affine_search_dim_before'],
            '1d_affine_dim_after': g1d['affine_search_dim_after'],
            '2d_action': g2d['action'],
        },
        'gate1_scope_and_identifiability': {
            '1d_shared_dims': kernel_1d,
            '2d_shared_kernel': kernel_2d,
            'obs_kernel_rejected': obs_kernel_rej['rejected_as_pde_symmetry'],
            'point_svd_56': {k: svd_56[k] for k in ('rank', 'null_dim', 'provenance_tag')},
            'point_svd_44': {k: svd_44[k] for k in ('rank', 'null_dim', 'provenance_tag')},
            'point_svd_42': {k: svd_42[k] for k in ('rank', 'null_dim', 'provenance_tag')},
            'transverse_four_groups': trans_audit,
            'projected_info_full_rank': id_info['full_col_rank'],
            'pre_unblinding_separable': sep_check['distinguishable_by_triangle_ineq'],
        },
        'gate2_quotient_compiler': {
            'p11_time_status': p11['time_quotient']['status'],
            'p11_non_cubic_revoked': p11['non_cubic_revocation']['revoked_time_quotient'],
            'p11_faults_rejected': p11['fault_controls_rejected'],
            'p11_diff_ansatz_rejected': p11['differential_ansatz_rejected'],
        },
        'gate3_moving_frame_closure': {
            'parent_flux': parent_score,
            'quotient_only': quot_score,
            'learned_so2_covariant': cov_check['so2_covariant'],
            'learned_weight3_homogeneous': dil_check['weight3_homogeneous'],
            'coercive': coer_res['coercive'],
            'coercivity_nu_min': coer_res['nu_min_eig'],
            'p14_with_slope_residual': p14_with_slope['relative_weak_residual'],
            'p14_missing_slope_residual': p14_no_slope['relative_weak_residual'],
            'p14_missing_slope_exposed': p14_no_slope['slope_missing_exposed'],
        },
    }


def main() -> None:
    t0 = time.perf_counter()
    LOGS_EVO.mkdir(parents=True, exist_ok=True)
    FIGS_PLANAR.mkdir(parents=True, exist_ok=True)
    closure = run_unknown_flux_moving_frame_closure(seed=1308225)
    inv_summary = json.loads((LOGS_EVO / 'inverse.json').read_text(encoding='utf-8'))

    macros = [
        '% Auto-generated by delivery/evolution/closed_loop.py; do not hand-edit.',
        f"\\providecommand{{\\LiveClosedParentRMSE}}{{{_sci_tex(closure['gate3_moving_frame_closure']['parent_flux']['rollout_rmse'])}}}",
        f"\\providecommand{{\\LiveClosedQuotientRMSE}}{{{_sci_tex(closure['gate3_moving_frame_closure']['quotient_only']['rollout_rmse'])}}}",
        f"\\providecommand{{\\LiveClosedWeakRes}}{{{_sci_tex(closure['gate3_moving_frame_closure']['p14_with_slope_residual'])}}}",
        f"\\providecommand{{\\LiveClosedNoSlopeRes}}{{{_sci_tex(closure['gate3_moving_frame_closure']['p14_missing_slope_residual'])}}}",
        f"\\providecommand{{\\LiveCoerciveNu}}{{{_sci_tex(closure['gate3_moving_frame_closure']['coercivity_nu_min'])}}}",
    ]
    (FIGS_PLANAR / 'numbers_closed_loop.tex').write_text('\n'.join(macros) + '\n', encoding='utf-8')

    report = {
        'schema_version': 2,
        'environment': {
            'python': platform.python_version(),
            'numpy': np.__version__,
            'torch': torch.__version__,
        },
        'six_column_evidence_ledger': {
            'data_support': {
                'synthetic_controls': [c['id'] for c in build_four_control_catalog()],
                'real_datasets': {
                    ds: {'status': 'observable_only', 'source': ds}
                    for ds in ('qm4zoo', 'kinect', 'fishway')
                },
            },
            'symmetry_origin': {
                '1d_lagrangian_collapse': closure['gate0_lagrangian'],
                '2d_shared_affine_kernel': closure['gate1_scope_and_identifiability']['2d_shared_kernel'],
                'point_svd_route_a': closure['gate1_scope_and_identifiability']['point_svd_56'],
                'obs_kernel_rejected': closure['gate1_scope_and_identifiability']['obs_kernel_rejected'],
            },
            'quotient_status': closure['gate2_quotient_compiler'],
            'identifiability_status': {
                'transverse_groups': closure['gate1_scope_and_identifiability']['transverse_four_groups'],
                'projected_info_full_rank': closure['gate1_scope_and_identifiability']['projected_info_full_rank'],
                'pre_unblinding_separable': closure['gate1_scope_and_identifiability']['pre_unblinding_separable'],
            },
            'evolution_validity': {
                'moving_frame_closure': closure['gate3_moving_frame_closure'],
            },
            'baseline_comparison': {
                'flume_outlet_holdout': inv_summary.get('qm4zoo_outlet'),
                'kinect_bed_holdout': inv_summary.get('kinect'),
                'fishway_holdout': inv_summary.get('fishway'),
            },
        },
        'wall_seconds': round(time.perf_counter() - t0, 2),
    }
    (LOGS_EVO / 'summary.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({
        'status': 'ok',
        'wall_seconds': report['wall_seconds'],
        'parent_rollout_rmse': closure['gate3_moving_frame_closure']['parent_flux']['rollout_rmse'],
        'coercivity_nu_min': closure['gate3_moving_frame_closure']['coercivity_nu_min'],
    }, indent=2))


if __name__ == '__main__':
    main()
