#!/usr/bin/env python3
"""Project frozen benchmark receipts into compact-dissertation LaTeX.

Run with --check to detect a stale macro file and verify the receipt-backed
plot data used here without writing anything. No solver, fit or external data
access is performed in either mode.
"""

from argparse import ArgumentParser
from decimal import Decimal
from hashlib import sha256
import json
from pathlib import Path
from statistics import mean, median

from manuscript import plot_data

LOGS = Path(__file__).resolve().parent / "logs"
FIGURES = LOGS.parent.parent / "draft" / "figures" / "planar"
OUTPUT = FIGURES / "numbers_audit.tex"
PLOT_FLOOR = Decimal("1e-16")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def load(relative):
    def reject_constant(value):
        raise ValueError(f"{relative}: non-finite number {value}")

    return json.loads(
        (LOGS / relative).read_text(encoding="utf-8"),
        parse_float=Decimal,
        parse_constant=reject_constant,
    )


def sci_tex(value):
    mantissa, exponent = f"{Decimal(value):.2e}".split("e")
    exp = int(exponent)
    if value == 0:
        return "0"
    if -2 <= exp <= 1:
        return f"{value:.{2 - exp}f}"
    return rf"{mantissa}\times 10^{{{exp}}}"


def macro(name, value):
    return rf"\newcommand{{\{name}}}{{{value}}}"


def rows_macro(name, rows):
    return "\n".join([rf"\newcommand{{\{name}}}{{%", *[" & ".join(row) + r"\\%" for row in rows], "}"])


def math_cells(values):
    return [f"${value}$" for value in values]


def read_dat(name, columns):
    lines = plot_data(name).read_text(encoding="utf-8").splitlines()
    require(lines and lines[0].split() == columns.split(), f"{name}: unexpected columns")
    rows = [tuple(map(Decimal, line.split())) for line in lines[1:]]
    require(
        all(len(row) == len(columns.split()) and all(v.is_finite() for v in row) for row in rows),
        f"{name}: malformed or non-finite data",
    )
    return rows


def check_dat(name, columns, expected, spec=".8e"):
    actual = read_dat(name, columns)
    rounded = [tuple(Decimal(format(value, spec)) for value in row) for row in expected]
    require(actual == rounded, f"{name}: data do not match the frozen receipt")


def forward_metrics(forward):
    records = forward["held_out_tuples"]
    require(
        [r["index"] for r in records] == list(range(forward["design"]["n_test"])),
        "forward: held-out tuple indices do not match the frozen design",
    )
    taylor = [r["taylor_K16"] for r in records]
    key = "near_0p9_1p1_max_pde_res"
    worst = max(records, key=lambda r: r["taylor_K16"][key])
    cheb, lnn = "chebyshev_1d", "lnn_pinn_surrogate"
    sorted_records = sorted(records, key=lambda r: r["parameters"]["delta"])
    rows = [
        (
            rank,
            r["index"],
            *(r["parameters"][k] for k in ("m", "kappa", "delta")),
            r["taylor_K16"]["near_0p9_1p1_max_H_err"],
            r["taylor_K16"]["global_0p85_2p0_max_H_err"],
            r[cheb]["max_H_diff_vs_dop853"],
            r[cheb]["max_pde_res"],
            *(
                r[lnn][k]
                for k in ("max_H_err_vs_dop853", "max_defect", "max_pde_res", "max_bed_Z_err_vs_dop853")
            ),
        )
        for rank, r in enumerate(sorted_records, 1)
    ]
    check_dat(
        "annulus_errors.dat",
        "rank tuple_id m kappa delta tay_near_err tay_glob_err "
        "cheb_H_diff cheb_pde_res lnn_H_err lnn_defect lnn_pde_res lnn_Z_err",
        rows,
    )
    return {
        "TaylorBuildMeanMs": f"{1000 * mean(r['seconds'] for r in taylor):.1f}",
        "TaylorNearMomentumMax": sci_tex(worst["taylor_K16"][key]),
        "TaylorNearMomentumWorstTuple": worst["index"],
    }


