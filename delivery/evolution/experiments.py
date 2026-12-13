"""Reproducible Cauchy tests. Reports contain diagnostics only."""

import numpy as np
from scipy.stats import qmc

from lie_reduce.validation import NUMERIC_ERRORS, finite
from .cloud import Cloud, Sensors, NEIGHBORS, WIDTH, discrepancy, lift, sites
from .cartesian import check_cartesian
from .transverse import AMPLITUDE, STRENGTH, discriminate, disturb_bed, wave
from .quotient import OutsideChart, check_wet, radial_operator, time_operator

SEED = 1308225
HORIZON = 0.32
LEVELS = (256, 1024, 4096)
PROBES = 64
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


def summarize(rows):
    return {key: stats([r[key] for r in rows]) for key in rows[0]} if rows else {}


def probes(seed):
    """Fix unseen locations per trial so all refinement levels use the same test set."""
    return np.random.default_rng([seed, 122]).uniform(
        [-WIDTH / 2, 0.0], [WIDTH / 2, 2 * np.pi], size=(PROBES, 2)
    )


def compare_clouds(op, row, target, seed):
    p, y = split(row)
    query = probes(seed)
    report = []
    for n in LEVELS:
        cloud = Cloud(sites(n, [seed, n, 29]))
        sensor = Sensors(cloud, query)
        start = lift(op, cloud, y)
        q, checks = cloud.evolve(cloud.pack(start), p, HORIZON)
        # Neither the end section nor test-site values are used to evolve q.
        test, reference = sensor.sample(q), lift(op, sensor, target)
        rms, peak = discrepancy(sensor, test, reference)
        node_rms, _ = discrepancy(cloud, cloud.unpack(q), lift(op, cloud, target))
        report.append(
            dict(
                rms=float(rms),
                node_rms=float(node_rms),
                peak=float(peak.max()),
                min_gap=min(checks["min_gap"], check_wet(test, p[0])),
                balance=float(np.max(np.abs(checks["balance"]))),
                moment=max(cloud.moment_error, sensor.moment_error),
                condition=max(cloud.condition, sensor.condition),
                steps=checks["steps"],
            )
        )
    return report


def equivariance(op, cloud, state, p, seed):
    """Move the actual off-orbit state, rebuild the stencils and evolve again."""
    rng = np.random.default_rng(seed)
    angle = rng.uniform(0.6, 2.8)
    displacement = rng.uniform(0.15, 0.5)
    shuffle = rng.permutation(cloud.n)
    q = cloud.pack(state)
    baseline, _ = cloud.evolve(q, p, 0.08, chi=STRENGTH)
    result = {}
    for label, move in (
        ("rotation", (0.0, angle)),
        ("dilation", (displacement, 0.0)),
        ("permutation", (0.0, 0.0)),
        ("combined", (displacement, angle)),
    ):
        dr, da = move
        order = shuffle if label in ("permutation", "combined") else np.arange(cloud.n)
        moved = Cloud(cloud.points[order] + move, cloud.width)
        start = op.lift(0, da, dr, state[:, order])
        expected = op.lift(0, da, dr, cloud.unpack(baseline)[:, order])
        got, _ = moved.evolve(moved.pack(start), p, 0.08, chi=STRENGTH)
        result[label] = float(np.max(np.abs(moved.unpack(got) - expected)))
        if label == "combined":
            # Omit vector rotation on both paths so the control agrees at time zero.
            def unrotate(data, da=da):
                wrong = data.copy()
                x, y = data[1:3]
                wrong[1:3] = [x * np.cos(da) + y * np.sin(da), y * np.cos(da) - x * np.sin(da)]
                return wrong

            bad, _ = moved.evolve(moved.pack(unrotate(start)), p, 0.08, chi=STRENGTH)
            result["missing_velocity_action"] = float(
                np.max(abs(moved.unpack(bad) - unrotate(expected)))
            )
    return result


