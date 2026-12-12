"""QM4ZOO grouped outlet prediction; no local PDE parameters are estimated."""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from dataclasses import dataclass, asdict
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import sys

for name in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS", "BLIS_NUM_THREADS"):
    os.environ[name] = "1"

import numpy as np
import scipy
from scipy.optimize import minimize, nnls
from scipy.special import log_softmax

HERE = Path(__file__).resolve().parent
DATA = HERE.parent / "data" / "qm4zoo"
DEFAULT_LOG = HERE.parent / "logs" / "future_work" / "flume.json"
PINNED = {
    "Metadata_LSPIV.txt": (724105, "55d5edbe89bfff3b6ec5497a9a888d16e58dfd654e875c5cd91c7b8e0e88a061"),
    "Metadata_Msout_TransportedGSD.txt": (
        724104,
        "5869e9d1647d35824a881dc50517accdc4fda460b7849e1d6981fdccbaa5c8c2",
    ),
}
AVAILABILITY_SHA256 = "1b2c0220a5f3ff21cdc977a7cfa7f1b1a8a4bca7ec175723c866c07faa205dbb"
GRAINS = ("5.6", "2.8", "2", "1.4", "1", "0.71", "0.355", "<0.355")
SEEDS = (401, 402, 403, 404, 405)
ROOT = r"(UC\d+_C\d+_(?:LF|SF)_\d{2})"
CLIP = re.compile(ROOT + r"_LSPIV[1-9]\d*")
MASS = re.compile(ROOT + r"_H([1-4])(?:_Q([1-4]))?")
THRESHOLDS = (0.9, 1.2, 1.5, 1.8)  # L/s: discharge proxies, not Shields stresses
RIDGES = (0.001, 0.02, 0.2)
COMPOSITION_RIDGES = (0.002, 0.02, 0.2)
NOMINAL_RUN_H = 4


def require(condition, message):
    if not condition:
        raise ValueError(message)


def pinned_bytes(path, expected):
    raw = path.read_bytes()
    observed = sha256(raw).hexdigest()
    if observed == expected:
        return raw
    # Git may normalize these source CRLF TSVs to LF. Restore CRLF only when
    # doing so recovers the exact byte-for-byte publisher SHA-256.
    if b"\r" not in raw:
        restored = raw.replace(b"\n", b"\r\n")
        if sha256(restored).hexdigest() == expected:
            return restored
    raise ValueError(f"{path.name}: hash {observed} != {expected}")


def read_input(name):
    file_id, expected = PINNED[name]
    raw = pinned_bytes(DATA / name, expected)
    return raw.decode("utf-8-sig").splitlines(), {
        "file_id": file_id,
        "sha256": expected,
        "bytes": len(raw),
    }


def tab_rows(lines, skip):
    """Fill the spreadsheet's merged key cells; preserve missing measurements."""
    key = [""] * 4
    for num, line in enumerate(lines[skip:], skip + 1):
        row = [s.strip() for s in line.split("\t")]
        if not any(row):
            continue
        for j in range(4):
            if row[j]:
                key[j] = row[j]
        require(all(key), f"line {num}: missing merged key")
        yield num, f"UC{key[0]}_C{key[1]}_{key[2]}_{key[3]}", row


@dataclass(frozen=True)
class Run:
    key: str
    q_clips_l_s: tuple[float, ...]
    q_l_s: float
    report_mass_kg: float
    mass_rows: int
    row_names: tuple[str, ...]
    missing_mass_row_names: tuple[str, ...]
    nominal_run_h: int
    complete_hour_labels: bool
    gsd_rows: int
    gsd_mass_coverage: float
    gsd_target: tuple[float, ...] | None

    @property
    def uc(self):
        return self.key.split("_")[0]

    @property
    def cycle(self):
        return "_".join(self.key.split("_")[:2])

    @property
    def flood(self):
        return self.key.split("_")[2]


