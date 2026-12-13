"""Check the Cauchy and measurement audits and bind the manuscript to their aggregate errors."""

import argparse
import json
from math import isfinite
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
    v = ev["volume"]
    require(
        v["strictly_decreasing"] == v["accepted"] == ev["draws"], "mesh discrepancies did not decrease"
    )
    require(v["min_gap"] > 0.04 and v["budget_max_abs"] < 1e-11, "wet or volume-budget check failed")
    require(ev["broken_orbit"]["symmetry_break"]["min"] > 0, "missed spatial perturbations")
    require(
        ev["linear_constant_state"]["backward_diffusion_control_growth"] > 0, "unstable control missed"
    )
    paired = ev["transverse"]
    require(
        [level["rings"] for level in paired["levels"]] == [12, 24, 48]
        and paired["pairs"] == 8
        and paired["strength"] == 0.125
        and paired["relative_bed_rms"] == 0.005,
        "changed transverse comparison protocol",
    )
    for level in paired["levels"]:
        require(
            level["invariant"]["max"] < 1e-12 and level["perturbed"]["min"] > 1e-6,
            "transverse flux separation failed",
        )
        require(
            level["min_gap"]["min"] > 0.04 and level["budget"]["max"] < 1e-11,
            "transverse experiment left its chart",
        )
    known = inverse["known_family"]
    require(known["seed"] == ev["seed"] and not known["diagnostics"], "review inverse diagnostics")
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

    v = ev["volume"]
    time = ev["time"]["diagnostics"]
    radial = ev["radius"]["diagnostics"]
    add("Count", ev["draws"])
    add("Seed", ev["seed"])
    add("MinGap", f"{v['min_gap']:.3f}")
    add("Budget", scientific(v["budget_max_abs"]))
    add("Fine", scientific(v["rms"][-1]["median"]))
    add("Coarse", scientific(v["rms"][0]["median"]))
    add("FineOrder", f"{v['observed_order'][-1]['median']:.2f}")
    add("TimeDiscrepancy", scientific(time["solver_difference"]["max"]))
    add("RadialDiscrepancy", scientific(radial["solver_difference"]["max"]))
    add("RadialSingular", scientific(radial["min_principal_singular_value"]["min"]))
    add("RadialDrift", scientific(radial["water_flux_drift"]["max"]))
    add("TimeGain", f"{time['initial_gain']['max']:.2f}")
    add("RadiusGain", f"{radial['initial_gain']['max']:.2f}")
    add("StepRatio", f"{ev['broken_orbit']['timestep_ratio']['median']:.2f}")
    add("PerturbRatio", f"{ev['broken_orbit']['perturbation_ratio']['median']:.4f}")
    for key, sequence in (
        ("Mesh", v["rms"]),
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
    positions = []
    for i, item in enumerate(levels):
        vals = [f"{1e4*item['perturbed'][key]:.5f}" for key in ("min", "median", "max")]
        positions.append("/".join([str(3 - i), str(item["rings"]), str(item["sectors"]), *vals]))
    add("ContrastRows", ", ".join(positions))
    known = inv["known_family"]
    add("InverseCount", known["draws"])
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
