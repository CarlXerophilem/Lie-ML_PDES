"""Probe only the operators supported by the measured channels, with complete group holdouts."""

import numpy as np
from scipy.linalg import solve
from scipy.optimize import lsq_linear
from scipy.spatial.distance import cdist

from lie_reduce.models import euler_spec, planar_e2_spec
from lie_reduce.validation import check_fit, finite
from qm4zoo_inverse import collisions, observation_kernel

from .measurements import FISH_DOI, FISH_HASH, SURVEY_HASH, fishway, flume, measured_bins, surveys


def rmse(error):
    return float(np.sqrt(np.mean(finite(np.asarray(error), "prediction error") ** 2)))


def kernel_map(x, y, *, spatial=False):
    """Training-only scaling, Gaussian features and a small positive ridge.

    Spatial fits use one length scale for both axes. The same weights act on
    both components of a horizontal vector under changes of frame.
    """
    mean = x.mean(axis=0)
    scale = np.maximum(x.std(axis=0), 1e-8)
    if spatial:
        scale = np.linalg.norm(scale)

    def standard(u):
        return (u - mean) / scale

    # A bounded basis avoids a dense Gram matrix on the Kinect maps.
    n = min(len(x), 64)
    ids = np.random.default_rng(401).choice(len(x), n, replace=False)
    centers = standard(x[ids])
    width = 0.32 if spatial else np.sqrt(x.shape[1])

    def features(u):
        return np.exp(-cdist(standard(u), centers, "sqeuclidean") / (2 * width**2))

    phi = features(x)
    offset = phi.mean(axis=0)
    phi -= offset
    base = y.mean(axis=0)
    gram = phi.T @ phi + (1e-4 * len(y)) * np.eye(n)
    weights = solve(gram, phi.T @ (y - base), assume_a="pos")
    return lambda u: finite(base + (features(u) - offset) @ weights, "kernel prediction")


def outlet_scores(runs, obs):
    """UC-level holdouts on totals. No outlet signal enters a forcing feature."""
    groups = np.array([r.uc for r in runs])
    x = np.array([[np.log(obs[r.key]["meter_l_s"]), obs[r.key]["feed_fraction"]] for r in runs])
    y = np.log([r.report_mass_kg for r in runs])
    errors = {name: np.empty_like(y) for name in ("constant", "meter_linear", "kernel")}
    by_group = {}
    for group in np.unique(groups):
        test = groups == group
        train = ~test
        mean = y[train].mean()
        errors["constant"][test] = mean - y[test]
        affine = np.column_stack((np.ones(len(y)), x[:, 0]))
        beta, _, rank, _ = np.linalg.lstsq(affine[train], y[train], rcond=None)
        if rank != 2:
            raise ArithmeticError("singular meter control")
        errors["meter_linear"][test] = affine[test] @ beta - y[test]
        errors["kernel"][test] = kernel_map(x[train], y[train])(x[test]) - y[test]
        by_group[str(group)] = {key: rmse(v[test]) for key, v in errors.items()}
    return dict(runs=len(y), log_rmse={key: rmse(v) for key, v in errors.items()}, held_out=by_group)


def exposure(samples, centers, width, offset):
    """Compute inlet exposure in four nominal bins on a fold-specific set of centers."""
    q, feed = samples.T
    basis = np.exp(-0.5 * ((q[:, None] - centers) / width) ** 2)
    phi = np.column_stack((np.ones(len(q)), basis * (1 - feed[:, None]), basis * feed[:, None]))
    edges = np.rint(len(q) * (np.array([0.25, 0.5, 0.75]) + offset)).astype(int)
    return np.stack([block.sum(axis=0) / 3600 for block in np.split(phi, edges)])


def bin_operator(bins, offset=0.0, trace=False):
    """Infer a nonnegative observable outlet rate from integral observations.

    Bin labels provide order only. Equal active-sample fractions approximate
    the four nominal hours. No differentiation or synchronization is asserted.
    """
    groups = np.array([r.uc for r, _, _ in bins])
    mass = np.stack([totals for _, _, totals in bins])
    forecast = np.empty_like(mass)
    control = np.empty_like(mass)
    for group in np.unique(groups):
        test = groups == group
        train = ~test
        water = np.concatenate([bins[i][1][:, 0] for i in np.flatnonzero(train)])
        centers = np.quantile(water, np.linspace(0.05, 0.95, 8))
        width = max(np.std(water) * 0.5, 1e-6)

        A = np.array([exposure(samples, centers, width, offset) for _, samples, _ in bins])
        dim = A.shape[-1]
        x = np.vstack((A[train].reshape(-1, dim), 0.1 * np.eye(dim)))
        y = np.r_[mass[train].ravel(), np.zeros(dim)]
        fit = lsq_linear(x, y, bounds=(0, np.inf), method="bvls", tol=1e-11)
        weights = check_fit(fit, lambda w, x=x, y=y: x @ w - y, (0.0, np.inf)).x
        forecast[test] = A[test] @ weights
        control[test] = mass[train].mean(axis=0)
    # Expose only held-out cumulative comparisons to the transient browser session.
    if trace:
        return np.cumsum(mass, axis=1), np.cumsum(forecast, axis=1)
    return dict(
        runs=len(mass),
        bins=int(mass.size),
        offset=offset,
        kg_bin_rmse=rmse(forecast - mass),
        kg_bin_control=rmse(control - mass),
        kg_total_rmse=rmse((forecast - mass).sum(axis=1)),
    )