def sonic_monitors(hardening, design):
    records = hardening["inward_sonic_stops"]
    key = lambda r: (r["split"], r["index"])
    bounds = {"train": design["n_train"], "test": design["n_test"]}
    require(
        len(records) == hardening["inward_sonic_stops_count"] == len({key(r) for r in records})
        and len(records) % 2 == 0,
        "sonic monitors: row count, uniqueness, or two-column layout mismatch",
    )
    require(
        all(
            r["reason"] == "sonic_critical_point"
            and 0 <= r["index"] < bounds[r["split"]]
            and Decimal("0.50") <= r["r_stop"] < design["annulus_r"][0]
            for r in records
        ),
        "sonic monitors: unexpected status, index, or radius",
    )
    records = sorted(records, key=lambda r: (r["split"] == "test", r["index"]))
    fields = [
        [
            r["split"].title(),
            *math_cells([r["index"], *(f"{r[k]:.3f}" for k in ("m", "kappa", "delta", "r_stop"))]),
        ]
        for r in records
    ]
    half = len(fields) // 2
    rows = [left + right for left, right in zip(fields[:half], fields[half:], strict=True)]
    outermost = max(records, key=lambda r: r["r_stop"])
    test_one = next(r for r in records if key(r) == ("test", 1))
    return {
        "SonicMonitorCount": len(records),
        "SonicMonitorMaxR": f"{outermost['r_stop']:.4f}",
        "SonicMonitorMaxIndex": outermost["index"],
        "SonicMonitorTestOneR": f"{test_one['r_stop']:.3f}",
    }, rows


def observation_only(obs, design):
    methods = {
        "lnn": "Frozen LNN",
        "cheb_box_center": "Cheb., box start",
        "cheb_lnn_start": "Cheb., LNN start",
    }
    metrics = ("scaled_param_rms", "midpoint_max_abs_H", "midpoint_max_abs_Z")
    fit, withheld = obs["fit_radii"], obs["check_midpoints"]
    require(
        obs["weights_sha256"]
        == sha256((LOGS / "planar_ml/weights_lnn_pinn.npz").read_bytes()).hexdigest(),
        "observation-only: frozen weights do not match",
    )
    require(
        len(fit) == len(withheld) + 1
        and not set(fit) & set(withheld)
        and all(
            a < c < b and abs((a + b) / 2 - c) < Decimal("1e-14")
            for a, b, c in zip(fit[:-1], fit[1:], withheld, strict=True)
        ),
        "observation-only: validation grid is not held-out midpoints",
    )
    levels = obs["noise_levels"]
    records = obs["records"]
    group_keys = {(r["noise"], r["tuple"]) for r in records}
    require(
        len(records) == len(group_keys) == len(levels) * design["n_test"]
        and group_keys == {(noise, i) for noise in levels for i in range(design["n_test"])},
        "observation-only: cases do not match levels and held-out indices",
    )
    require(
        all(r["methods"].keys() == methods.keys() for r in records),
        "observation-only: unexpected estimators",
    )
    rows = []
    evaluated = successes = limits = 0
    for level in levels:
        group = obs["by_noise_median"][str(level) if level else "0.0"]
        for method, label in methods.items():
            trials = [r["methods"][method] for r in records if r["noise"] == level]
            valid = [r for r in trials if all(r[k] is not None for k in metrics)]
            ok = sum(r["fit_success"] for r in valid)
            lim = sum(r["fit_status"] == 0 for r in valid)
            recorded = group[method]
            require(
                len(valid) == recorded["valid_profiles"] and ok == recorded["fit_successes"],
                f"observation-only: status mismatch for {level}/{method}",
            )
            medians = [median(r[k] for r in valid) for k in metrics]
            require(
                all(
                    abs(recorded[k] - val) < Decimal("1e-14")
                    for k, val in zip(metrics, medians, strict=True)
                ),
                f"observation-only: median mismatch for {level}/{method}",
            )
            evaluated += len(valid)
            successes += ok
            limits += lim
            param, h, z = medians
            shown = [sci_tex(param), *(f"{v:.5f}" if level else sci_tex(v) for v in (h, z))]
            rows.append([rf"${level * 100:.0f}\%$", label, *math_cells(shown)])
    return {
        "ObsFitGauges": len(fit),
        "ObsWithheldMidpoints": len(withheld),
        "ObsEvaluated": evaluated,
        "ObsOptimizerSuccesses": successes,
        "ObsEvalLimit": limits,
    }, rows