def load_runs():
    clips_file, clips_prov = read_input("Metadata_LSPIV.txt")
    mass_file, mass_prov = read_input("Metadata_Msout_TransportedGSD.txt")
    require(tuple(mass_file[1].split("\t")[6:14]) == GRAINS, "unexpected sieve header")
    clips, legacy_clips, mass, missing = (defaultdict(list) for _ in range(4))
    conflicts, clip_names, mass_names, sample_discrepancies = [], set(), set(), []
    for line, declared, row in tab_rows(clips_file, 1):
        match = CLIP.fullmatch(row[5])
        require(
            match is not None and row[5] not in clip_names, f"LSPIV row {line}: invalid/duplicate clip"
        )
        clip_names.add(row[5])
        q = float(row[6])
        require(np.isfinite(q) and q > 0, f"LSPIV row {line}: invalid discharge")
        actual = match[1]
        if declared != actual:
            conflicts.append(
                {"line": line, "declared": declared, "filename_key": actual, "clip": row[5]}
            )
        clips[actual].append(q)
        legacy_clips[declared].append(q)
    for line, declared, row in tab_rows(mass_file, 2):
        match = MASS.fullmatch(row[4])
        require(
            match is not None and match[1] == declared and row[4] not in mass_names,
            f"mass row {line}: invalid/duplicate key",
        )
        mass_names.add(row[4])
        if not row[5]:
            missing[declared].append(row[4])
            continue
        m = float(row[5])
        require(np.isfinite(m) and m > 0, f"mass row {line}: invalid mass")
        grams = row[6:14]
        p = None
        if any(grams):
            require(all(grams), f"mass row {line}: partially missing sieve vector")
            grams = np.asarray(grams, dtype=float)
            sums = grams.sum()
            require(
                np.isfinite(grams).all() and np.all(grams >= 0) and sums > 0 and row[14],
                f"mass row {line}: invalid sieve data",
            )
            declared_total = float(row[14])
            if abs(sums - declared_total) > 0.501:
                sample_discrepancies.append(
                    {
                        "line": line,
                        "row": row[4],
                        "bin_sum_g": float(sums),
                        "printed_total_g": declared_total,
                    }
                )
            p = grams / sums
        mass[declared].append((row[4], m, p))

    def join(qs):
        output = []
        for key in sorted(mass.keys() & qs.keys()):
            q = tuple(qs[key])
            names, amounts, p = zip(*mass[key])
            total = sum(amounts)
            has = [i for i, vec in enumerate(p) if vec is not None]
            covered_mass = sum(amounts[i] for i in has)
            composition = (
                tuple(np.sum([amounts[i] * p[i] for i in has], axis=0) / covered_mass) if has else None
            )
            hq = {(int(MASS.fullmatch(n)[2]), int(MASS.fullmatch(n)[3] or 0)) for n in names}
            regular = {(i, 0) for i in range(1, 5)}
            quarter = {(i, j) for i in range(1, 5) for j in range(1, 5)}
            output.append(
                Run(
                    key,
                    q,
                    float(np.mean(q)),
                    total,
                    len(names),
                    names,
                    tuple(missing[key]),
                    NOMINAL_RUN_H,
                    hq in (regular, quarter),
                    len(has),
                    covered_mass / total,
                    composition,
                )
            )
        return output

    strict, legacy = join(clips), join(legacy_clips)
    require(len(strict) == len(legacy) == 24, "expected 24 strict and 24 historical joins")
    require(
        {(r["declared"], r["filename_key"]) for r in conflicts} == {("UC3_C7_SF_34", "UC3_C7_LF_33")}
        and len(conflicts) == 3,
        "unexpected clip label conflict",
    )
    availability = pinned_bytes(HERE / "flume_qm4zoo_availability.txt", AVAILABILITY_SHA256)
    flags = {
        key: row[6]
        for _, key, row in tab_rows(availability.decode("utf-8-sig").splitlines(), 1)
        if row[3] and key in {"UC3_C7_LF_33", "UC3_C7_SF_34"}
    }
    require(
        flags == {"UC3_C7_LF_33": "1", "UC3_C7_SF_34": "0"},
        "availability does not establish the corrected clip assignment",
    )
    return (
        strict,
        legacy,
        {
            "inputs": {
                "Metadata_LSPIV.txt": clips_prov,
                "Metadata_Msout_TransportedGSD.txt": mass_prov,
                "flume_qm4zoo_availability.txt": {
                    "file_id": 724108,
                    "sha256": AVAILABILITY_SHA256,
                    "bytes": len(availability),
                    "role": "clip assignment check",
                },
            },
            "clip_key_conflicts": conflicts,
            "clip_rows": len(clip_names),
            "mass_file_rows": len(mass_names),
            "mass_file_runs_with_values": len(mass),
            "mass_rows_without_values": sum(map(len, missing.values())),
            "sieve_printed_total_discrepancies_gt_0p501_g": sample_discrepancies,
        },
    )


