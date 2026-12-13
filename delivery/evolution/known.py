"""Inverse positive control on observations of a different numerical discretization."""

import numpy as np

from lie_reduce.validation import NUMERIC_ERRORS, FitAudit
from .cloud import Cloud, Sensors, lift, sites
from .experiments import BOUNDS, HORIZON, PROBES, SEED, failure, run_design, split, stats, summarize
from .instruments import channels, compare, locations
from .quotient import time_operator


def gauges(op, row, times, seed, count):
    """One withheld location at unit radius. The quotient contributes initial data only."""
    params, initial = split(row)
    cloud = Cloud(sites(count, [seed, 508]))
    sensor = Sensors(cloud, locations(seed))
    q = cloud.pack(lift(op, cloud, initial))
    values, slopes = [sensor.sample(q)], [sensor.bed_slope(q)]
    for dt in np.diff(times):
        q, _ = cloud.evolve(q, params, dt)
        values.append(sensor.sample(q))
        slopes.append(sensor.bed_slope(q))
    data = np.stack(values, axis=-1)
    gauge = data[:, 0].copy()
    gauge[:, 0] = initial  # The full initial gauge is given independently.
    return gauge, channels(data, np.stack(slopes, axis=-1), params, times)


def observe(state, instrument):
    if instrument == "full":
        return state
    if instrument == "radial_flux":
        return (state[0] * state[1])[None, :]
    raise ValueError(instrument)


def fit_known(op, g, initial, times, observations, instrument, audit):
    """The initial full gauge and g are known. Fit three physical coefficients on a prefix."""
    lo, hi = BOUNDS[1:4].T

    def residual(values):
        state = op.integrate(times, initial, np.r_[g, values], rtol=1e-9)
        return (observe(state[:, 1:], instrument) - observations).ravel()

    return audit.solve(
        residual,
        (lo + hi) / 2,
        (lo, hi),
        x_scale=hi - lo,
        diff_step=2e-5,
        gtol=1e-12,
        ftol=1e-10,
        xtol=1e-10,
        max_nfev=45,
    )


SITES = 1024
TIMES = np.linspace(0, HORIZON, 9)
CUTOFF = 7


def inverse_draw(job):
    i, row, seed = job
    op = time_operator()
    lo, hi = BOUNDS[1:4].T
    results, diagnostics = {}, []
    p, _ = split(row)
    try:
        gauge, readings = gauges(op, row, TIMES, seed, SITES)
    except NUMERIC_ERRORS as exc:
        diagnostics.append(failure(i, "cloud_gauge", exc))
        return results, diagnostics, None
    try:
        check = compare(op, row, TIMES, seed, readings)
    except NUMERIC_ERRORS as exc:
        diagnostics.append(failure(i, "projected_channels", exc))
        check = None
    for instrument in ("full", "radial_flux"):
        fit_data = observe(gauge[:, 1:CUTOFF], instrument)
        noise = np.random.default_rng(seed + 2000).normal(size=fit_data.shape)
        for sigma in (0.0, 0.001):
            label = f"{instrument}_{sigma:g}"
            rows = results.setdefault(label, [])
            audit = FitAudit(label)
            try:
                fit = fit_known(
                    op,
                    p[0],
                    gauge[:, 0],
                    TIMES[:CUTOFF],
                    fit_data + sigma * noise,
                    instrument,
                    audit,
                )
                prediction = op.integrate(TIMES, gauge[:, 0], np.r_[p[0], fit.x])
                J = fit.jac * (hi - lo)
                s = np.linalg.svd(J, compute_uv=False)
                holdout = prediction[:, CUTOFF:] - gauge[:, CUTOFF:]
                rows.append(
                    dict(
                        parameter_rms=np.sqrt(np.mean(((fit.x - p[1:]) / (hi - lo)) ** 2)),
                        future_state_rms=np.sqrt(np.mean(holdout**2)),
                        training_rms=np.sqrt(np.mean(fit.fun**2)),
                        min_scaled_sensitivity=s[-1],
                        numerical_rank=int(np.linalg.matrix_rank(J)),
                        boundary=bool(fit.active_mask.any()),
                    )
                )
            except NUMERIC_ERRORS as exc:
                diagnostics.append({**failure(i, label, exc), **audit.record(exc)})
                continue
            if audit.rejected_trials:
                diagnostics.append({"index": i, **audit.record()})
    return results, diagnostics, check


def inverse_control(count=16, seed=SEED, workers=1):
    """Only publish errors, sensitivity diagnostics and reasons for rejection."""
    results, diagnostics = {}, []
    readouts = []
    for scores, events, check in run_design(inverse_draw, count, seed, workers):
        if check is not None:
            readouts.append(check)
        diagnostics.extend(events)
        for key, entries in scores.items():
            results.setdefault(key, []).extend(entries)
    return dict(
        draws=count,
        seed=seed,
        fit_times=CUTOFF - 1,
        held_out_times=len(TIMES) - CUTOFF,
        known="initial full gauge and gravity",
        source="independent unstructured cloud",
        cloud_sites=SITES,
        readout=dict(
            accepted=len(readouts), sites=PROBES, angles=PROBES, bins=4, rms=summarize(readouts)
        ),
        summaries={
            name: dict(
                accepted=len(rows),
                boundary_fits=sum(r["boundary"] for r in rows),
                **{
                    k: stats([r[k] for r in rows])
                    for k in (
                        "parameter_rms",
                        "future_state_rms",
                        "training_rms",
                        "min_scaled_sensitivity",
                        "numerical_rank",
                    )
                },
            )
            for name, rows in results.items()
        },
        diagnostics=diagnostics,
    )