def historical_discovery(discovery):
    disc = discovery["chapter4_backward_discovery"]
    methods = ("nn_raw", "lie_lnn", "lie_cheb")
    fields = ("med_param_err", "med_Z_err", "med_H_err")
    ordered = sorted(disc.values(), key=lambda r: r["noise_pct"])
    data = [
        (r["noise_pct"], *(r[f"{method}_{field}"] for field in fields for method in methods))
        for r in ordered
    ]
    check_dat(
        "ch4_discovery_noise.dat",
        "noise_pct nn_param lnn_param cheb_param nn_Z lnn_Z cheb_Z nn_H lnn_H cheb_H",
        data,
    )
    # Keep the four noise levels selected in the historical appendix table.
    rows = [
        [
            rf"${r['noise_pct']:.1f}\%$",
            *math_cells(sci_tex(r[f"{method}_{field}"]) for field in fields[:2] for method in methods),
        ]
        for r in ordered
        if r["noise_pct"] in (0, 1, 2, 5)
    ]
    equiv = discovery["chapter4_equivariance"]
    scale = equiv["m3_scaling_rk45"]
    tolerances = ("1e-04", "1e-06", "1e-08", "1e-10")
    series = [scale[f"tol_{tol}"]["errs"] for tol in tolerances]
    eps = [Decimal(i) / 10 for i in range(-10, 11)]
    check_dat(
        "ch4_equivariance_scaling.dat",
        "eps err_1e4 err_1e6 err_1e8 err_1e10",
        [(x, *(max(v, PLOT_FLOOR) for v in values)) for x, *values in zip(eps, *series, strict=True)],
    )
    rot = equiv["so2_rotation"]
    cart, radial = rot["cart_mlp_max_err"], rot["lie_quot_max_err"]
    dat = read_dat("ch4_equivariance_rotation.dat", "angle_deg cart_mlp_err lie_quot_err")
    # The raw summary stores the maxima, not a per-angle series; the latter is
    # only in the archived .dat and uses a floor for log plots.
    require(
        [row[0] for row in dat] == list(range(-180, 181, 10))
        and min(min(r[1:]) for r in dat) >= PLOT_FLOOR
        and max(r[1] for r in dat) == Decimal(f"{cart:.8e}")
        and max(r[2] for r in dat) == Decimal(f"{radial:.8e}"),
        "ch4_equivariance_rotation.dat: angle grid or maxima mismatch",
    )
    return {
        "RotationCartMax": sci_tex(cart),
        "RotationRadialMax": sci_tex(radial),
        "RotationCartPercent": rf"{100 * cart:.2f}\%",
        "RotationAngles": len(dat),
        # Plain scientific notation for TikZ/PGF math, not LaTeX math strings.
        "RotationCartBand": f"{cart:.8e}",
        "RotationRadialBand": f"{radial:.8e}",
    }, rows


def modern_data(flume, kinect):
    for fold in flume["experiments"]["upstream"]["folds"]:
        rows = [
            (r["q_l_s"], r["observed_mass_kg"], r["mass_predictions_kg"]["power"])
            for r in fold["predictions"]
        ]
        check_dat(f"outlet_{fold['held_out'].lower()}.dat", "q mass power", rows)
    upstream = flume["experiments"]["upstream"]["pooled_mass_metrics"]
    corrected = flume["legacy_misaligned_sensitivity"]["historical_in_sample"]["strict"]
    rmse = {method: score["rmse_mm"] for method, score in kinect["equal_map_mean_scores"].items()}
    tanh = [value for method, value in rmse.items() if method.startswith("tanh_features_seed_")]
    require(kinect["units"] == "millimetres", "Kinect: expected millimetres")
    require(
        all(
            abs(mean(r["scores"][method]["rmse_mm"] for r in kinect["per_map"]) - value)
            < Decimal("1e-12")
            for method, value in rmse.items()
        ),
        "Kinect: equal-map mean RMSE mismatch",
    )
    return {
        "FlumeRuns": flume["strict_sample"]["n"],
        "FlumeSieveRuns": flume["strict_sample"]["gsd_observed_n"],
        "FlumePowerLogRMSE": f"{upstream['power']['rmse_log']:.3f}",
        "FlumeHybridLogRMSE": f"{upstream['threshold_hybrid']['rmse_log']:.3f}",
        "FlumeCorrectedBeta": f"{corrected['beta']:.3f}",
        "FlumeCorrectedRSquared": f"{corrected['r2_log']:.3f}",
        "KinectMaps": len(kinect["per_map"]),
        "KinectRidgeMm": f"{rmse['ridge']:.3f}",
        "KinectPersistenceMm": f"{rmse['persistence']:.3f}",
        "KinectTanhMinMm": f"{min(tanh):.3f}",
        "KinectTanhMaxMm": f"{max(tanh):.3f}",
    }


