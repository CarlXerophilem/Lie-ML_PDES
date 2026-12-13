"""Reproducible Cauchy tests. Reports contain diagnostics only."""

import numpy as np
from scipy.stats import qmc

from lie_reduce.validation import NUMERIC_ERRORS, finite
from .balance import Mesh, conserved, primitive
from .cartesian import check_cartesian
from .transverse import AMPLITUDE, STRENGTH, discriminate
from .quotient import OutsideChart, check_wet, radial_operator, time_operator

SEED = 1308225
HORIZON = 0.32
LEVELS = (8, 16, 32)
# Columns are physical coefficients, initial section data, and radial-only inputs.
BOUNDS = np.array(
    [
        [0.8, 1.2],
        [0.32, 0.78],
        [0.08, 0.16],
        [0.0, 0.45],
        [0.58, 1.0],
        [0.12, 0.26],
        [0.14, 0.29],
        [-0.15, 0.13],
        [1.5, 3.5],
        [-0.06, 0.06],
        [-0.2, 0.2],
    ]
)


def design(count, seed=SEED):
    """No fitted parameters, endpoint conditions or profiles enter the draw."""
    if count < 1:
        raise ValueError("empty design")
    points = qmc.LatinHypercube(d=len(BOUNDS), seed=seed).random(count)
    return qmc.scale(points, *BOUNDS.T)


def split(row, axis="time"):
    if axis == "time":
        return row[:4], row[4:8]
    if axis != "radius":
        raise ValueError(axis)
    return np.r_[row[:4], row[8:10]], np.r_[row[4:8], row[10]]


def stats(values):
    x = np.asarray(values, dtype=float)
    if not x.size:
        return None
    finite(x, "summary")
    return dict(zip(("min", "median", "max"), map(float, np.quantile(x, [0, 0.5, 1])), strict=True))


def grid_error(mesh, q, section):
    delta = primitive(q) - mesh.reconstruct(section)
    global_rms = np.sqrt(
        (delta**2 * mesh.area).sum(axis=(0, -1, -2)) / (4 * mesh.sectors * mesh.area.sum())
    )
    return global_rms, np.max(np.abs(delta), axis=(-2, -1))


def rk4(op, init, params, steps):
    y = init.copy()
    dt = HORIZON / steps
    for i in range(steps):
        t = i * dt
        a = op.rhs(t, y, params)
        b = op.rhs(t + dt / 2, y + dt * a / 2, params)
        c = op.rhs(t + dt / 2, y + dt * b / 2, params)
        d = op.rhs(t + dt, y + dt * c, params)
        y += dt / 6 * (a + 2 * b + 2 * c + d)
    return y


def ode_test(op, row, rng):
    p, y = split(row, op.axis)
    coordinate = np.linspace(0, HORIZON, 17) if op.axis == "time" else np.linspace(1, 1.04, 17)
    a = op.integrate(coordinate, y, p)
    b = op.integrate(coordinate, y, p, method="Radau", rtol=1e-9)
    pert = rng.normal(size=len(y))
    pert *= 1e-6 / np.linalg.norm(pert)
    d = op.integrate(coordinate, y + pert, p)
    singular = [
        np.linalg.svd(op.system(z, state, p)[0], compute_uv=False)
        for z, state in zip(coordinate, a.T, strict=True)
    ]
    metrics = dict(
        solver_difference=float(np.max(abs(a - b))),
        initial_gain=float(np.max(np.linalg.norm(d - a, axis=0)) / np.linalg.norm(pert)),
        min_gap=check_wet(a, p[0]),
        min_principal_singular_value=min(s[-1] for s in singular),
        max_principal_condition=max(s[0] / s[-1] for s in singular),
    )
    if op.axis == "time":
        metrics.update(check_cartesian(p, y, rng))
        for count in (4, 8, 16):
            metrics[f"rk4_{count}"] = float(np.linalg.norm(rk4(op, y, p, count) - a[:, -1]))
    else:
        discharge = coordinate * a[0] * a[1]
        metrics["water_flux_drift"] = float(np.ptp(discharge))
    return metrics, a[:, -1]


def failure(index, stage, exc):
    return dict(index=int(index), stage=stage, kind=type(exc).__name__, reason=str(exc))


def compare_meshes(op, rows, targets, indices):
    """Share only the start. Split a failed vectorized batch to identify the failing trials."""
    initial = rows[:, 4:8].T
    params = rows[:, :4].T[..., None, None]
    metrics = [dict(index=i) for i in indices]
    try:
        for n in LEVELS:
            mesh = Mesh(op, n)
            q = conserved(mesh.reconstruct(initial))
            q, report = mesh.advance(q, params, HORIZON)
            rms, field_error = grid_error(mesh, q, targets.T)
            for k, rec in enumerate(metrics):
                rec[f"rms_{n}"] = float(rms[k])
                rec["budget"] = max(rec.get("budget", 0.0), report["budget_max_abs"])
                rec["min_gap"] = min(rec.get("min_gap", 1.0), report["min_gap"])
                rec["component_error"] = field_error[:, k]
    except NUMERIC_ERRORS as exc:
        if len(indices) == 1:
            return [], [failure(indices[0], f"volume_{n}", exc)]
        half = len(indices) // 2
        left, fl = compare_meshes(op, rows[:half], targets[:half], indices[:half])
        right, fr = compare_meshes(op, rows[half:], targets[half:], indices[half:])
        return left + right, fl + fr
    return metrics, []