def key_for(run, schedule):
    return {
        "upstream": run.uc,
        "cycle": run.cycle,
        "upstream_flood": f"{run.uc}_{run.flood}",
        "flood": run.flood,
    }[schedule]


def grouped(runs, schedule):
    groups = defaultdict(list)
    for i, run in enumerate(runs):
        groups[key_for(run, schedule)].append(i)
    return dict(sorted(groups.items()))


def mass_design(q, model, qc):
    q = np.asarray(q)
    if model == "constant":
        return np.empty((len(q), 0))
    log_q = np.log(q / 1.5)
    if model == "power":
        return log_q[:, None]
    return np.column_stack((log_q, np.log1p((np.maximum(q - qc, 0.0) / 1.5) ** 1.5)))


def mass_fit(q, y, model, qc=0.0, ridge=0.0):
    x = mass_design(q, model, qc)
    mx, my = x.mean(axis=0), y.mean()
    if model == "constant":
        coef = np.zeros(0)
    elif model == "power":
        # Centering gives a well-defined constant fallback for equal-Q data.
        coef = np.linalg.lstsq(x - mx, y - my, rcond=None)[0]
    else:
        # Positive coefficients with an unpenalized intercept.
        coef = nnls(
            np.vstack((x - mx, np.sqrt(len(y) * ridge) * np.eye(2))), np.r_[y - my, np.zeros(2)]
        )[0]
    return np.r_[my - mx @ coef, coef]


def mass_predict(q, model, params, qc=0.0):
    return params[0] + mass_design(q, model, qc) @ params[1:]


def candidate_splits(runs):
    # Blocks are never divided by an inner selection, even if a bootstrap drew
    # the same training cycle more than once.
    groups = grouped(runs, "cycle")
    for group in groups.values():
        test = np.array(group, dtype=int)
        train = np.setdiff1d(np.arange(len(runs)), test)
        if train.size:
            yield train, test


def tune_mass(runs, q, y):
    splits = list(candidate_splits(runs))
    scores = []
    for qc in THRESHOLDS:
        for ridge in RIDGES:
            mse = []
            for tr, te in splits:
                params = mass_fit(q[tr], y[tr], "threshold_hybrid", qc, ridge)
                mse.append(
                    float(np.mean((mass_predict(q[te], "threshold_hybrid", params, qc) - y[te]) ** 2))
                )
            scores.append((float(np.mean(mse)) if mse else None, qc, ridge))
    if not splits:
        return 1.2, 0.2, None
    score, qc, ridge = min(scores, key=lambda z: (round(z[0], 12), -z[2], z[1]))
    return qc, ridge, score


def fit_gsd(q, p, ridge=None):
    """Log-contrast softmax model fit to fractional sieve targets, no features from GSD."""
    # Tiny symmetric smoothing supplies finite logits for classes not present
    # in the training set; it is applied to training targets only.
    p = 0.999 * p + 0.001 / p.shape[1]
    if ridge is None:
        return np.vstack((np.log(p.mean(axis=0)), np.zeros(p.shape[1])))
    x = np.column_stack((np.ones(len(q)), np.log(q / 1.5)))
    initial = np.vstack((np.log(p.mean(axis=0)), np.zeros(p.shape[1])))
    initial -= initial.mean(axis=1, keepdims=True)

    def loss(flat):
        w = flat.reshape(initial.shape)
        logprob = log_softmax(x @ w, axis=1)
        value = -np.sum(p * logprob) / len(p) + ridge * np.sum(w[1] ** 2) / 2
        grad = x.T @ (np.exp(logprob) - p) / len(p)
        grad[1] += ridge * w[1]
        return value, grad.ravel()

    sol = minimize(
        loss,
        initial.ravel(),
        jac=True,
        method="L-BFGS-B",
        options={"maxiter": 200, "gtol": 1e-8, "ftol": 1e-12},
    )
    require(sol.success and np.isfinite(sol.x).all(), f"sieve fit failed: {sol.message}")
    return sol.x.reshape(initial.shape)