def qm_report(data):
    runs, screened, obs, meta = data
    bins = measured_bins(screened)
    # A null direction of a local discharge map must still pass the mass balance.
    guards = {}
    for spec in (euler_spec(), planar_e2_spec()):
        witness = observation_kernel(spec)
        guards[spec.name] = dict(
            unseen_direction=True, continuity_rejected=bool(witness["on_shell_mass_defect"])
        )
    clashes = collisions(runs)
    return dict(
        doi="10.57745/QM4ZOO",
        conflicts=len(meta["clip_key_conflicts"]),
        meter_samples=sum(v["active_samples"] for v in obs.values()),
        clips=meta["clip_rows"],
        matched_mass_rows=sum(r.mass_rows for r in runs),
        distinct_clip_means=clashes["distinct_clip_means"],
        clip_only_log_rmse_floor=clashes["best_in_sample_log_rmse"],
        reported=outlet_scores(runs, obs),
        screened=outlet_scores(screened, obs),
        weak_bins=[bin_operator(bins, offset) for offset in (0.0, -0.02, 0.02)],
        flux_kernel=guards,
        identified_pde=None,
        identified_generators=None,
        limitation="No synchronized local depth, depth-averaged vector and bed evolution.",
    )


def kinect_inputs(block):
    """Center prior survey levels on the prior mask, before any forecast loss is known."""
    x = block["x"]
    base, surface = block["prior_levels"]
    return np.column_stack((x[:, 2] - base, x[:, 3:6], x[:, 6] - surface))


def kinect_report(blocks, live_index=None):
    results = []
    for group in sorted({b["group"] for b in blocks}):
        train = [b for b in blocks if b["group"] != group]
        test = [b for b in blocks if b["group"] == group]
        x = np.vstack([kinect_inputs(b) for b in train])
        y = np.concatenate([b["y"] for b in train])
        bed = kernel_map(x[:, :-1], y)
        water = kernel_map(x, y)
        for b in test:
            z, target = kinect_inputs(b), b["y"]
            if live_index is not None and b is blocks[live_index]:
                return b["x"][:, :2], target, water(z)
            results.append(
                dict(
                    group=group,
                    n=len(target),
                    persistence=rmse(target),
                    bed=rmse(bed(z[:, :-1]) - target),
                    prior_surface=rmse(water(z) - target),
                )
            )
    keys = ("persistence", "bed", "prior_surface")

    def average(items):
        return {k: float(np.mean([r[k] for r in items])) for k in keys}

    return dict(
        doi="10.5281/zenodo.17777387",
        manifest_sha256=SURVEY_HASH,
        maps=len(results),
        cases=len({b["case"] for b in blocks}),
        sites=sum(r["n"] for r in results),
        omitted="O4 event 2 to 3 lacks the prior water frame",
        map_mean_rmse_mm=average(results),
        held_out={
            g: average([r for r in results if r["group"] == g])
            for g in sorted({r["group"] for r in results})
        },
        identified_pde=None,
        limitation="No matched velocity. The forecasts advance one event.",
    )


def spatial_scores(x, y, live=False):
    """Five disjoint slabs perpendicular to the acquisition x axis, fixed before any fit."""
    groups = np.digitize(x[:, 0], np.linspace(x[:, 0].min(), x[:, 0].max(), 6)[1:-1])
    if len(np.unique(groups)) != 5:
        raise ValueError("empty spatial block")
    errors = {m: np.empty_like(y) for m in ("mean", "nearest", "kernel")}
    if y.shape[1] == 2:
        errors["orbit_restriction"] = np.empty_like(y)
    R = np.array([[0.0, -1.0], [1.0, 0.0]])
    # Test covariance of the algorithm at fixed observation indices.
    xp = x @ R.T + [3.4, -2.7]
    yp = y @ R.T if y.shape[1] == 2 else y
    frame_defect = 0.0
    for block in range(5):
        test, train = groups == block, groups != block
        pred = kernel_map(x[train], y[train], spatial=True)(x[test])
        errors["mean"][test] = y[train].mean(axis=0) - y[test]
        ids = cdist(x[test], x[train]).argmin(axis=1)
        errors["nearest"][test] = y[train][ids] - y[test]
        errors["kernel"][test] = pred - y[test]
        alt = kernel_map(xp[train], yp[train], spatial=True)(xp[test])
        target = pred @ R.T if y.shape[1] == 2 else pred
        frame_defect = max(frame_defect, float(np.max(abs(alt - target))))
        if y.shape[1] == 2:
            # A necessary pairwise consequence of rotation and dilation, allowing a free centre.
            centered = x - x[train].mean(axis=0)
            design = np.stack((centered, centered @ R.T), axis=-1)
            mean = y[train].mean(axis=0)
            coef, _, rank, _ = np.linalg.lstsq(
                design[train].reshape(-1, 2), (y[train] - mean).ravel(), rcond=None
            )
            if rank != 2:
                raise ArithmeticError("singular orbit restriction")
            errors["orbit_restriction"][test] = mean + design[test] @ coef - y[test]
    if live:
        return x, y, y + errors["kernel"]
    return dict(
        sites=len(x),
        slabs=5,
        frame_defect=frame_defect,
        component_rmse={name: rmse(err) for name, err in errors.items()},
    )


def fish_report(fields):
    xy = fields["Depth"][0]
    uv = fields["Velocity"][0]
    distance = cdist(xy, uv).min(axis=1)
    return dict(
        doi=FISH_DOI,
        sha256=FISH_HASH,
        distance_tolerance=1e-6,
        coincident=int((distance <= 1e-6).sum()),
        median_separation=float(np.median(distance)),
        depth=spatial_scores(*fields["Depth"]),
        velocity=spatial_scores(*fields["Velocity"]),
        identified_pde=None,
        limitation="Unpaired spatial channels. No depth-average or time record assumed.",
    )


def observations(offline=False):
    return dict(
        qm4zoo=qm_report(flume(offline)),
        kinect=kinect_report(surveys(offline)),
        fishway=fish_report(fishway(offline)),
    )
