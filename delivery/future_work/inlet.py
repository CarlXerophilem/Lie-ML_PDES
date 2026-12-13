"""Replay QM4ZOO outlet prediction with measured inlet forcing (DOI 10.57745/QM4ZOO)."""

from concurrent.futures import ThreadPoolExecutor
from functools import partial
from hashlib import sha256
import io
import json
from pathlib import Path
from urllib.request import urlopen

from flume import grouped, load_runs
import numpy as np

CACHE = Path(__file__).resolve().parents[2] / "build/inlet"
API = "https://entrepot.recherche.data.gouv.fr/api/access/datafile/"


def summarize(data):
    # Johannot et al. section 3.1. Columns 3-5 only. Column 6 measures the outlet.
    command, water, feed = np.loadtxt(io.BytesIO(data), usecols=(2, 3, 4), ndmin=2).T
    active = command > 0
    if not active.any() or not np.isfinite([command, water, feed]).all() or water[active].mean() <= 0:
        raise ValueError("Invalid hydrograph")
    return dict(
        active_samples=int(active.sum()),
        command_l_s=float(command[active].mean()),
        meter_l_s=float(water[active].mean()),
        feed_fraction=float((feed[active] > 0).mean()),
    )


def read(line, *, offline=False):
    key, uid, digest = line.split()
    path = CACHE / (key + ".txt")
    if path.exists():
        data = path.read_bytes()
    elif offline:
        raise FileNotFoundError(f"missing QM4ZOO meter file for {key} in offline mode")
    else:
        with urlopen(API + uid, timeout=60) as response:
            data = response.read(2_000_000)
    if sha256(data).hexdigest() != digest:
        raise ValueError(f"Unexpected data for {key}")
    if not path.exists():
        path.write_bytes(data)
    return key, summarize(data)


def evaluate(runs, measurements, schedule):
    y = np.log([r.report_mass_kg for r in runs])
    clip = np.log([r.q_l_s for r in runs])
    meter = np.log([measurements[r.key]["meter_l_s"] for r in runs])
    feed = [measurements[r.key]["feed_fraction"] for r in runs]
    command = np.log([measurements[r.key]["command_l_s"] for r in runs])
    x = np.column_stack((np.ones(len(y)), clip, meter, feed, command, [r.flood == "LF" for r in runs]))
    result = {}
    designs = {
        "clip": [0, 1],
        "meter": [0, 2],
        "meter_feed": [0, 2, 3],
        "command": [0, 4],
        "flood_class": [0, 5],
    }
    for name, cols in designs.items():
        design = x[:, cols]
        err = np.empty_like(y)
        folds = {}
        for group, test in grouped(runs, schedule).items():
            train = np.ones(len(y), dtype=bool)
            train[test] = False
            beta, _, rank, _ = np.linalg.lstsq(design[train], y[train], rcond=None)
            if rank != len(cols):
                raise ValueError(f"Rank deficient training set for {group}")
            err[test] = design[test] @ beta - y[test]
            folds[group] = float(np.sqrt(np.mean(err[test] ** 2)))
        result[name] = dict(log_rmse=float(np.sqrt(np.mean(err**2))), folds=folds)
    return result


def load_measurements(runs, *, offline=False):
    """Match the pinned hydrographs to the corrected 24-run table."""
    CACHE.mkdir(parents=True, exist_ok=True)
    lines = Path(__file__).with_suffix(".sha256").read_text().splitlines()
    with ThreadPoolExecutor(4) as pool:
        obs = dict(pool.map(partial(read, offline=offline), lines))
    if len(lines) != len(obs) or set(obs) != {r.key for r in runs}:
        raise ValueError("Expected exactly the corrected flume join")
    return obs


def screened_runs(runs, obs):
    """Require reported masses and a sample count within 5% of four hours at 1 Hz."""
    expected = 4 * 3600
    return [
        r
        for r in runs
        if not r.missing_mass_row_names
        and abs(obs[r.key]["active_samples"] - expected) <= 0.05 * expected
    ]


def replay():
    runs, _, _ = load_runs()
    obs = load_measurements(runs)
    subset = screened_runs(runs, obs)
    return dict(
        measurements=obs,
        upstream=evaluate(runs, obs, "upstream"),
        cycle=evaluate(runs, obs, "cycle"),
        screened_keys=[r.key for r in subset],
        screened_upstream=evaluate(subset, obs, "upstream"),
    )


if __name__ == "__main__":
    print(json.dumps(replay(), indent=2, allow_nan=False))
