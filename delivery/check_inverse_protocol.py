"""Observation-only, off-gauge inverse check; does not overwrite the historical benchmark."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import platform

import numpy as np
import scipy
from numpy.polynomial.chebyshev import chebval
from scipy.interpolate import CubicSpline
from scipy.optimize import least_squares
import torch

from planar import bench as B
from planar.classical import collocate
from planar.model import reference, reference_w

HERE = Path(__file__).resolve().parent
WEIGHTS = HERE / "logs/planar_ml/weights_lnn_pinn.npz"
WEIGHTS_SHA256 = "5e6c94817725d1f2a85c8d0a1c08bce5a6d90e5be05670d73c8faab0cc4e0633"
LO = np.array([1.5, 2.0, 1.0])
HI = np.array([3.5, 10.0, 3.0])
CENTER = (LO + HI) / 2
FIT = np.linspace(0.85, 2.0, 25)
CHECK = (FIT[:-1] + FIT[1:]) / 2
QUAD = np.linspace(0.85, 2.0, 461)
REF_QUAD = np.linspace(0.85, 2.0, 4601)


def model_at(nu):
    raw = dict(zip(("m", "kappa", "delta"), map(float, nu), strict=True))
    base, _, _, _, branches = B.tuple_model(raw, B.F_BEND)
    return raw, base, branches[1]


def bed_map(base, grid, depth):
    if not np.all(np.isfinite(depth)) or np.min(depth) <= 0:
        raise ValueError("non-wet or nonfinite depth profile")
    _, _, slope = base.DN(grid, depth)
    return CubicSpline(grid, slope).antiderivative()


def reference_predictor(nu):
    _, base, (ell, _, a) = model_at(nu)
    sides = {
        side: reference(base, ell, a, side, B.ANNULUS["sides"][side], rtol=1e-13, atol=1e-14)
        for side in (-1, 1)
    }
    if any(v["reason"] != "boundary_reached" for v in sides.values()):
        raise ValueError("benchmark reference did not cover both halves")

    def depth(r):
        d = r - 1
        y = np.ones_like(d)
        for side in (-1, 1):
            valid = side * d > 0
            y[valid] = 1 + d[valid] * (ell + reference_w(sides[side], side * d[valid]))
        return y

    z = bed_map(base, REF_QUAD, depth(REF_QUAD))
    return lambda r: np.vstack((depth(r), z(r) - z(1)))


def neural_predictor(net, nu):
    raw, base, (ell, _, _) = model_at(nu)

    def depth(r):
        d = r - 1
        rh = (d - B.ANNULUS["rc"]) / B.ANNULUS["rs"]
        features = np.repeat(np.asarray([B.nu_hat(raw)]), len(d), axis=0)
        with torch.no_grad():
            remainder = net(torch.from_numpy(rh), torch.from_numpy(features)).numpy()
        return 1 + d * (ell + d * remainder)

    z = bed_map(base, QUAD, depth(QUAD))
    return lambda r: np.vstack((depth(r), z(r) - z(1)))


def classical_predictor(nu):
    _, base, (ell, _, _) = model_at(nu)
    order = {-1: 16, 1: 28}
    sides = {
        side: collocate(base, ell, side, span, order[side]) for side, span in B.ANNULUS["sides"].items()
    }
    if not all(v["success"] for v in sides.values()):
        raise ValueError("collocation rejected")

    def depth(r):
        d = r - 1
        y = np.ones_like(d)
        for side in (-1, 1):
            valid = side * d > 0
            x = side * d[valid]
            w = x * chebval(2 * x / B.ANNULUS["sides"][side] - 1, sides[side]["coeffs"])
            y[valid] = 1 + d[valid] * (ell + w)
        return y

    z = bed_map(base, QUAD, depth(QUAD))
    return lambda r: np.vstack((depth(r), z(r) - z(1)))


def solve(predictor, data, initial):
    """No clean profile, clean RMS, midpoint target, or true nu is accepted."""
    scales = np.maximum(np.sqrt(np.mean(data**2, axis=1)), [0.25, 0.25])[:, None]
    rejected = 0

    def res(nu):
        nonlocal rejected
        try:
            return ((predictor(nu)(FIT) - data) / scales).ravel()
        except ValueError:
            rejected += 1
            return np.full(data.size, 1e4)

    fit = least_squares(
        res,
        initial,
        bounds=(LO, HI),
        x_scale=HI - LO,
        diff_step=1e-4,
        ftol=1e-8,
        xtol=1e-8,
        gtol=1e-8,
        max_nfev=25,
    )
    return fit, rejected


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=HERE / "logs/data_discovery/observation_only.json")
    args = parser.parse_args()
    torch.set_default_dtype(torch.float64)
    torch.set_num_threads(1)
    digest = hashlib.sha256(WEIGHTS.read_bytes()).hexdigest()
    if digest != WEIGHTS_SHA256:
        raise ValueError("frozen weight checksum changed")
    net = B.LNNPINN(in_dim=4, width=32)
    with np.load(WEIGHTS, allow_pickle=False) as weights:
        weights_key = {"A": "inp.weight", "b": "inp.bias"}
        net.load_state_dict(
            {weights_key.get(k, k): torch.from_numpy(weights[k]) for k in weights.files}
        )
    net.eval()
    lnn = lambda nu: neural_predictor(net, nu)
    results = []
    for i, raw in enumerate(B.sample(B.BOX, B.N_TEST, B.SEED_TEST)):
        nu = np.array([raw["m"], raw["kappa"], raw["delta"]])
        truth = reference_predictor(nu)
        exact_samples = truth(FIT)
        for sigma in (0.0, 0.02):
            rng = np.random.default_rng(4410 + i)
            # Clean RMS defines simulated instrument noise, never a fit input.
            data = exact_samples + sigma * np.sqrt(np.mean(exact_samples**2, axis=1))[
                :, None
            ] * rng.normal(size=exact_samples.shape)
            neural, net_rejections = solve(lnn, data, CENTER)
            cold, cold_rejections = solve(classical_predictor, data, CENTER)
            warm, warm_rejections = solve(classical_predictor, data, neural.x)
            row = {"tuple": i, "noise": sigma, "truth": nu.tolist(), "methods": {}}
            for name, fit, rejected, predictor in (
                ("lnn", neural, net_rejections, lnn),
                ("cheb_box_center", cold, cold_rejections, classical_predictor),
                ("cheb_lnn_start", warm, warm_rejections, classical_predictor),
            ):
                try:
                    err = np.max(np.abs(predictor(fit.x)(CHECK) - truth(CHECK)), axis=1)
                    valid = True
                except ValueError:
                    err, valid = [None, None], False
                row["methods"][name] = {
                    "fit_status": int(fit.status),
                    "fit_success": bool(fit.success and valid),
                    "fit_cost": float(fit.cost),
                    "optimizer_nfev": int(fit.nfev),
                    "rejected_candidate_evaluations": rejected,
                    "nu": fit.x.tolist(),
                    "scaled_param_rms": float(np.sqrt(np.mean(((fit.x - nu) / (HI - LO)) ** 2))),
                    "midpoint_max_abs_H": err[0],
                    "midpoint_max_abs_Z": err[1],
                }
            results.append(row)
        print(f"completed tuple {i+1}/{B.N_TEST}", flush=True)
    summary = {}
    for sigma in (0.0, 0.02):
        methods = {}
        for name in ("lnn", "cheb_box_center", "cheb_lnn_start"):
            rows = [r["methods"][name] for r in results if r["noise"] == sigma]
            valid = [r for r in rows if r["midpoint_max_abs_H"] is not None]
            metrics = ("scaled_param_rms", "midpoint_max_abs_H", "midpoint_max_abs_Z")
            methods[name] = {
                "valid_profiles": len(valid),
                "fit_successes": sum(s["fit_success"] for s in rows),
                **{
                    name: float(np.median([s[name] for s in valid])) if valid else None
                    for name in metrics
                },
            }
        summary[str(sigma)] = methods
    receipt = {
        "scope": "second synthetic audit; fixed PDE family; no field calibration, continuous error bound, or timing claim",
        "weights_sha256": digest,
        "data_seed": "4410 + frozen test tuple index",
        "noise_levels": [0, 0.02],
        "fit_radii": FIT.tolist(),
        "check_midpoints": CHECK.tolist(),
        "scaling": "field RMS computed from noisy fit observations, floored at 0.25",
        "versions": {
            "python": platform.python_version(),
            "numpy": np.__version__,
            "scipy": scipy.__version__,
            "torch": torch.__version__,
        },
        "records": results,
        "by_noise_median": summary,
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(receipt, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
