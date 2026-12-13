"""Check the Cauchy and measurement audits and bind the manuscript to their aggregate errors."""

import argparse
import json
from math import isfinite, log10
from pathlib import Path

HERE = Path(__file__).resolve().parent
SNAPSHOT = HERE / "logs" / "evolution"
LABELS = HERE.parent / "draft" / "figures" / "planar" / "numbers_live.tex"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def inspect_values(item):
    if isinstance(item, dict):
        forbidden = {"fields", "weights", "solution", "trajectory", "predictions", "coefficients"}
        require(not forbidden.intersection(item), "a report contains more than diagnostics")
        for value in item.values():
            inspect_values(value)
    elif isinstance(item, list):
        for value in item:
            inspect_values(value)
    elif isinstance(item, float):
        require(isfinite(item), "nonfinite receipt")


def load(folder, name):
    data = json.loads((folder / (name + ".json")).read_text(encoding="utf-8"))
    inspect_values(data)
    run = json.loads((folder / (name + "-run.json")).read_text(encoding="utf-8"))
    require(run["profile"] == name and run["files"] == [name + ".json"], "replay manifest mismatch")
    return data


def validate(scope, ev, inverse):
    """These are checks on this experiment. They do not certify a continuum error bound."""
    require(
        set(scope["models"]) == {"E1", "P", "M", "E2_planar", "E2_polar", "E_exch"},
        "a registered PDE was skipped",
    )
    require(
        {name: r["dimension"] for name, r in scope["arbitrary_bed"].items()}
        == {"Q(u)": 4, "Q(h,u)": 4, "Q(h,u,B)": 3},
        "check arbitrary autonomous bed actions",
    )
    require(
        all(m["sufficient"] and m["rejected_derivatives"] for m in scope["models"].values()),
        "a registered point check is missing",
    )
    require(
        scope["planar_flux"]["shared_dimension"] == 5
        and scope["planar_flux"]["homogeneous_dimension"] == 6,
        "unexpected common affine kernel",
    )
    require(all(scope["wet_blocks"].values()), "transformed differential blocks not verified")
    require(
        scope["dilation"] == {"1": "rejected", "3": "verified", "5": "rejected"},
        "incorrect dilation stratum",
    )
    require(
        all(scope["transverse_flux"].values()) and scope["transverse_flux"]["weight"] == 3,
        "unverified transverse ambiguity",
    )
    require(not ev["rejected"], "inspect recorded integration failures before citing a complete sample")
    for name in ("time", "radius"):
        section = ev[name]
        require(section["accepted"] == ev["draws"], f"incomplete {name} sample")
        require(section["certificate"]["base_orbit_rank"] == 2, "wrong orbit rank")
        require(
            all(
                section["certificate"][k]
                for k in (
                    "transverse",
                    "subalgebra",
                    "on_shell",
                    "invariant_surface",
                    "invertible_weight",
                    "full_pullback",
                )
            ),
            "incomplete reduction",
        )
        metrics = section["diagnostics"]
        require(
            metrics["min_gap"]["min"] > 0.04 and metrics["min_principal_singular_value"]["min"] > 0,
            "left the noncritical chart",
        )
    require(
        scope["cloud_flux"]
        == dict(conservative_rows=4, state_weights=[2, 3, 3, 2], skew_term_verified=True),
        "parent flux or dilation weights changed",
    )
    v = ev["cloud"]
    require(
        ev["sites"] == [256, 1024, 4096]
        and v["neighbors"] == 24
        and v["probes"] == 64
        and len(v["levels"]) == 3,
        "point-cloud comparison protocol changed",
    )
    require(
        v["strictly_decreasing"] == v["accepted"] == ev["draws"], "withheld errors did not decrease"
    )
    for level in v["levels"]:
        require(level["min_gap"]["min"] > 0.04 and level["steps"]["min"] > 0, "invalid cloud step")
        require(
            level["condition"]["max"] < 1e4 and level["moment"]["max"] < 1e-10, "unreliable stencil"
        )
    require(v["levels"][-1]["balance"]["max"] < 1e-5, "large mean-balance residual")
    control = ev["off_orbit"]
    require(
        max(control[k]["max"] for k in ("rotation", "dilation", "permutation", "combined")) < 1e-10,
        "failed point-cloud covariance",
    )
    require(control["missing_velocity_action"]["min"] > 1e-3, "velocity negative control failed")
    require(
        control["refinement_ratio"]["min"] > 1 and control["timestep_ratio"]["min"] > 1,
        "check off-orbit refinements",
    )
    require(
        ev["linear_constant_state"]["backward_diffusion_control_growth"] > 0, "unstable control missed"
    )
    paired = ev["transverse"]
    require(
        [level["sites"] for level in paired["levels"]] == ev["sites"]
        and paired["pairs"] == 8
        and paired["strength"] == 0.125
        and paired["relative_bed_rms"] == 0.005,
        "changed transverse comparison protocol",
    )
    for level in paired["levels"]:
        require(
            level["leakage_ratio"]["max"] < 0.01 and level["perturbed"]["min"] > 1e-6,
            "transverse flux separation failed",
        )
        require(level["min_gap"]["min"] > 0.04, "transverse experiment left its chart")
    known = inverse["known_family"]
    require(known["seed"] == ev["seed"] and not known["diagnostics"], "review inverse diagnostics")
    require(
        known["source"] == "independent unstructured cloud" and known["cloud_sites"] == 1024,
        "check source of inverse measurements",
    )
    readout = known["readout"]
    require(
        readout["accepted"] == known["draws"]
        and readout["sites"] == readout["angles"] == 64
        and readout["bins"] == 4
        and set(readout["rms"])
        == {"depth", "velocity", "bed_increment", "water_discharge", "sediment_bins"},
        "incomplete projected-channel comparison",
    )
    require(
        all(0 <= r["min"] <= r["median"] <= r["max"] for r in readout["rms"].values()),
        "invalid projected errors",
    )
    require(len(known["summaries"]) == 4, "missing instrument or noise level")
    for summary in known["summaries"].values():
        require(summary["numerical_rank"]["min"] == 3, "inverse sensitivity rank changed")
        require(summary["accepted"] == known["draws"], "incomplete inverse control")
    for name in ("qm4zoo", "kinect", "fishway"):
        require(inverse[name]["identified_pde"] is None, "PDE attribution requires new data")
    qm = inverse["qm4zoo"]
    require(qm["reported"]["runs"] == 24 and qm["conflicts"] == 3, "QM4ZOO run assignment changed")
    require(all(m["continuity_rejected"] for m in qm["flux_kernel"].values()), "sensor test failed")
    require(
        inverse["kinect"]["maps"] == 11 and inverse["fishway"]["coincident"] == 0,
        "observation alignment changed",
    )


