"""Held-out next-event bed-map prediction from measured Kinect surveys, not a PDE fit."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import zlib

import h5py
import numpy as np

from dambreak_fetch import CASES, DOI, RECORD

STRIDE = 6
SEEDS = (7, 19, 31)
GEOMETRIES = {"C": "rectangular_lateral", "O": "rounded_lateral", "P": "central_pier"}


def load(cache, surface=False):
    manifest = json.loads((cache / "members.json").read_text(encoding="utf-8"))
    if manifest["doi"] != DOI or manifest["record"] != RECORD or set(manifest["members"]) != set(CASES):
        raise ValueError("require all six cases from the version-pinned pool")
    blocks = []
    spatial_checks = {}
    for case in sorted(CASES):
        members = manifest["members"][case]
        arrays = {}
        grid = None
        for name, receipt in members.items():
            p = cache / case / name
            raw = p.read_bytes()
            if (
                hashlib.sha256(raw).hexdigest() != receipt["sha256"]
                or f"{zlib.crc32(raw):08x}" != receipt["crc32"]
            ):
                raise ValueError(f"bad provenance hash for {case}/{name}")
            with h5py.File(p, "r") as f:
                coords = [f[n][:] for n in ("gX", "gY")]
                if grid is None:
                    grid = coords
                if not all(np.array_equal(a, b) for a, b in zip(coords, grid, strict=True)):
                    raise ValueError(f"coordinate mismatch in {case}/{name}")
                if not all(np.all(np.isfinite(a)) for a in coords):
                    raise ValueError(f"invalid coordinates in {case}/{name}")
                if name.startswith("surface"):
                    if not surface:
                        continue
                    if f["wse[mm]"].shape != grid[0].shape:
                        raise ValueError(f"surface shape mismatch in {case}/{name}")
                    arrays[name] = f["wse[mm]"][::STRIDE, ::STRIDE].astype(float)
                    continue
                vals = [k for k in f if re.fullmatch(r"(?:Dsand[0-9]+|D_offset)\[mm\]", k)]
                if len(vals) != 1 or f[vals[0]].shape != grid[0].shape:
                    raise ValueError(f"unrecognized elevation array in {case}/{name}")
                arrays[name] = f[vals[0]][::STRIDE, ::STRIDE].astype(float)
                if name == "offset.h5":
                    valid = f["mask"][::STRIDE, ::STRIDE] != 0
        xx, yy = [a[::STRIDE, ::STRIDE].astype(float) for a in grid]
        surface_maps = {}
        if surface:
            for event in ((1,) if case == "O4" else (1, 2)):
                key = f"surface{event}.h5"
                prefix = f"{case}/water{event}_h5/wse_t"
                member = members[key]["zip_member"]
                if (
                    not member.startswith(prefix)
                    or abs(float(member[len(prefix) : -3].replace("_", ".")) - 1.5) > 0.05
                ):
                    raise ValueError(f"misaligned surface {member}")
                surface_maps[event] = arrays.pop(key)
        if set(arrays) != {"offset.h5", *(f"sand{i}.h5" for i in range(4))}:
            raise ValueError("require the published zero and three subsequent surveys")
        base = arrays["offset.h5"]
        beds = [arrays[f"sand{i}.h5"] for i in range(4)]
        spatial_checks[case] = {
            "grid_shape": list(grid[0].shape),
            "matched_full_grids": True,
            "stride": STRIDE,
            "sand0_max_abs_mm": float(np.nanmax(np.abs(beds[0]))),
        }
        for j in (1, 2):
            last_increment = beds[j] - beds[j - 1]
            target = beds[j + 1] - beds[j]
            cumulative_change = beds[j] - beds[0]
            candidate = (
                valid & np.isfinite(base) & np.isfinite(cumulative_change) & np.isfinite(last_increment)
            )
            if surface:
                if j not in surface_maps:
                    continue
                candidate &= np.isfinite(surface_maps[j])
            keep = candidate & np.isfinite(target)
            # Reference levels for translation-invariant features use only prior measurements.
            prior_levels = [float(np.median(base[candidate]))]
            if surface:
                prior_levels.append(float(np.median(surface_maps[j][candidate])))
            # The target contributes only a scoring-validity mask, not a feature.
            x = np.column_stack(
                [
                    z[keep]
                    for z in (xx, yy, base, cumulative_change, last_increment, np.full_like(xx, j))
                ]
            )
            if surface:
                x = np.column_stack((x, surface_maps[j][keep]))
            blocks.append(
                {
                    "case": case,
                    "event_from": j,
                    "group": GEOMETRIES[case[0]],
                    "prior_levels": prior_levels,
                    "x": x,
                    "y": target[keep],
                    "omitted_after_observation": int(candidate.sum() - keep.sum()),
                }
            )
            if len(x) < 200:
                raise ValueError(f"insufficient jointly observed sites in {case}/{j}")
    return blocks, spatial_checks, manifest


def ridge(x, y, penalty):
    x = np.column_stack((np.ones(len(x)), x))
    r = np.eye(x.shape[1])
    r[0, 0] = 0
    weights = np.linalg.solve(x.T @ x + len(x) * penalty * r, x.T @ y)
    return lambda z: weights[0] + z @ weights[1:]


def scores(block, predictions):
    by_method = {}
    y = block["y"]
    for method, values in predictions.items():
        v = np.asarray(values) - y
        by_method[method] = {
            "rmse_mm": float(np.sqrt(np.mean(v * v))),
            "mae_mm": float(np.mean(np.abs(v))),
            "bias_mm": float(np.mean(v)),
        }
    return by_method


def run(blocks, surface=False):
    reports = []
    for group in sorted(set(GEOMETRIES.values())):
        train = [b for b in blocks if b["group"] != group]
        test = [b for b in blocks if b["group"] == group]
        x, y = np.concatenate([b["x"] for b in train]), np.concatenate([b["y"] for b in train])
        mean = x.mean(0)
        scale = np.maximum(x.std(0), 1e-10)
        standard = lambda z: (z - mean) / scale
        x = standard(x)
        bed = slice(None, -1 if surface else None)
        linear = ridge(x[:, bed], y, 1e-3)
        if surface:
            augmented = ridge(x, y, 1e-3)
        extras = []
        for seed in (() if surface else SEEDS):
            rng = np.random.default_rng(seed)
            w = rng.normal(0, 1 / np.sqrt(x.shape[1]), size=(x.shape[1], 48))
            a = rng.uniform(-1, 1, 48)
            features = lambda z, w=w, a=a: np.column_stack((z, np.tanh(z @ w + a)))
            extras.append((seed, features, ridge(features(x), y, 1e-3)))
        for block in test:
            z = standard(block["x"])
            fits = {
                "persistence": np.zeros(len(z)),
                "repeat_last_increment": block["x"][:, 4],
                "ridge": linear(z[:, bed]),
            }
            if surface:
                fits["ridge_with_prior_surface"] = augmented(z)
            fits.update(
                {
                    f"tanh_features_seed_{seed}": predictor(featurize(z))
                    for seed, featurize, predictor in extras
                }
            )
            reports.append(
                {
                    "case": block["case"],
                    "held_out_configuration_family": group,
                    "trained_cases": sorted({b["case"] for b in train}),
                    "from_event": block["event_from"],
                    "target_event": block["event_from"] + 1,
                    "sites": len(z),
                    "omitted_after_observation": block["omitted_after_observation"],
                    "scores": scores(block, fits),
                }
            )
    return reports


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--cache", type=Path, default=Path("build/future-dambreak"))
    ap.add_argument("--out", type=Path)
    ap.add_argument(
        "--surface", action="store_true", help="compare ridge with and without prior water surface"
    )
    args = ap.parse_args()
    blocks, checks, manifest = load(args.cache, args.surface)
    maps = run(blocks, args.surface)
    expected = 11 if args.surface else 12
    if len(maps) != expected or len({(m["case"], m["target_event"]) for m in maps}) != expected:
        raise ValueError("unexpected number of unique case-event pairs")
    summary = {
        method: {
            metric: float(np.mean([m["scores"][method][metric] for m in maps]))
            for metric in ("rmse_mm", "mae_mm", "bias_mm")
        }
        for method in maps[0]["scores"]
    }
    record = {
        "scope": "conditional next-event bed increment from measured previous maps; no PDE coefficient fit",
        "physics_observation_gate": "no co-timed depth-averaged u,v and evolving B during the transient",
        "features": [
            "x_mm",
            "y_mm",
            "initial_offset_mm",
            "previous_cumulative_change_from_measured_sand0_mm",
            "previous_increment_mm",
            "event_index",
        ],
        "split": "whole C/O/P configuration-code family held out; no held-out case samples or labels enter the fit",
        "units": "millimetres",
        "h5py": h5py.__version__,
        "numpy": np.__version__,
        "train_seeds": SEEDS,
        "equal_map_mean_scores": summary,
        "per_map": maps,
        "grid_checks": checks,
        "source": manifest,
        "script_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
    }
    if args.surface:
        record["features"].append("prior_event_surface_nearest_1.5s_mm")
        record["omitted"] = "O4 event 3 lacks the event 2 surface in the pinned ZIP"
        record["train_seeds"] = []
    filename = "surface.json" if args.surface else "dambreak.json"
    out = args.out or Path(__file__).resolve().parents[1] / "logs/future_work" / filename
    out.write_text(json.dumps(record, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