def gsd_predict(q, params):
    x = np.column_stack((np.ones(len(q)), np.log(q / 1.5)))
    return np.exp(log_softmax(x @ params, axis=1))


def tune_gsd(runs, q, p):
    splits = list(candidate_splits(runs))
    candidates = []
    for ridge in COMPOSITION_RIDGES:
        loss = []
        for tr, te in splits:
            pred = gsd_predict(q[te], fit_gsd(q[tr], p[tr], ridge))
            loss.append(float(-np.sum(p[te] * np.log(pred), axis=1).mean()))
        if loss:
            candidates.append((float(np.mean(loss)), ridge))
    if not candidates:
        return 0.2, None
    score, ridge = min(candidates)
    return ridge, score


def predict(train, q_eval):
    q_train = np.array([r.q_l_s for r in train])
    y = np.log([r.report_mass_kg for r in train])
    qc, ridge, score = tune_mass(train, q_train, y)
    masses, diagnostics = {}, {}
    for model in ("constant", "power", "threshold_hybrid"):
        params = mass_fit(q_train, y, model, qc, ridge)
        masses[model] = np.exp(mass_predict(q_eval, model, params, qc))
        diagnostics[model] = {"coefficients": params.tolist()}
    diagnostics["threshold_hybrid"].update(
        {"q_c_l_s": qc, "ridge": ridge, "inner_cycle_mean_mse_log": score}
    )
    g_train = [r for r in train if r.gsd_target is not None]
    grain = {}
    if g_train:
        q = np.array([r.q_l_s for r in g_train])
        p = np.array([r.gsd_target for r in g_train])
        ridge, score = tune_gsd(g_train, q, p)
        for model, penalty in (("gsd_constant", None), ("gsd_q_softmax", ridge)):
            params = fit_gsd(q, p, penalty)
            grain[model] = gsd_predict(q_eval, params)
            diagnostics[model] = {
                "n_training_with_gsd": len(g_train),
                "coefficients": params.tolist(),
                "ridge": penalty,
            }
        diagnostics["gsd_q_softmax"]["inner_cycle_mean_cross_entropy"] = score
    return masses, grain, diagnostics


def mass_metrics(rows):
    result = {}
    for name in rows[0]["mass_predictions_kg"]:
        y = np.array([r["observed_mass_kg"] for r in rows])
        pred = np.array([r["mass_predictions_kg"][name] for r in rows])
        err = pred - y
        lerr = np.log(pred) - np.log(y)
        result[name] = {
            "n": len(y),
            "mae_kg": float(np.abs(err).mean()),
            "rmse_kg": float(np.sqrt(np.mean(err**2))),
            "rmse_log": float(np.sqrt(np.mean(lerr**2))),
            "median_ape": float(np.median(np.abs(err) / y)),
        }
    return result


def gsd_metrics(rows, complete=False):
    rows = [
        r
        for r in rows
        if r["observed_gsd"] is not None
        and r["gsd_predictions"]
        and (not complete or r["gsd_covers_reported_mass"])
    ]
    result = {}
    if not rows:
        return result
    for name in rows[0]["gsd_predictions"]:
        y = np.array([r["observed_gsd"] for r in rows])
        pred = np.array([r["gsd_predictions"][name] for r in rows])
        abs_diff = np.abs(y - pred)
        result[name] = {
            "n": len(y),
            "total_variation": float(abs_diff.sum(axis=1).mean() / 2),
            "cross_entropy_nat": float(-np.sum(y * np.log(pred), axis=1).mean()),
        }
    return result


