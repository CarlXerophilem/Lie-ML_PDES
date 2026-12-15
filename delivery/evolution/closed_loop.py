"""Replay the restricted synthetic flux fit and compare independent evolutions.

Only aggregate diagnostics leave the run. The controls on a prescribed
equation and the three empirical readout studies are kept separate.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
import platform
import sys
import time

if __package__ in (None, ""):
    _delivery = str(Path(__file__).resolve().parent.parent)
    if _delivery not in sys.path:
        sys.path.insert(0, _delivery)
    __package__ = "evolution"

import numpy as np
import scipy

from .cloud import Cloud, Locations, Sensors, WIDTH, sites
from .transverse import wave
from .closed_loop_helpers import (
    PowerSlopeFlux,
    check_1d_shared_flux_classes,
    check_shared_planar_kernel,
    run_four_group_transverse_audit,
    solve_time_quotient,
    verify_so2_covariance,
    verify_weight3_dilation,
)
from .identifiability import pre_unblinding_separation
from .moving_frame_nn import FeatureFlux, weak_design, train_moving_frame_multiple_shooting
from .point_discovery import (
    sample_consistent_jets,
    verify_observation_kernel_rejection,
    weighted_prolongation_svd,
)
from .weak_balance import build_interior_test_basis
from lie_reduce.lagrangian_gate import simplicity_gate
from lie_reduce.models import planar_e2_spec
from lie_reduce.unknown_flux import run_p11_verification

DELIVERY_DIR = Path(__file__).resolve().parent.parent
ROOT_DIR = DELIVERY_DIR.parent
LOGS_EVO = DELIVERY_DIR / "logs" / "evolution"


def _sci_tex(x: float, digits: int = 2) -> str:
    x = float(x)
    if x == 0.0:
        return "0"
    exp = int(math.floor(math.log10(abs(x))))
    mant = x / (10.0**exp)
    if round(abs(mant), digits) >= 10.0:
        mant /= 10.0
        exp += 1
    if -2 <= exp <= 1:
        return f"{x:.{max(0, digits - exp)}f}"
    return f"{mant:.{digits}f}\\times 10^{{{exp}}}"


def _initial(sites, section, perturb=None):
    """Use the point action only at initialization. Perturb the two gradients independently."""
    H, V, W, Z = section
    c, s = sites.cs, sites.sn
    h, b = np.full(sites.n, H), np.full(sites.n, Z)
    if perturb is not None:
        h += 0.032 * wave(sites.points, perturb, WIDTH)
        b += 0.008 * wave(sites.points, perturb + 1, WIDTH)
    return np.stack([h, h * (V * c - W * s), h * (W * c + V * s), b])


def _window(seed, section, params, chi):
    """Synchronized interior readings from a free cloud, with no labels passed to the fit."""
    cloud = Cloud(sites(1024, seed))
    xi = np.linspace(-0.36, 0.36, 23)
    angle = np.linspace(0.1, 2.8, 25)
    times = np.linspace(0.0, 0.08, 13)
    X, T = np.meshgrid(xi, angle, indexing="ij")
    sensors = Sensors(cloud, np.column_stack([X.ravel(), T.ravel()]))
    state = _initial(cloud, section, seed + 11)
    frames = [sensors.sample(state)]
    for dt in np.diff(times):
        state, _ = cloud.evolve(state, params, dt, chi=chi)
        frames.append(sensors.sample(state))
    h, V, W, B = np.stack(frames, axis=-1).reshape(4, len(xi), len(angle), len(times))
    c, s, r = np.cos(T)[..., None], np.sin(T)[..., None], np.exp(X)[..., None]

    def gradient(field):
        a, b = np.gradient(field, xi, angle, axis=(0, 1), edge_order=2)
        return (c * a - s * b) / r, (s * a + c * b) / r

    bx, by = gradient(B)
    hx, hy = gradient(h)
    return dict(
        h=h,
        u=V * c - W * s,
        v=V * s + W * c,
        B=B,
        bx=bx,
        by=by,
        hx=hx,
        hy=hy,
        basis=build_interior_test_basis(xi, angle, times, n_modes=24),
    )


def _rmse(x):
    return float(np.sqrt(np.mean(np.square(x))))


def _validation(net, seed, section, params, chi):
    """One frozen candidate. Never use an orbit prediction as an off-orbit target."""
    g, _, _, f = params

    def flux(h, w, p):
        return np.asarray(net(h, *w, *p))

    if not (
        verify_so2_covariance(flux)["so2_covariant"]
        and verify_weight3_dilation(flux)["weight3_homogeneous"]
    ):
        raise ArithmeticError("incompatible tile action")
    geometry = sites(128, seed + 31)[:64]
    probes = Locations(geometry)
    horizon = 0.08

    # A fresh off-orbit trajectory, with different truth and prediction point sets.
    def predict(n, draw, model, perturb, strength=0.0, cfl=0.24):
        cloud = Cloud(sites(n, draw))
        state = _initial(cloud, section, perturb)
        q, _ = cloud.evolve(
            state,
            params if model is None else (g, f),
            horizon,
            chi=strength,
            cfl=cfl,
            closure=model,
        )
        return Sensors(cloud, geometry).sample(q)

    dual = solve_time_quotient(section, (0, horizon), [0, horizon], g, f, net.section_quotient_q)
    if not dual["success"]:
        raise ArithmeticError(dual["reason"])
    expected = probes.unpack(_initial(probes, dual["y"][:, -1]))
    net.min_nu = np.inf
    invariant = predict(1024, seed + 32, net, None)
    perturb = seed + 33
    low = predict(4096, seed + 34, net, perturb)
    high = predict(8192, seed + 35, net, perturb)
    half = predict(8192, seed + 35, net, perturb, cfl=0.12)
    # A single fixed transverse contrast. Its radial readout is identical.
    alt_weights = net.weights.copy()
    alt_weights[5] += 0.1
    alt = predict(8192, seed + 35, FeatureFlux(alt_weights), perturb)
    alt_low = predict(4096, seed + 34, FeatureFlux(alt_weights), perturb)
    # Resolution differences are diagnostics, not rigorous error radii.
    sep = pre_unblinding_separation(
        high[3], alt[3], None, np.linalg.norm(low[3] - high[3]), np.linalg.norm(alt_low[3] - alt[3])
    )
    coarse_reference = predict(8192, seed + 37, None, perturb, chi)
    target = predict(16384, seed + 36, None, perturb, chi)
    initial = probes.unpack(_initial(probes, section, perturb))
    return dict(
        on_orbit_cloud_ode_rmse=_rmse(invariant - expected),
        reference_difference=_rmse(coarse_reference[3] - target[3]),
        off_orbit_bed_rmse=_rmse(high[3] - target[3]),
        off_orbit_persistence_rmse=_rmse(initial[3] - target[3]),
        off_orbit_alternative_rmse=_rmse(alt[3] - target[3]),
        spatial_difference=_rmse(low[3] - high[3]),
        time_difference=_rmse(half[3] - high[3]),
        off_orbit_probes=len(geometry),
        horizon=horizon,
        sampled_min_diffusion=net.min_nu,
        fixed_pair_bed_rms=sep["d_star_upper_bound"] / np.sqrt(len(geometry)),
        pair_resolution_rms=sep["budget_sum"] / np.sqrt(len(geometry)),
    )


def fit_and_validate(seed):
    # The simulator and scorer know the synthetic law. Only section observations,
    # sampled windows and the two water constants reach the fitting function.
    params = (1.0, 0.55, 0.12, 0.15)
    g, K, G, f = params
    chi = 0.04
    truth = PowerSlopeFlux(K=K, G=G, m=3.0, chi=chi)
    rng = np.random.default_rng(seed + 303)
    train_segs, windows = [], []
    times = np.linspace(0.0, 0.16, 5)
    for gid, section in enumerate(([0.85, 0.18, 0.22, -0.05], [0.72, 0.15, 0.26, 0.04])):
        sol = solve_time_quotient(section, (0.0, 0.16), times, g, f, truth.section_radial)
        if not sol["success"]:
            raise ArithmeticError(sol["reason"])
        noisy = sol["y"].T + rng.normal(0.0, 2e-4, size=(5, 4))
        for j in range(2):
            train_segs.append(
                dict(group_id=gid, seg_idx=j, a0_init=noisy[2 * j], y_obs=noisy[2 * j : 2 * j + 3])
            )
        windows.append(_window(seed + gid, section, params, chi))

    def fit(mode):
        result = train_moving_frame_multiple_shooting(
            train_segs, windows if mode == "parent_flux" else None, g, f, 0.04, 2, mode=mode
        )
        if not result["converged"] or result["model"] is None:
            raise ArithmeticError(f"{mode} fit rejected: {result['reason']}")
        return result

    parent, scalar = fit("parent_flux"), fit("quotient_only")
    section = np.array([0.78, 0.16, 0.24, -0.02])
    net = parent["model"]
    trials = [_validation(net, seed + i, section, params, chi) for i in (0, 100, 200)]
    independent = {k: float(np.median([row[k] for row in trials])) for k in trials[0]}
    independent["sampled_min_diffusion"] = min(row["sampled_min_diffusion"] for row in trials)
    independent["validation_draws"] = len(trials)
    independent["trials"] = trials
    # A separate window scores the nested weak dictionaries on unseen data.
    X, y = (np.concatenate(items) for items in zip(*(weak_design(w) for w in windows)))
    point_only = np.linalg.lstsq(X[:, :3], y, rcond=None)[0]
    Xtest, ytest = weak_design(_window(seed + 400, section, params, chi))
    independent["heldout_weak_rms"] = _rmse(Xtest @ net.weights - ytest)
    independent["point_only_weak_rms"] = _rmse(Xtest[:, :3] @ point_only - ytest)
    independent["weak_only_rms"] = _rmse(Xtest @ np.linalg.lstsq(X, y, rcond=None)[0] - ytest)
    hold = solve_time_quotient(section, (0.0, 0.16), times, g, f, truth.section_radial)
    if not hold["success"]:
        raise ArithmeticError(hold["reason"])

    def score(result):
        pred = solve_time_quotient(
            section, (0.0, 0.16), times, g, f, result["model"].section_quotient_q
        )
        if not pred["success"]:
            raise ArithmeticError(pred["reason"])
        return dict(
            rollout_rmse=_rmse(pred["y"][:, 1:] - hold["y"][:, 1:]),
            converged=result["converged"],
            can_export_parent_pde=False,
        )

    return score(parent), score(scalar), parent["evidence"], independent


def run_unknown_flux_moving_frame_closure(seed: int = 1308225) -> dict:
    """Combine symbolic controls and the conditional synthetic replay."""
    g1d = simplicity_gate("1+1", with_slope_dependence=True)
    g2d = simplicity_gate("2+1")

    kernel_1d = check_1d_shared_flux_classes()
    kernel_2d = check_shared_planar_kernel()
    obs_kernel_rej = verify_observation_kernel_rejection()
    trans_audit = run_four_group_transverse_audit()

    spec_e2 = planar_e2_spec(3)
    jets = sample_consistent_jets(spec_e2, n_samples=20, seed=seed)
    svd_56 = weighted_prolongation_svd(spec_e2, jets, mode="full_56", route="A_candidate")
    svd_44 = weighted_prolongation_svd(spec_e2, jets, mode="projectable_44", route="A_candidate")
    svd_42 = weighted_prolongation_svd(
        spec_e2, jets, mode="time_projectable_42", route="A_candidate"
    )

    p11 = run_p11_verification()

    parent_score, quot_score, evidence, independent = fit_and_validate(seed)

    return {
        "gate0_lagrangian": {
            "1d_collapse_status": g1d["status"],
            "1d_affine_dim_before": g1d["affine_search_dim_before"],
            "1d_affine_dim_after": g1d["affine_search_dim_after"],
            "2d_action": g2d["action"],
        },
        "gate1_scope_and_identifiability": {
            "1d_shared_dims": kernel_1d,
            "2d_shared_kernel": kernel_2d,
            "obs_kernel_rejected": obs_kernel_rej["rejected_as_pde_symmetry"],
            "point_svd_56": {k: svd_56[k] for k in ("rank", "null_dim", "provenance_tag")},
            "point_svd_44": {k: svd_44[k] for k in ("rank", "null_dim", "provenance_tag")},
            "point_svd_42": {k: svd_42[k] for k in ("rank", "null_dim", "provenance_tag")},
            "transverse_four_groups": trans_audit,
            "training_weak_design": evidence,
        },
        "gate2_quotient_compiler": {
            "p11_time_status": p11["time_quotient"]["status"],
            "p11_non_cubic_revoked": p11["non_cubic_revocation"]["revoked_time_quotient"],
            "p11_faults_rejected": p11["fault_controls_rejected"],
            "p11_diff_ansatz_rejected": p11["differential_ansatz_rejected"],
        },
        "gate3_moving_frame_closure": {
            "parent_flux": parent_score,
            "quotient_only": quot_score,
            "symmetry_source": "imposed_and_sample_checked",
            "coercive": independent["sampled_min_diffusion"] > 0,
            "coercivity_nu_min": independent["sampled_min_diffusion"],
            "independent": independent,
        },
    }


def paper_macros(closure):
    stats = closure["independent"]
    macros = [
        "% Auto-generated by delivery/evolution/closed_loop.py; do not hand-edit.",
        f"\\providecommand{{\\LiveClosedParentRMSE}}{{{_sci_tex(closure['parent_flux']['rollout_rmse'])}}}",
        f"\\providecommand{{\\LiveClosedQuotientRMSE}}{{{_sci_tex(closure['quotient_only']['rollout_rmse'])}}}",
        f"\\providecommand{{\\LiveClosedWeakRes}}{{{_sci_tex(stats['weak_only_rms'])}}}",
        f"\\providecommand{{\\LiveClosedNoSlopeRes}}{{{_sci_tex(stats['point_only_weak_rms'])}}}",
        f"\\providecommand{{\\LiveCoerciveNu}}{{{_sci_tex(closure['coercivity_nu_min'])}}}",
    ]
    for key, label in (
        ("off_orbit_bed_rmse", "OffBed"),
        ("off_orbit_persistence_rmse", "Persistence"),
        ("off_orbit_alternative_rmse", "Alternative"),
        ("spatial_difference", "Spatial"),
        ("reference_difference", "Reference"),
        ("on_orbit_cloud_ode_rmse", "Dual"),
        ("time_difference", "Temporal"),
        ("heldout_weak_rms", "HeldWeak"),
    ):
        macros.append(r"\providecommand{\LiveClosed" + label + "}{" + _sci_tex(stats[key]) + "}")
    return "\n".join(macros) + "\n"


def main() -> None:
    t0 = time.perf_counter()
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", type=Path)
    options = parser.parse_args()
    logs = figures = options.output_dir or ROOT_DIR / "build/reproduction/closed_loop"
    logs.mkdir(parents=True, exist_ok=True)
    closure = run_unknown_flux_moving_frame_closure(seed=1308225)
    inv_summary = json.loads((LOGS_EVO / "inverse.json").read_text(encoding="utf-8"))

    formatted = paper_macros(closure["gate3_moving_frame_closure"])
    (figures / "numbers_closed_loop.tex").write_text(formatted, encoding="utf-8")

    report = {
        "schema_version": 3,
        "environment": {
            "python": platform.python_version(),
            "numpy": np.__version__,
            "scipy": scipy.__version__,
        },
        "six_column_evidence_ledger": {
            "data_support": {
                "synthetic_scope": "specified water rows, assumed SO(2) and weight three, restricted feature map",
                "real_datasets": {
                    ds: {"status": "observable_only", "source": ds}
                    for ds in ("qm4zoo", "kinect", "fishway")
                },
            },
            "symmetry_origin": {
                "1d_lagrangian_collapse": closure["gate0_lagrangian"],
                "2d_shared_affine_kernel": closure["gate1_scope_and_identifiability"][
                    "2d_shared_kernel"
                ],
                "known_cubic_jet_check": closure["gate1_scope_and_identifiability"]["point_svd_56"],
                "obs_kernel_rejected": closure["gate1_scope_and_identifiability"][
                    "obs_kernel_rejected"
                ],
            },
            "quotient_status": closure["gate2_quotient_compiler"],
            "identifiability_status": {
                "scalar_unit_controls": {
                    name: {k: v for k, v in item.items() if k not in ("chi_hat", "se_chi")}
                    for name, item in closure["gate1_scope_and_identifiability"][
                        "transverse_four_groups"
                    ].items()
                },
                "training_weak_design": closure["gate1_scope_and_identifiability"][
                    "training_weak_design"
                ],
            },
            "evolution_validity": {
                "moving_frame_closure": closure["gate3_moving_frame_closure"],
            },
            "baseline_comparison": {
                "flume_outlet_holdout": inv_summary["qm4zoo"]["reported"],
                "kinect_bed_holdout": inv_summary["kinect"],
                "fishway_holdout": inv_summary["fishway"],
            },
        },
        "wall_seconds": round(time.perf_counter() - t0, 2),
    }
    (logs / "summary.json").write_text(
        json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8"
    )
    print(
        json.dumps(
            {
                "status": "ok",
                "wall_seconds": report["wall_seconds"],
                "parent_rollout_rmse": closure["gate3_moving_frame_closure"]["parent_flux"][
                    "rollout_rmse"
                ],
                "coercivity_nu_min": closure["gate3_moving_frame_closure"]["coercivity_nu_min"],
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