def off_orbit(op, row, seed):
    """No ODE reference exists for these data. Test self-refinement on unseen sites."""
    p, y = split(row)
    readings = []
    for n in LEVELS:
        cloud = Cloud(sites(n, [seed, n, 45]))
        sensor = Sensors(cloud, probes(seed))
        state = lift(op, cloud, y)
        disturb_bed(state, cloud, seed)
        q = cloud.pack(state)
        end, _ = cloud.evolve(q, p, HORIZON)
        readings.append(sensor.sample(end))
        if n != LEVELS[1]:
            continue
        action = equivariance(op, cloud, state, p, seed)

        def norm(a):
            return float(np.sqrt(np.mean(a * a)))

        def propagate(data, cfl=0.35, cloud=cloud):
            return cloud.unpack(cloud.evolve(data, p, HORIZON, cfl=cfl)[0])

        finer = [propagate(q, c) for c in (0.175, 0.0875)]
        ratio = norm(cloud.unpack(end) - finer[0]) / norm(finer[0] - finer[1])
        z = np.stack([wave(cloud.points, seed + i + 1, cloud.width) for i in range(4)])
        z /= norm(z)
        base = cloud.unpack(end)
        d1, d2 = [propagate(cloud.pack(state + eps * z)) - base for eps in (1e-5, 5e-6)]
        result = dict(
            pde_gain=norm(d1) / 1e-5,
            perturbation_ratio=norm(d1) / norm(d2),
            timestep_ratio=ratio,
            **action,
        )
    coarse, fine = [
        discrepancy(sensor, a, b)[0] for a, b in zip(readings[:-1], readings[1:], strict=True)
    ]
    result.update(coarse_difference=coarse, fine_difference=fine, refinement_ratio=coarse / fine)
    return result


def run_design(test, count, seed, workers):
    """Send only random inputs to a worker. Collect just diagnostics, in draw order."""
    jobs = [(i, row, seed + i) for i, row in enumerate(design(count, seed))]
    if workers == 1:
        return list(map(test, jobs))
    from concurrent.futures import ProcessPoolExecutor

    with ProcessPoolExecutor(max_workers=min(count, workers)) as pool:
        return list(pool.map(test, jobs))


def forward_draw(job):
    i, row, seed = job
    rejected = []
    result = {"rejected": rejected}
    for op in (time_operator(), radial_operator()):
        if i == 0:
            result[op.axis + "_chart"] = dict(certificate=op.certificate, orders=op.orders)
        try:
            metrics, endpoint = ode_test(op, row, np.random.default_rng(seed + 1))
            result[op.axis] = metrics
        except NUMERIC_ERRORS as exc:
            rejected.append(failure(i, op.axis, exc))
            continue
        if op.axis == "time":
            try:
                result["cloud"] = compare_clouds(op, row, endpoint, seed)
            except NUMERIC_ERRORS as exc:
                rejected.append(failure(i, "cloud", exc))
    if i < 8:
        op = time_operator()
        try:
            result["off_orbit"] = off_orbit(op, row, seed)
        except NUMERIC_ERRORS as exc:
            rejected.append(failure(i, "off_orbit", exc))
        for n in LEVELS:
            try:
                result[n] = discriminate(op, *split(row), seed, n, HORIZON / 4)
            except NUMERIC_ERRORS as exc:
                rejected.append(failure(i, f"transverse_{n}", exc))
    return result


def evolution(count=64, seed=SEED, workers=1):
    from verify_kernel import fourier_certificate

    outcomes = run_design(forward_draw, count, seed, workers)

    def selected(key):
        return [r[key] for r in outcomes if key in r]

    report = dict(
        seed=seed,
        draws=count,
        horizon=HORIZON,
        sites=LEVELS,
        rejected=[event for r in outcomes for event in r["rejected"]],
        linear_constant_state=fourier_certificate(),
    )
    for axis in ("time", "radius"):
        results = selected(axis)
        report[axis] = dict(
            **outcomes[0][axis + "_chart"], accepted=len(results), diagnostics=summarize(results)
        )
    comparisons = selected("cloud")
    if not comparisons:
        raise OutsideChart("empty admissible PDE ensemble")
    levels = [summarize(list(values)) for values in zip(*comparisons, strict=True)]
    errors = np.array([[v["rms"] for v in group] for group in comparisons])
    report["cloud"] = dict(
        accepted=len(comparisons),
        probes=PROBES,
        neighbors=NEIGHBORS,
        levels=levels,
        observed_order=[stats(r) for r in np.log2(errors[:, :-1] / errors[:, 1:]).T],
        strictly_decreasing=int((np.diff(errors, axis=1) < 0).all(axis=1).sum()),
    )
    report["off_orbit"] = summarize(selected("off_orbit"))
    pairs = [dict(sites=n, **summarize(selected(n))) for n in LEVELS]
    report["transverse"] = dict(
        pairs=min(count, 8),
        horizon=HORIZON / 4,
        relative_bed_rms=AMPLITUDE,
        strength=STRENGTH,
        levels=pairs,
    )
    return report