def block_sample(train, rng):
    blocks = list(grouped(train, "cycle").items())
    selected = rng.integers(0, len(blocks), size=len(blocks))
    counts = Counter(blocks[i][0] for i in selected)
    return [train[j] for i in selected for j in blocks[i][1]], dict(sorted(counts.items()))


def evaluate(runs, schedule, seed=None):
    folds, rows = [], []
    rng = None if seed is None else np.random.default_rng(seed)
    for group, test in grouped(runs, schedule).items():
        train = [run for run in runs if key_for(run, schedule) != group]
        if rng is None:
            draws = {key: 1 for key in grouped(train, "cycle")}
        else:
            train, draws = block_sample(train, rng)
        require(not {runs[i].key for i in test} & {r.key for r in train}, "train/test key leakage")
        require(all(key_for(r, schedule) != group for r in train), "held-out forcing group leakage")
        q_eval = np.array([runs[i].q_l_s for i in test])
        masses, grain, diagnostics = predict(train, q_eval)
        predictions = []
        for j, i in enumerate(test):
            r = runs[i]
            predictions.append(
                {
                    "key": r.key,
                    "q_l_s": r.q_l_s,
                    "outside_training_q_range": not min(t.q_l_s for t in train)
                    <= r.q_l_s
                    <= max(t.q_l_s for t in train),
                    "observed_mass_kg": r.report_mass_kg,
                    "mass_predictions_kg": {name: float(p[j]) for name, p in masses.items()},
                    "observed_gsd": r.gsd_target,
                    "gsd_covers_reported_mass": r.gsd_mass_coverage == 1,
                    "gsd_predictions": {name: p[j].tolist() for name, p in grain.items()},
                }
            )
        rows.extend(predictions)
        folds.append(
            {
                "held_out": group,
                "n_train_distinct": len({r.key for r in train}),
                "n_train_with_repeats": len(train),
                "training_cycle_draw_counts": draws,
                "train_keys": sorted({r.key for r in train}),
                "n_test": len(test),
                "fit": diagnostics,
                "mass_metrics": mass_metrics(predictions),
                "gsd_metrics": gsd_metrics(predictions),
                "predictions": predictions,
            }
        )
    require(
        len(rows) == len(runs) and len({r["key"] for r in rows}) == len(runs),
        "held-out prediction coverage error",
    )
    return {
        "pooled_mass_metrics": mass_metrics(rows),
        "pooled_gsd_metrics": gsd_metrics(rows),
        "pooled_gsd_complete_for_reported_mass_metrics": gsd_metrics(rows, complete=True),
        "outside_training_q_range_n": sum(r["outside_training_q_range"] for r in rows),
        "folds": folds,
    }


def describe(runs):
    return {
        "n": len(runs),
        "uc_counts": dict(sorted(Counter(r.uc for r in runs).items())),
        "flood_counts": dict(sorted(Counter(r.flood for r in runs).items())),
        "cycle_counts": {k: len(v) for k, v in grouped(runs, "cycle").items()},
        "q_l_s_range": [min(r.q_l_s for r in runs), max(r.q_l_s for r in runs)],
        "mass_kg_range": [min(r.report_mass_kg for r in runs), max(r.report_mass_kg for r in runs)],
        "clip_rows": sum(len(r.q_clips_l_s) for r in runs),
        "mass_measurement_rows": sum(r.mass_rows for r in runs),
        "complete_hour_or_quarter_label_n": sum(r.complete_hour_labels for r in runs),
        "gsd_sieve_rows": sum(r.gsd_rows for r in runs),
        "gsd_observed_n": sum(r.gsd_target is not None for r in runs),
        "gsd_covers_reported_mass_n": sum(r.gsd_mass_coverage == 1 for r in runs),
        "gsd_covers_reported_mass_and_complete_hour_labels_n": sum(
            r.gsd_mass_coverage == 1 and r.complete_hour_labels for r in runs
        ),
    }


