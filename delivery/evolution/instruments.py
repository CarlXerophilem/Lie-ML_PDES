"""Matched observation operators for independent, dimensionless Cauchy runs.

These ideal instruments have no fitted flume geometry, density conversion,
velocity profile or experimental clock. Real holdouts live in observations.py.
"""

import numpy as np

from .cloud import Locations, lift
from .experiments import PROBES, probes, split
from .quotient import check_wet


def locations(seed):
    """One inverse gauge, independent spatial samples, and a unit-radius transect."""
    angles = np.random.default_rng([seed, 827]).uniform(0, 2 * np.pi, PROBES)
    return np.vstack(([0.0, 0.0], probes(seed), np.column_stack((np.zeros(PROBES), angles))))


def channels(state, slope, params, times):
    """Same readout on both paths, with no information from fitted parameters."""
    g, K, G, _ = params
    check_wet(state, g)
    h, v, w, b = state[:, 1 : PROBES + 1, :]
    depth, normal, tangent, _ = state[:, PROBES + 1 :, :]
    water = depth * normal
    sediment = (normal**2 + tangent**2) * (K * normal - G * slope[PROBES + 1 :])
    # Equal-angle Monte Carlo on the unit circle, followed by a common time rule.
    rate = 2 * np.pi * sediment.mean(axis=0)
    delta = np.diff(times)
    if len(times) != 9 or not np.allclose(delta, delta[0]) or delta[0] <= 0:
        raise ValueError("four Simpson bins require nine equally spaced observations")
    bins = delta[0] / 3 * (rate[:-1:2] + 4 * rate[1::2] + rate[2::2])
    return dict(
        depth=h[:, -1],
        velocity=np.stack((v[:, -1], w[:, -1])),
        bed_increment=b[:, -1] - b[:, 0],
        water_discharge=2 * np.pi * water.mean(axis=0),
        sediment_bins=bins,
    )


def compare(op, row, times, seed, cloud_channels):
    """Integrate an independent section, then compare only projected channels."""
    params, initial = split(row)
    section = op.integrate(times, initial, params)
    sensors = Locations(locations(seed))
    values = lift(op, sensors, section)
    # Differentiate the point action numerically at each physical location.
    eps = 1e-5
    plus, minus = (op.lift(0, 0, np.log1p(sign * eps), values)[3] for sign in (1, -1))
    slope = (plus - minus) / (2 * eps * sensors.r[:, None])
    reference = channels(values, slope, params, times)
    return {
        key: float(np.sqrt(np.mean((reading - reference[key]) ** 2)))
        for key, reading in cloud_channels.items()
    }