def scientific(x):
    mantissa, exponent = f"{x:.2e}".split("e")
    return mantissa + r"\times 10^{" + str(int(exponent)) + "}"


def labels(folder):
    scope, ev, inv = [load(folder, f) for f in ("coverage", "evolution", "inverse")]
    validate(scope, ev, inv)
    lines = ["% Aggregate diagnostics only. Generated by delivery/check_evolution_report.py."]

    def add(name, value):
        lines.append(r"\providecommand{\Live" + name + "}{" + str(value) + "}")

    v = ev["cloud"]
    levels = v["levels"]
    time = ev["time"]["diagnostics"]
    radial = ev["radius"]["diagnostics"]
    add("Count", ev["draws"])
    add("Seed", ev["seed"])
    add("Probes", v["probes"])
    add("MinGap", f"{min(r['min_gap']['min'] for r in levels):.3f}")
    add("Balance", scientific(levels[-1]["balance"]["max"]))
    add("Moment", scientific(max(r["moment"]["max"] for r in levels)))
    add("Condition", f"{max(r['condition']['max'] for r in levels):.1f}")
    for key, r in zip(("Coarse", "Middle", "Fine"), levels, strict=True):
        add(key, scientific(r["rms"]["median"]))
    add("FineOrder", f"{v['observed_order'][-1]['median']:.2f}")
    control = ev["off_orbit"]
    add(
        "Covariance",
        scientific(max(control[k]["max"] for k in ("rotation", "dilation", "permutation", "combined"))),
    )
    add("BadAction", scientific(control["missing_velocity_action"]["min"]))
    for field in ("rotation", "dilation", "permutation", "combined"):
        add(field.title(), scientific(control[field]["max"]))
    for name in ("coarse", "fine"):
        add("Off" + name.title(), scientific(control[name + "_difference"]["median"]))
    add("OffRatio", f"{control['refinement_ratio']['median']:.2f}")
    add("OffGain", f"{control['pde_gain']['max']:.2f}")
    add("TimeDiscrepancy", scientific(time["solver_difference"]["max"]))
    add("RadialDiscrepancy", scientific(radial["solver_difference"]["max"]))
    add("RadialSingular", scientific(radial["min_principal_singular_value"]["min"]))
    add("RadialDrift", scientific(radial["water_flux_drift"]["max"]))
    add("TimeGain", f"{time['initial_gain']['max']:.2f}")
    add("RadiusGain", f"{radial['initial_gain']['max']:.2f}")
    add("StepRatio", f"{control['timestep_ratio']['median']:.2f}")
    add("PerturbRatio", f"{control['perturbation_ratio']['median']:.4f}")
    for key, sequence in (
        ("Cloud", [r["rms"] for r in levels]),
        ("Stencil", [time[f"cartesian_level_{i}"] for i in (1, 2, 3)]),
        ("Steps", [time[f"rk4_{i}"] for i in (4, 8, 16)]),
    ):
        add(key + "Points", " ".join(f"({i},{val['median']:.8e})" for i, val in enumerate(sequence, 1)))
    paired = ev["transverse"]
    levels = paired["levels"]
    add("ContrastMin", scientific(levels[-1]["perturbed"]["min"]))
    add("ContrastMax", scientific(levels[-1]["perturbed"]["max"]))
    add("ContrastPairs", paired["pairs"])
    add("ContrastTime", paired["horizon"])
    add("ContrastStrength", paired["strength"])
    add("ContrastWave", paired["relative_bed_rms"])
    add("Leakage", scientific(levels[-1]["invariant"]["median"]))
    add("LeakRatio", scientific(levels[-1]["leakage_ratio"]["max"]))
    positions = []
    for i, item in enumerate(levels):
        vals = [
            f"{8+log10(item[trial][key]):.6f}"
            for trial in ("invariant", "perturbed")
            for key in ("min", "median", "max")
        ]
        positions.append("/".join([str(3 - i), str(item["sites"]), *vals]))
    add("ContrastRows", ", ".join(positions))
    known = inv["known_family"]
    add("InverseCount", known["draws"])
    for name, errors in known["readout"]["rms"].items():
        add("Sensor" + name.title().replace("_", ""), scientific(errors["median"]))
    rows = []
    for instrument, name in (("full", "Full state"), ("radial_flux", "Radial flux")):
        for scale in ("0", "0.001"):
            data = known["summaries"][instrument + "_" + scale]
            errors = [
                scientific(data[key]["median"])
                for key in ("parameter_rms", "future_state_rms", "min_scaled_sensitivity")
            ]
            rows.append(
                name
                + " & $"
                + scale
                + "$ & $"
                + "$ & $".join(errors)
                + "$ & "
                + str(data["boundary_fits"])
                + r"\\"
            )
    add("InverseRows", "\n" + "\n".join(rows) + "\n")
    qm, kin, fish = (inv[k] for k in ("qm4zoo", "kinect", "fishway"))
    add("MeterSamples", f"{qm['meter_samples']:,}".replace(",", r"\,"))
    add("Distinct", qm["distinct_clip_means"])
    add("Floor", f"{qm['clip_only_log_rmse_floor']:.3f}")
    add("BinRuns", qm["weak_bins"][0]["runs"])
    add("Sites", f"{kin['sites']:,}".replace(",", r"\,"))
    add("DepthSites", fish["depth"]["sites"])
    add("VelocitySites", fish["velocity"]["sites"])
    add("OrbitError", f"{fish['velocity']['component_rmse']['orbit_restriction']:.3f}")
    add("FrameDefect", scientific(max(fish[k]["frame_defect"] for k in ("depth", "velocity"))))
    add("ShiftError", f"{max(r['kg_bin_rmse'] for r in qm['weak_bins']):.2f}")
    add("Screened", qm["screened"]["runs"])
    for name, scores, control, tested in (
        ("Outlet", qm["reported"]["log_rmse"], "meter_linear", "kernel"),
        ("Bins", qm["weak_bins"][0], "kg_bin_control", "kg_bin_rmse"),
        ("Kinect", kin["map_mean_rmse_mm"], "persistence", "prior_surface"),
        ("Depth", fish["depth"]["component_rmse"], "nearest", "kernel"),
        ("Speed", fish["velocity"]["component_rmse"], "nearest", "kernel"),
    ):
        for suffix, value in (
            ("Base", scores[control]),
            ("Test", scores[tested]),
            ("Ratio", scores[tested] / scores[control]),
        ):
            add(name + suffix, f"{value:.4g}")
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=SNAPSHOT)
    parser.add_argument(
        "--emit", action="store_true", help="Refresh the aggregate labels for the paper"
    )
    args = parser.parse_args()
    text = labels(args.source)
    if args.emit:
        LABELS.write_text(text, encoding="utf-8", newline="\n")
    elif LABELS.read_text(encoding="utf-8") != text:
        raise SystemExit("Reconcile the Cauchy/observation report with the manuscript labels")
    print("Verified numerical chart, inverse and held-out measurement diagnostics.")


if __name__ == "__main__":
    main()
