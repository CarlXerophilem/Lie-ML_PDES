"""Inverse positive control on observations of a different numerical discretization."""

import numpy as np

from lie_reduce.validation import NUMERIC_ERRORS, FitAudit
from .balance import Mesh, conserved, primitive
from .experiments import BOUNDS, HORIZON, SEED, design, failure, split, stats
from .quotient import time_operator


def gauges(mesh, row, times):
    """Sample a single gauge at r=1 from finite volumes. No quotient prediction is used."""
    params, initial = split(row)
    middle = len(mesh.s) // 2
    if abs(mesh.s[middle, 0]) > 1e-12:
        raise ValueError("the gauge needs an odd number of rings")
    q = conserved(mesh.reconstruct(initial))
    values = [initial]
    for dt in np.diff(times):
        q, _ = mesh.advance(q, params, dt)
        values.append(primitive(q)[:, middle, 0])
    return np.stack(values, axis=1)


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


def inverse_control(count=16, seed=SEED):
    """Only publish errors, sensitivity diagnostics and reasons for rejection."""
    op = time_operator()
    mesh = Mesh(op, 33, 12)
    times = np.linspace(0, HORIZON, 9)
    cutoff = 7
    lo, hi = BOUNDS[1:4].T
    results = {}
    diagnostics = []
    for i, row in enumerate(design(count, seed)):
        p, _ = split(row)
        gauge = gauges(mesh, row, times)
        for instrument in ("full", "radial_flux"):
            fit_data = observe(gauge[:, 1:cutoff], instrument)
            noise = np.random.default_rng(seed + 2000 + i).normal(size=fit_data.shape)
            for sigma in (0.0, 0.001):
                label = f"{instrument}_{sigma:g}"
                rows = results.setdefault(label, [])
                audit = FitAudit(label)
                try:
                    fit = fit_known(
                        op,
                        p[0],
                        gauge[:, 0],
                        times[:cutoff],
                        fit_data + sigma * noise,
                        instrument,
                        audit,
                    )
                    prediction = op.integrate(times, gauge[:, 0], np.r_[p[0], fit.x])
                    J = fit.jac * (hi - lo)
                    s = np.linalg.svd(J, compute_uv=False)
                    holdout = prediction[:, cutoff:] - gauge[:, cutoff:]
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
    return dict(
        draws=count,
        seed=seed,
        fit_times=cutoff - 1,
        held_out_times=len(times) - cutoff,
        known="initial full gauge and gravity",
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
