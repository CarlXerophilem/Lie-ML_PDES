"""A constitutive ambiguity invisible to every rotation-invariant orbit."""

import numpy as np
import sympy as sp

from lie_reduce.jets import JetSpace
from .cloud import Cloud, lift, sites

STRENGTH = 0.125
AMPLITUDE = 0.005
PAIR = np.array([0.0, STRENGTH])


def ambiguity():
    """Check a flux perturbation on free jets, then on the rotation invariant surface."""
    x, y, h, bed = sp.symbols("x y h B", real=True)
    j = JetSpace((x, y), (h, bed), 2)
    hx, hy = (j.D(h, i) for i in (0, 1))
    bx, by = (j.D(bed, i) for i in (0, 1))
    turn = sp.Matrix([[0, -1], [1, 0]])
    p = sp.Matrix([bx, by])
    extra = h * turn * p
    defect = sp.expand(sum(j.D(extra[i], i) for i in (0, 1)))
    if defect == 0 or defect != hy * bx - hx * by:
        raise ArithmeticError("expected a distinct bed balance on free jets")
    rot_h, rot_b = x * hy - y * hx, x * by - y * bx
    for z, dh, db in ((x, hx, bx), (y, hy, by)):
        if sp.expand(z * defect - rot_h * db + rot_b * dh):
            raise ArithmeticError("failed to vanish on the rotation orbit")
    c, s, scale = sp.symbols("c s scale")
    R = c * sp.eye(2) + s * turn
    if (scale**2 * h * turn * (scale * R * p) - scale**3 * R * extra).expand() != sp.zeros(2, 1):
        raise ArithmeticError("flux fails covariance or homogeneity")
    if (p.T * extra)[0].expand() != 0:
        raise ArithmeticError("the extra flux is not skew")
    return dict(
        distinct_balances=True,
        same_rotation_quotient=True,
        rotation_covariant=True,
        weight=3,
        zero_quadratic_form=True,
    )


def wave(points, seed, width):
    """One random smooth perturbation shared across refinements, periodic in both coordinates."""
    modes = np.array([[0, 1], [0, 2], [0, 3], [1, -1], [1, 2], [2, 1]])
    args = points * [2 * np.pi / width, 1] @ modes.T
    a, b = np.random.default_rng(seed).normal(size=(2, len(modes)))
    return (np.cos(args) @ a + np.sin(args) @ b) / np.sqrt((a @ a + b @ b) / 2)


def disturb_bed(state, cloud, seed):
    state[3] += AMPLITUDE * state[0] * wave(cloud.points, seed, cloud.width)


def bed_change(cloud, q):
    """Physical bed difference at the original sites for the two constitutive laws."""
    return (q[3, :, 1] - q[3, :, 0]) * cloud.r**2


def contrast(cloud, q):
    change = bed_change(cloud, q)
    return float(np.sqrt(np.average(change**2, weights=cloud.r**2)))


def discriminate(op, params, initial, seed, count, horizon):
    cloud = Cloud(sites(count, [seed, count, 93]))
    state = lift(op, cloud, initial)
    scores = {}
    for name in ("invariant", "perturbed"):
        if name == "perturbed":
            disturb_bed(state, cloud, seed)
        q = cloud.pack(np.stack([state, state], axis=-1))
        end, report = cloud.evolve(q, params, horizon, chi=PAIR)
        scores[name] = contrast(cloud, end)
        scores["min_gap"] = min(scores.get("min_gap", 1.0), report["min_gap"])
        scores["balance"] = max(scores.get("balance", 0.0), float(np.max(abs(report["balance"]))))
    scores["leakage_ratio"] = scores["invariant"] / scores["perturbed"]
    return scores