def output_report():
    strict, legacy, provenance = load_runs()
    repeats = {}
    for seed in SEEDS:
        result = evaluate(strict, "upstream", seed)
        # Retain every prediction/fit for deterministic replay, not just a
        # best seed. All seeds attack training-set sensitivity, not model init.
        repeats[str(seed)] = result
    sensitivity = {}
    for model in ("constant", "power", "threshold_hybrid"):
        values = [v["pooled_mass_metrics"][model]["rmse_log"] for v in repeats.values()]
        sensitivity[model] = {
            "min": min(values),
            "median": float(np.median(values)),
            "max": max(values),
        }
    return {
        "schema_version": 1,
        "dataset_doi": "10.57745/QM4ZOO",
        "data_paper_doi": "10.5194/essd-2026-197",
        "environment": {
            "python": sys.version.split()[0],
            "numpy": np.__version__,
            "scipy": scipy.__version__,
            "blas_threads": 1,
        },
        "provenance": provenance,
        "measurement_operators": {
            "q": "Arithmetic mean of clip-associated point-in-time/run-context discharges, not 4 h time average.",
            "mass": "Sum of the finite, reported nonoverlapping collection-row masses; no missing-row imputation or assignment of equal durations.",
            "elapsed": "Nominal run 4 h, not the verified duration of each observed collection row; H2/H4-only sampling is not automatically missing the intervening hour.",
            "composition": "Normalize each measured sieve vector by its bin sum; weight by that collection row's measured dry mass only over rows with grain vectors.",
            "gsd_bin_order_mm": GRAINS,
            "feature_allowlist": ["q_l_s"],
            "grouping_only": ["upstream configuration", "cycle", "flood type", "run key"],
        },
        "spatial_admission": json.loads((HERE / "flume_fields.json").read_text(encoding="utf-8")),
        "strict_sample": describe(strict),
        "strict_runs": [asdict(r) for r in strict],
        "experiments": {
            scheme: evaluate(strict, scheme)
            for scheme in ("upstream", "cycle", "upstream_flood", "flood")
        },
        "exclude_explicitly_missing_mass_rows_sensitivity_upstream": evaluate(
            [r for r in strict if not r.missing_mass_row_names], "upstream"
        ),
        "training_cycle_bootstrap_sensitivity_upstream": {
            "seeds": list(SEEDS),
            "rmse_log_range": sensitivity,
            "experiments": repeats,
        },
        "legacy_misaligned_sensitivity": {
            "use_for_claims": False,
            "summary": describe(legacy),
            "strict_only": sorted(set(r.key for r in strict) - set(r.key for r in legacy)),
            "legacy_only": sorted(set(r.key for r in legacy) - set(r.key for r in strict)),
            "historical_in_sample": {
                label: in_sample(runs) for label, runs in (("legacy", legacy), ("strict", strict))
            },
            "experiment_upstream": evaluate(legacy, "upstream"),
        },
        "claim_boundary": "Held-out outlet aggregate prediction and sampled composition only. No spatial SVE calibration, PDE residual test, local velocity exponent, critical Shields stress, or physical sediment-budget closure.",
    }


def in_sample(runs):
    q = np.array([r.q_l_s for r in runs])
    y = np.log([r.report_mass_kg for r in runs])
    fit = mass_fit(q, y, "power")
    y_hat = mass_predict(q, "power", fit)
    return {
        "beta": float(fit[1]),
        "r2_log": float(1 - ((y - y_hat) ** 2).sum() / ((y - y.mean()) ** 2).sum()),
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output", type=Path, default=DEFAULT_LOG)
    args = p.parse_args()
    result = output_report()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(result, indent=2, allow_nan=False) + "\n", encoding="utf-8", newline="\n"
    )
    print(
        json.dumps(
            {
                k: {"mass": v["pooled_mass_metrics"], "gsd": v["pooled_gsd_metrics"]}
                for k, v in result["experiments"].items()
            },
            indent=2,
            allow_nan=False,
        )
    )


if __name__ == "__main__":
    main()
