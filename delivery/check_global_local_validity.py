"""Check mathematical witnesses, numerical receipts and source consistency.

Literature priority requires a separate review in lie_backbone_guide.md.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
import re
import subprocess
import sys

import numpy as np
import sympy as sp

DELIVERY_DIR = Path(__file__).resolve().parent
ROOT_DIR = DELIVERY_DIR.parent
if str(DELIVERY_DIR) not in sys.path:
    sys.path.insert(0, str(DELIVERY_DIR))

from evolution.closed_loop_helpers import (
    COND_MAX,
    H_MIN,
    PowerSlopeFlux,
    RADIAL_V_MIN,
    SPEED2_MIN,
    SUBCRITICAL_MARGIN_MIN,
    check_bed_diffusion_coercivity,
    check_wet_subcritical_state,
    solve_time_quotient,
    verify_scale_periodic_energy_structure,
)
from lie_reduce.lagrangian_gate import simplicity_gate
from lie_reduce.unknown_flux import run_p11_verification
from lie_reduce.validation import check_s1_single_valuedness

FORBIDDEN_LEAK_KEYS = {
    'fields', 'weights', 'solution', 'trajectory', 'trajectories',
    'predictions', 'predicted_fields', 'clean_fields', 'coefficients',
    'state_dict', 'neural_weights', 'chi_hat', 'se_chi', 'fitted_params',
}


def _check_rank_counterexample() -> dict:
    m, t, u = sp.symbols('m t u', positive=True)
    a, b, c, d, e, f = coeff = sp.symbols('a b c d e f')
    tau, eta = a + b * t + c * u, d + e * t + f * u
    F = u**m - 1
    Dt = lambda v: sp.diff(v, t) + F * sp.diff(v, u)
    on_shell = eta.diff(t) + F * eta.diff(u) - F * Dt(tau) - eta * F.diff(u)
    split = [-c, -m * e, -m * d, e - f + b - c, f - b + 2 * c - m * f]
    powers = [u ** (2 * m), t * u ** (m - 1), u ** (m - 1), sp.Integer(1), u**m]
    assert sp.simplify(sp.expand(on_shell - sp.Add(*(v * w for v, w in zip(split, powers))))) == 0
    M = sp.Matrix(split).jacobian(coeff)
    det = sp.factor(M[:, 1:].det())
    assert det in (m**3, -(m**3))
    M1 = sp.Matrix(sp.Poly(on_shell.subs(m, 1), t, u).coeffs()).jacobian(coeff)
    assert M1.rank() == 4
    assert sp.simplify(on_shell.subs({m: 1, a: 0, b: 0, c: 0, d: -1, e: 0, f: 1})) == 0
    return {'generic_minor': str(det), 'generic_rank': 5, 'm1_rank': 4}


def _check_saddle_majorant_counterexample() -> dict:
    r, q = sp.symbols('r q', real=True)
    psi = sp.chebyshevt(5, r) / 2
    assert sp.expand(psi) == 8 * r**5 - 10 * r**3 + sp.Rational(5, 2) * r
    z = sp.Symbol('z', real=True)
    polynomial = 16 * z * z - 20 * z + 5
    z_mid = sp.solve(polynomial.diff(z), z)[0]
    pointwise_bound = max(abs(polynomial.subs(z, tv)) for tv in (0, 1, z_mid)) / 2
    assert pointwise_bound == sp.Rational(5, 2)
    Tzero = sp.integrate(q * psi.subs(r, q * r), (q, 0, 1))
    norm = sum(abs(tv) for tv in sp.Poly(Tzero, r).coeffs())
    assert norm == sp.Rational(167, 42) and norm > 1 and pointwise_bound / 3 < 1
    return {'pointwise_K0': str(pointwise_bound), 'actual_image_norm': str(norm)}


def _check_material_and_laurent() -> dict:
    t, x = sp.symbols('t x', real=True)
    g, w = sp.symbols('g w', positive=True)
    phi = t + x + x**3 / 6
    A = phi.diff(x) * phi.diff(t, 2) - g * phi.diff(x, 2) / phi.diff(x) ** 2
    Tm = phi.diff(t, x) / phi.diff(x)
    P = A.diff(t) - Tm.diff(x)
    L = P - (phi.diff(t) * A / phi.diff(x)).diff(x)
    assert P == 0 and sp.cancel(L - 8 * g * (2 - 5 * x * x) / (2 + x * x) ** 4) == 0 and L.subs(x, 0) == g
    p = w / x**2
    A_s = sp.expand(2 * x * p * p + 4 * x * x * p * p.diff(x) - g * p.diff(x) / (p * p))
    J_s = sp.expand(8 * x * x * p * (p + x * p.diff(x)))
    assert sp.expand(-2 * A_s - sp.Rational(3, 4) * J_s.diff(x)) == -4 * g * x / w
    return {'E_L_at_0': str(L.subs(x, 0)), 'leading_cancelled_power': -3}


def _check_swirl_specialization() -> dict:
    r, f, G, g, H = sp.symbols('r f G g H', positive=True)
    m, c, K, C1, C2, C3 = sp.symbols('m c K C1 C2 C3', real=True)
    V, W, qr = C1 / (r * H), C2 / r - f * r / 2, C3 / r - c * r / 2
    S = V**2 + W**2
    PZ = (K * V - qr * S ** (-(m - 1) / 2)) / G
    D = g * H - V**2
    N = H * (S / r + f * W - g * PZ)
    zero_flow = {C1: 0, C2: 0, C3: 0}
    bowl_slope = c * r ** (2 - m) / (2 * G * (f / 2) ** (m - 1))
    assert sp.powsimp(sp.simplify(PZ.subs(zero_flow) - bowl_slope)) == 0
    assert sp.simplify(D.subs(zero_flow) - g * H) == 0
    assert sp.simplify((N / D + PZ).subs(zero_flow) + f**2 * r / (4 * g)) == 0
    W_prescribed = sp.Function('W')(r)
    theta_balance = V * sp.diff(r * W_prescribed + f * r**2 / 2, r)
    assert theta_balance.subs(C1, 0) == 0
    return {'zero_throughflow_matches_bowl': True}


def tier1_local_validity() -> dict:
    g1 = simplicity_gate('1+1', with_slope_dependence=True)
    g2 = simplicity_gate('2+1')
    assert g1['status'] == 'collapsed_to_compatible_scalar'
    assert g1['affine_search_dim_before'] == 30 and g1['affine_search_dim_after'] == 12
    assert g2['infinite_gauge_on_uniform_parcel_map']

    rank_w = _check_rank_counterexample()
    maj_w = _check_saddle_majorant_counterexample()
    mat_w = _check_material_and_laurent()
    swirl_w = _check_swirl_specialization()

    p11 = run_p11_verification()
    assert p11['time_quotient']['status'] == 'quotient_verified'

    reg = verify_scale_periodic_energy_structure()
    assert reg['symmetric_A1'] and reg['symmetric_A2'] and reg['bed_divergence_identity_zero']

    D_p_coercive = np.array([[-0.5, 0.08], [0.08, -0.45]])
    coer_ok = check_bed_diffusion_coercivity(D_p_coercive, d_q_d_Z_section=-1.0, chi_skew_test=True)
    assert coer_ok['coercive'] and coer_ok['skew_chi_invariance_max_diff'] < 1e-15

    D_p_indef = np.array([[-0.5, 1.5], [1.5, -0.45]])
    coer_bad = check_bed_diffusion_coercivity(D_p_indef, d_q_d_Z_section=-1.0)
    assert not coer_bad['coercive']

    return {
        'status': 'verified',
        '1d_lagrangian_collapse': '30->12',
        '2d_relabelling_obstruction': True,
        'rank_counterexample': rank_w,
        'saddle_majorant_counterexample': maj_w,
        'material_and_laurent': mat_w,
        'swirl_specialization': swirl_w,
        'p11_quotient_verified': True,
        'app_a4_energy_identities': True,
        'coercivity_nu_min': coer_ok['nu_min_eig'],
        'section_only_insufficient_witnessed': True,
    }


def tier2_lean_kernel() -> dict:
    elan = Path.home() / '.elan' / 'bin' / ('elan.exe' if os.name == 'nt' else 'elan')
    lean_bin = 'elan' if not elan.exists() else str(elan)
    lean_file = DELIVERY_DIR / 'formal' / 'CompactArithmetic.lean'
    try:
        res = subprocess.run(
            [lean_bin, 'run', 'leanprover/lean4:v4.33.0', 'lean', str(lean_file)],
            cwd=str(ROOT_DIR), capture_output=True, text=True,
        )
    except FileNotFoundError:
        return {'status': 'skipped_elan_missing', 'lean_file': str(lean_file)}
    if res.returncode != 0:
        raise AssertionError(f'Lean 4 kernel check failed:\n{res.stdout}\n{res.stderr}')
    assert 'sorryAx' not in res.stdout
    for thm in (
        'laurentRationals',
        'picardRationals',
        'eulerWeightWitness',
        'quotientWeightAndDivergenceWitness',
        'transverseAmbiguityWitness',
        'observationKernelRejectionWitness',
    ):
        assert thm in res.stdout, f'Missing #print axioms output for {thm}'
    return {'status': 'kernel_verified', 'theorems_checked': 6}


def tier3_global_and_gronwall() -> dict:
    r, th = sp.symbols('r theta', positive=True)
    H, V, W, Z = [sp.Function(nm)(r) for nm in ('H', 'V', 'W', 'Z')]
    assert check_s1_single_valuedness((H, V * sp.cos(th) - W * sp.sin(th), V * sp.sin(th) + W * sp.cos(th), Z), th)

    x, y = sp.symbols('x y', real=True)
    om_x, om_y = -y / (x**2 + y**2), x / (x**2 + y**2)
    assert sp.simplify(sp.diff(om_y, x) - sp.diff(om_x, y)) == 0
    t_sym = sp.Symbol('t', real=True)
    integrand = sp.simplify((om_x.subs({x: sp.cos(t_sym), y: sp.sin(t_sym)}) * (-sp.sin(t_sym))
                             + om_y.subs({x: sp.cos(t_sym), y: sp.sin(t_sym)}) * sp.cos(t_sym)))
    assert sp.integrate(integrand, (t_sym, 0, 2 * sp.pi)) == 2 * sp.pi

    g, f, K, G = 1.0, 0.15, 0.55, 0.12
    a0 = np.array([0.85, 0.18, 0.22, -0.05], dtype=float)
    t_eval = np.linspace(0.0, 0.24, 25)
    f_ref = PowerSlopeFlux(K=K, G=G, m=3.0)
    delta_q = 1e-4
    q_pert = lambda H, V, W, Z: float(f_ref.section_radial(H, V, W, Z)) + delta_q
    s_ref = solve_time_quotient(a0, (0.0, 0.24), t_eval, g, f, f_ref.section_radial)
    s_per = solve_time_quotient(a0, (0.0, 0.24), t_eval, g, f, q_pert)
    assert s_ref['success'] and s_per['success']
    err_t = np.linalg.norm(s_per['y'] - s_ref['y'], axis=0)
    L_est = 4.0 * max(1.0, g + K + G)
    delta_F = 4.0 * delta_q + 1e-9
    gronwall_bound = (delta_F / L_est) * (np.exp(L_est * t_eval) - 1.0)
    assert np.all(err_t <= gronwall_bound + 1e-12)

    assert not check_wet_subcritical_state(1e-8, 0.2, 0.1, 1.0)['admissible']
    assert not check_wet_subcritical_state(1.0, 1e-6, 0.0, 1.0)['admissible']
    assert not check_wet_subcritical_state(1.0, 0.99, 0.0, 1.0)['admissible']

    return {
        'status': 'verified',
        's1_single_valued': True,
        'multiply_connected_period_obstruction_checked': True,
        'gronwall_bound_holds': True,
        'max_trajectory_err': float(np.max(err_t)),
        'max_gronwall_bound': float(np.max(gronwall_bound)),
        'thresholds': {
            'H_MIN': H_MIN,
            'SPEED2_MIN': SPEED2_MIN,
            'SUBCRITICAL_MARGIN_MIN': SUBCRITICAL_MARGIN_MIN,
            'RADIAL_V_MIN': RADIAL_V_MIN,
            'COND_MAX': COND_MAX,
        },
        'declared_non_extensions': [
            'sonic_fold_continuation_past_det_J_zero',
            'shocks_and_dry_bed_degeneracy',
            'unselected_radial_jump_radius_from_boundary_data',
            'deferred_EP_EL_direct_continuation',
        ],
    }


def _scan_zero_leakage(obj, path: str = '') -> None:
    if isinstance(obj, dict):
        for k, v in obj.items():
            if str(k).lower() in FORBIDDEN_LEAK_KEYS:
                raise AssertionError(f'Forbidden raw field/weight/trajectory key at {path}.{k}')
            _scan_zero_leakage(v, f'{path}.{k}')
    elif isinstance(obj, list):
        for i, item in enumerate(obj):
            _scan_zero_leakage(item, f'{path}[{i}]')
    elif isinstance(obj, float):
        if not np.isfinite(obj):
            raise AssertionError(f'Non-finite float at {path}: {obj}')


def validate_ledger(data):
    """Check the restricted receipt against the three frozen observation records."""
    _scan_zero_leakage(data)
    assert data['schema_version'] == 3
    ledger = data['six_column_evidence_ledger']
    assert ledger['quotient_status']['p11_time_status'] == 'quotient_verified'
    assert ledger['symmetry_origin']['known_cubic_jet_check']['provenance_tag'] == 'sampled_only'
    design = ledger['identifiability_status']['training_weak_design']
    assert design['weak_rank'] == design['weak_columns'] == 7
    assert design['cross_rms'] > 1e-8 and design['min_singular_value'] > 0
    closure = ledger['evolution_validity']['moving_frame_closure']
    for mode in ('parent_flux','quotient_only'):
        assert closure[mode]['converged'] is True
        assert closure[mode]['can_export_parent_pde'] is False
        assert closure[mode]['rollout_rmse'] >= 0
    assert closure['symmetry_source'] == 'imposed_and_sample_checked'
    metrics = closure['independent']
    trials = metrics['trials']
    assert metrics['validation_draws'] == len(trials) == 3
    assert closure['coercive'] and closure['coercivity_nu_min'] == metrics['sampled_min_diffusion'] > 0
    for row in trials:
        assert row['sampled_min_diffusion'] > 0 and row['off_orbit_probes'] == 64
        assert row['horizon'] == .08
        assert all(row[key] >= 0 for key in ('off_orbit_bed_rmse','on_orbit_cloud_ode_rmse',
            'off_orbit_alternative_rmse','off_orbit_persistence_rmse','spatial_difference',
            'time_difference','reference_difference','fixed_pair_bed_rms','pair_resolution_rms'))
    for key in trials[0]:
        aggregate = min if key == 'sampled_min_diffusion' else np.median
        assert metrics[key] == aggregate([r[key] for r in trials])
    inv = json.loads((DELIVERY_DIR/'logs/evolution/inverse.json').read_text(encoding='utf-8'))
    for ds in ('qm4zoo', 'kinect', 'fishway'):
        assert inv[ds]['identified_pde'] is None
        assert ledger['data_support']['real_datasets'][ds]['status'] == 'observable_only'
    assert ledger['baseline_comparison'] == {
        'flume_outlet_holdout': inv['qm4zoo']['reported'],
        'kinect_bed_holdout': inv['kinect'],
        'fishway_holdout': inv['fishway'],
    }
    return dict(status='verified', restricted_fit_only=True, empirical_channels_only=True)


def tier4_dual_and_ledger_audit():
    path = DELIVERY_DIR/'logs/evolution/summary.json'
    from evolution.closed_loop import paper_macros
    data = json.loads(path.read_text(encoding='utf-8'))
    result = validate_ledger(data)
    closure = data['six_column_evidence_ledger']['evolution_validity']['moving_frame_closure']
    tex = ROOT_DIR / 'draft/figures/planar/numbers_closed_loop.tex'
    assert tex.read_text(encoding='utf-8') == paper_macros(closure), 'stale thesis metrics'
    return result


def tier5_source_consistency() -> dict:
    """Verify source metadata and citations."""
    tex_path = ROOT_DIR / 'draft' / 'dissertation_wku_compact.tex'
    tex = tex_path.read_text(encoding='utf-8')
    bib_start = tex.index('\\begin{thebibliography}')
    bib_end = tex.index('\\end{thebibliography}')
    bib_count = tex[bib_start:bib_end].count('\\bibitem')
    assert bib_count >= 40, f'Unexpected bibliography shrink: {bib_count}'
    assert '\\label{app:ai}' in tex
    assert '\\label{sec:closed-loop}' in tex
    assert 'does not demonstrate an end-to-end neural advantage at matched accuracy' in tex

    # Verify every delivery/... path referenced in manuscript exists on disk
    cited_paths = sorted(set(re.findall(r'delivery/[A-Za-z0-9_./-]+\.(?:py|sh|md|lean|txt|json)', tex)))
    missing_cited = [p for p in cited_paths if not (ROOT_DIR / p).exists()]
    assert not missing_cited, f'Missing manuscript-cited files: {missing_cited}'

    # Verify Lean 4 workflow & toolchain presence
    workflow_yml = ROOT_DIR / '.github' / 'workflows' / 'verify.yml'
    toolchain = DELIVERY_DIR / 'formal' / 'lean-toolchain'
    assert workflow_yml.exists() and 'CompactArithmetic.lean' in workflow_yml.read_text(encoding='utf-8')
    assert toolchain.exists()

    return {
        'status': 'verified',
        'topics_for_manual_review': [
            'jet_space_EP_vs_EL_and_gate0_1form_collapse',
            'unrestricted_1d_smooth_to_affine_strata_and_m5_uniform_rows',
            'planar_E2_briot_bouquet_saddle_and_swirl_bowl',
            'two_gate_unknown_flux_moving_frame_and_matrix_coercivity',
        ],
        'credibility_guards': {
            'bibliography_items_intact': bib_count,
            'ai_disclosure_present': True,
            'honest_ml_baseline_statement': True,
            'all_manuscript_delivery_paths_exist': len(cited_paths),
            'ci_lean4_and_symbolic_workflow_present': True,
        },
    }


def main() -> None:
    report = {
        'tier1_local_validity': tier1_local_validity(),
        'tier2_lean_kernel': tier2_lean_kernel(),
        'tier3_global_and_gronwall': tier3_global_and_gronwall(),
        'tier4_dual_and_ledger': tier4_dual_and_ledger_audit(),
        'tier5_source_consistency': tier5_source_consistency(),
    }
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
