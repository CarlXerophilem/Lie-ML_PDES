"""Transient HTML5 payloads. Only the raw observations and symbolic operators can be reused."""

from base64 import b64encode
from functools import lru_cache
import time

import numpy as np

from .cloud import Cloud, Sensors, discrepancy, lift, sites
from .experiments import HORIZON, design, probes, split
from .measurements import fishway, flume, measured_bins, surveys
from .observations import bin_operator, fish_report, kinect_report, qm_report, spatial_scores
from .quotient import check_wet, radial_operator, time_operator
from .transverse import PAIR, STRENGTH, bed_change, contrast, disturb_bed

FRAMES = 120


def packet(*arrays):
    """Binary float32 for the canvas only. Error checks use the original float64 arrays."""
    data = np.concatenate([np.ravel(x) for x in arrays]).astype("<f4")
    if not np.isfinite(data).all():
        raise ArithmeticError("nonfinite display samples")
    return b64encode(data).decode("ascii")


def integer(data, key, hi):
    value = data[key]
    if type(value) is not int or not 0 <= value <= hi:
        raise ValueError(f"invalid {key}")
    return value


def draw(data, axis):
    return split(design(1, integer(data, "seed", 2**32 - 1))[0], axis)


def frames(data):
    """A generator owns the solution for just one response. Disconnection drops its state."""
    p, y = draw(data, "time")
    n = integer(data, "n", 4096)
    start = integer(data, "step", FRAMES)
    speed = data["speed"]
    if type(speed) not in (int, float) or n not in (256, 1024, 2048, 4096) or speed not in (0.5, 1, 2):
        raise ValueError("invalid point count or speed")
    op = time_operator()
    paired = data.get("transverse") is True
    cloud = Cloud(sites(n, [data["seed"], n, 93]))
    sensors = Sensors(cloud, probes(data["seed"]))
    initial = lift(op, cloud, y)
    if data.get("disturb") is True:
        disturb_bed(initial, cloud, data["seed"])
    q = cloud.pack(np.stack([initial, initial], axis=-1) if paired else initial)
    gap = check_wet(initial, p[0])
    t = ledger = 0.0
    steps = 0
    end = FRAMES if data.get("play") is True else start
    try:
        # Seeking replays the exact same substeps without retaining or displaying skipped states.
        for frame in range(end + 1):
            before = time.monotonic()
            target = HORIZON * frame / FRAMES
            if target > t:
                q, checks = cloud.evolve(q, p, target - t, chi=PAIR if paired else 0.0)
                y = op.integrate([t, target], y, p)[:, -1]
                t = target
                steps += checks["steps"]
                gap = min(gap, checks["min_gap"], check_wet(y, p[0]))
                ledger = ledger + checks["balance"]
            if frame < start:
                continue
            selected = q[:, :, 1] if paired else q
            unseen, _ = discrepancy(sensors, sensors.sample(selected), lift(op, sensors, y))
            displayed = cloud.unpack(selected)
            reference = lift(op, cloud, y)
            rms, peaks = discrepancy(cloud, displayed, reference)
            change = (bed_change(cloud, q),) if paired else ()
            yield dict(
                step=frame,
                time=t,
                n=n,
                steps=steps,
                gap=gap,
                balance=float(np.max(abs(ledger))),
                rms=float(rms),
                probes=sensors.n,
                unseen_rms=float(unseen),
                peak=float(peaks.max()),
                params=p.tolist(),
                width=cloud.width,
                bed_contrast=contrast(cloud, q) if paired else None,
                strength=STRENGTH if paired else 0.0,
                fields=packet(cloud.s, cloud.angle, displayed, reference, *change),
            )
            delay = 0.065 / speed - (time.monotonic() - before)
            if frame < end and delay > 0:
                time.sleep(delay)
    finally:
        q.fill(0)
        initial.fill(0)
        y.fill(0)


def radial(data):
    p, y = draw(data, "radius")
    op = radial_operator()
    r = np.linspace(1, 1.04, 161)
    a = op.integrate(r, y, p)
    b = op.integrate(r, y, p, method="Radau")
    return dict(
        n=len(r),
        exponent=float(p[4]),
        start=float(r[0]),
        stop=float(r[-1]),
        gap=check_wet(a, p[0]),
        drift=float(np.ptp(r * a[0] * a[1])),
        discrepancy=float(np.max(abs(a - b))),
        min_singular=float(
            min(
                np.linalg.svd(op.system(z, u, p)[0], compute_uv=False)[-1]
                for z, u in zip(r, a.T, strict=True)
            )
        ),
        fields=packet(a[:4], b[:4]),
    )


@lru_cache(maxsize=6)
def measurements(source, offline):
    return {"outlet": flume, "bed": surveys, "fish": fishway}[source](offline)


def measured(data, offline):
    source = data["source"]
    raw = measurements(source, offline)
    if source == "outlet":
        bins = measured_bins(raw[1])
        observed, estimated = bin_operator(bins, trace=True)
        return dict(
            report=qm_report(raw),
            labels=[r.key for r, _, _ in bins],
            fields=packet(observed, estimated),
        )
    if source == "bed":
        index = integer(data, "index", len(raw) - 1)
        x, observed, estimated = kinect_report(raw, live_index=index)
        labels = [f"{b['case']} / {b['event_from']} → {b['event_from']+1}" for b in raw]
        report = kinect_report(raw)
    else:
        index = integer(data, "index", 1)
        labels = ["Depth", "Velocity"]
        x, observed, estimated = spatial_scores(*raw[labels[index]], live=True)
        report = fish_report(raw)
    return dict(report=report, labels=labels, count=len(x), fields=packet(x, observed, estimated))