def growth_tests(op, rows, seed):
    """Break the group orbit with spatial noise. Test dependence and angular transport."""
    mesh = Mesh(op, 20, sectors=32)
    results = []
    for i, row in enumerate(rows):
        p, y = split(row)
        initial = mesh.reconstruct(y)
        rng = np.random.default_rng(seed + i)
        # A random zero-mean angular perturbation with no axisymmetric component.
        z = rng.normal(size=initial.shape)
        z -= z.mean(axis=-1, keepdims=True)
        z /= np.sqrt(np.mean(z * z))
        endpoints = []
        for eps in (0.0, 1e-5, 5e-6):
            q, _ = mesh.advance(conserved(initial + eps * z), p, HORIZON)
            endpoints.append(primitive(q))
        d1, d2 = [item - endpoints[0] for item in endpoints[1:]]
        # An independent time-step test isolates the integrator at fixed spatial resolution.
        q = conserved(initial + 1e-5 * z)
        finer = [primitive(mesh.advance(q, p, HORIZON, cfl=c)[0]) for c in (0.17, 0.085)]

        def norm(a):
            return float(np.sqrt(np.mean(a * a)))

        results.append(
            dict(
                pde_gain=norm(d1) / 1e-5,
                perturbation_ratio=norm(d1) / norm(d2),
                symmetry_break=norm(d1 - d1.mean(axis=-1, keepdims=True)),
                timestep_ratio=norm(endpoints[1] - finer[0]) / norm(finer[0] - finer[1]),
            )
        )
    return summarize(results)


def summarize(rows):
    return {key: stats([r[key] for r in rows]) for key in rows[0]} if rows else {}


def transverse_tests(op, rows, seed):
    """Check that a symmetry-invisible change of constitutive law is visible off the orbit."""
    horizon = HORIZON / 4
    levels = []
    for rings in (12, 24, 48):
        trials = [discriminate(op, *split(row), seed + i, rings, horizon) for i, row in enumerate(rows)]
        levels.append(dict(rings=rings, sectors=2 * rings, **summarize(trials)))
    return dict(
        pairs=len(rows), horizon=horizon, relative_bed_rms=AMPLITUDE, strength=STRENGTH, levels=levels
    )


def evolution(count=64, seed=SEED):
    from verify_kernel import fourier_certificate

    rows = design(count, seed)
    ops = (time_operator(), radial_operator())
    report = dict(
        seed=seed,
        draws=count,
        horizon=HORIZON,
        rings=LEVELS,
        rejected=[],
        linear_constant_state=fourier_certificate(),
    )
    targets, valid = [], []
    for op in ops:
        results = []
        for i, row in enumerate(rows):
            try:
                metrics, endpoint = ode_test(op, row, np.random.default_rng(seed + i + 1))
                results.append(metrics)
                if op.axis == "time":
                    targets.append(endpoint)
                    valid.append(i)
            except NUMERIC_ERRORS as exc:
                report["rejected"].append(failure(i, op.axis, exc))
        report[op.axis] = dict(
            certificate=op.certificate,
            orders=op.orders,
            accepted=len(results),
            diagnostics=summarize(results),
        )
    if not valid:
        raise OutsideChart("empty admissible time ensemble")
    volumes = []
    for start in range(0, len(valid), 8):
        group = valid[start : start + 8]
        metrics, rejected = compare_meshes(
            ops[0], rows[group], np.array(targets[start : start + 8]), group
        )
        report["rejected"].extend(rejected)
        volumes.extend(metrics)
    if not volumes:
        raise OutsideChart("empty admissible PDE ensemble")
    errors = np.array([[entry[f"rms_{n}"] for entry in volumes] for n in LEVELS])
    report["volume"] = dict(
        accepted=len(volumes),
        rms=[stats(e) for e in errors],
        observed_order=[stats(e) for e in np.log2(errors[:-1] / errors[1:])],
        strictly_decreasing=int((np.diff(errors, axis=0) < 0).all(axis=0).sum()),
        worst_per_component=np.max([m["component_error"] for m in volumes], axis=0).tolist(),
        budget_max_abs=max(m["budget"] for m in volumes),
        min_gap=min(m["min_gap"] for m in volumes),
    )
    report["broken_orbit"] = growth_tests(ops[0], rows[valid[:8]], seed)
    report["transverse"] = transverse_tests(ops[0], rows[valid[:8]], seed)
    return report
