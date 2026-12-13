"""Independent stencil test on the original Cartesian balances, in physical coordinates."""

import numpy as np

from .quotient import time_operator


def balance_residual(op, p, states, x, y, h):
    """Use independent space and time differences. The time spacing equals h here."""
    g, K, G, f = p

    def fields(a, b, section):
        theta = np.arctan2(b, a)
        depth, radial, angular, bed = op.lift(0, theta, np.log(np.hypot(a, b)), section[:, None])
        cs, sn = np.cos(theta), np.sin(theta)
        return np.stack((depth, cs * radial - sn * angular, sn * radial + cs * angular, bed))

    def flux(a, b):
        depth, u, v, _ = fields(a, b, states[:, 1])
        grad_b = np.stack(
            [
                (fields(a + dx, b + dy, states[:, 1])[3] - fields(a - dx, b - dy, states[:, 1])[3])
                / (2 * h)
                for dx, dy in ((h, 0), (0, h))
            ]
        )
        w = np.stack((u, v))
        return np.stack((depth * w, (u * u + v * v) * (K * w - G * grad_b)))

    dt = (fields(x, y, states[:, 2]) - fields(x, y, states[:, 0])) / (2 * h)
    div = np.zeros((2, len(x)))
    _, u, v, _ = fields(x, y, states[:, 1])
    momentum = dt[1:3] + f * np.stack((-v, u))
    for i, (dx, dy) in enumerate(((h, 0), (0, h))):
        a, b, c, d = x + dx, y + dy, x - dx, y - dy
        div += (flux(a, b)[:, i] - flux(c, d)[:, i]) / (2 * h)
        gradient = (fields(a, b, states[:, 1]) - fields(c, d, states[:, 1])) / (2 * h)
        momentum += (u, v)[i] * gradient[1:3]
        momentum[i] += g * (gradient[0] + gradient[3])
    return np.vstack((dt[0] + div[0], momentum, dt[3] + div[1]))


def check_cartesian(params, initial, rng):
    """Off-grid samples at one random interior time per draw, without boundary data."""
    op = time_operator()
    r, theta = np.exp(rng.uniform(-0.38, 0.38, 8)), rng.uniform(-np.pi, np.pi, 8)
    t = rng.uniform(0.03, 0.29)
    steps = 0.01 / 2 ** np.arange(3)
    times = np.r_[0, t - steps, t, t + steps[::-1]]
    trajectory = op.integrate(times, initial, params, rtol=1e-12)
    result = {}
    for i, h in enumerate(steps):
        states = trajectory[:, [1 + i, 4, 7 - i]]
        residual = balance_residual(op, params, states, r * np.cos(theta), r * np.sin(theta), h)
        result[f"cartesian_level_{i+1}"] = float(np.max(abs(residual)))
    return result