def legacy_flume(flume):
    groups = flume["groups"]
    pooled = groups["ALL"]

    def fit(q):
        return pooled["a"] * q ** pooled["beta"]

    check_dat(
        "real_flume_qm4zoo.dat",
        "run_id uc Q_Ls Ms_out_kg fit_all_kg",
        [
            (int(r["run_id"]), int(r["uc"][-1]), r["Q_L_s"], r["Ms_out_kg"], fit(r["Q_L_s"]))
            for r in flume["runs"]
        ],
        spec=".4f",
    )
    rows = []
    for key, label in (
        ("ALL", r"Pooled (\texttt{ALL})"),
        ("UC1", r"\texttt{UC1}"),
        ("UC2", r"\texttt{UC2}"),
        ("UC3", r"\texttt{UC3}"),
    ):
        r = groups[key]
        rows.append(
            [
                label,
                f"${r['n_runs']}$",
                f"${r['Q_min_L_s']:.2f}$--${r['Q_max_L_s']:.2f}$",
                *math_cells(
                    [
                        f"{r['beta']:.2f}",
                        f"{r['R2_log']:.2f}",
                        rf"{100 * r['med_rel_err']:.0f}\%",
                        rf"{100 * r['max_rel_err']:.0f}\%",
                    ]
                ),
            ]
        )
    qlo, qhi = pooled["Q_min_L_s"], pooled["Q_max_L_s"]
    return {
        "LegacyFlumeUCOneN": groups["UC1"]["n_runs"],
        "LegacyFlumeUCTwoN": groups["UC2"]["n_runs"],
        "LegacyFlumeUCThreeN": groups["UC3"]["n_runs"],
        "LegacyFlumeQMin": f"{qlo:.2f}",
        "LegacyFlumeQMax": f"{qhi:.2f}",
        "LegacyFlumeFitAtMin": f"{fit(qlo):.4f}",
        "LegacyFlumeFitAtMax": f"{fit(qhi):.4f}",
        "LegacyFlumeFitEndpoints": f"({qlo:.2f}, {fit(qlo):.4f}) ({qhi:.2f}, {fit(qhi):.4f})",
    }, rows


def render():
    forward_rel = "planar_ml/planar_ode_results.json"
    hardening_rel = "planar_ml/hardening_audit.json"
    obs_rel = "data_discovery/observation_only.json"
    disc_rel = "data_discovery/discovery_results.json"
    flume_rel, kinect_rel = "future_work/flume.json", "future_work/dambreak.json"
    legacy_rel = "real_flume/qm4zoo_audit.json"
    forward = load(forward_rel)
    taylor = forward_metrics(forward)
    sonic, sonic_rows = sonic_monitors(load(hardening_rel), forward["design"])
    obs, obs_rows = observation_only(load(obs_rel), forward["design"])
    historical, historical_rows = historical_discovery(load(disc_rel))
    modern = modern_data(load(flume_rel), load(kinect_rel))
    legacy, legacy_rows = legacy_flume(load(legacy_rel))

    output = ["% Generated by delivery/emit_compact_receipt_macros.py; do not edit."]
    for source, numbers, table in (
        (f"{forward_rel} (Taylor coefficient-build ms and sampled near-window momentum)", taylor, None),
        (
            f"{hardening_rel} (finite monitor records, not roots or bounds)",
            sonic,
            ("AuditSonicMonitorRows", sonic_rows),
        ),
        (
            f"{obs_rel} (per-case withheld-midpoint max discrepancies; medians over cases)",
            obs,
            ("AuditObservationRows", obs_rows),
        ),
        (
            f"{disc_rel} (historical fitted-gauge medians and sampled SO(2) maxima)",
            historical,
            ("AuditHistoricalInverseRows", historical_rows),
        ),
        (f"{flume_rel}; {kinect_rel} (corrected outlet and equal-map mean RMSE in mm)", modern, None),
        (
            f"{legacy_rel} (historical misjoin control; not the corrected regression)",
            legacy,
            ("AuditLegacyFlumeRows", legacy_rows),
        ),
    ):
        output.append(f"% delivery/logs/{source}")
        output.extend(macro("NumAudit" + name, value) for name, value in numbers.items())
        if table:
            output.append(rows_macro(*table))
    return "\n".join(output) + "\n"


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="verify the outputs without writing")
    args = parser.parse_args()
    try:
        rendered = render()
        if args.check:
            # Normalize checkout line endings (e.g. Git core.autocrlf) on read.
            require(
                OUTPUT.is_file() and OUTPUT.read_text(encoding="utf-8") == rendered,
                f"{OUTPUT.name} missing or stale; run delivery/emit_compact_receipt_macros.py",
            )
            print(f"Verified {OUTPUT.name} and frozen plot-data checks (read-only).")
        else:
            OUTPUT.write_text(rendered, encoding="utf-8", newline="\n")
            print(f"Wrote {OUTPUT.relative_to(LOGS.parent.parent)} from frozen receipts.")
    except (OSError, ValueError, KeyError, ArithmeticError) as exc:
        parser.exit(1, f"Receipt projection failed: {exc}\n")


if __name__ == "__main__":
    main()
