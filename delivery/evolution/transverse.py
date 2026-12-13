"""A constitutive ambiguity invisible to every rotation-invariant orbit."""

import numpy as np
import sympy as sp

from lie_reduce.jets import JetSpace
from .balance import Mesh, conserved

STRENGTH = 0.125
AMPLITUDE = 0.005
PAIR = np.array([0.0, STRENGTH])[:, None, None]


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


def disturb_bed(state, seed):
    """Inject an angular random band (modes 1 to 3) into the initial bed only."""
    n = state.shape[-1]
    rng = np.random.default_rng(seed)
    spectrum = np.zeros(4, dtype=complex)
    spectrum[1:] = rng.normal(size=3) + 1j * rng.normal(size=3)
    # Evaluate the same phases at sector centres on every grid.
    wave = np.fft.irfft(spectrum * np.exp(1j * np.arange(4) * np.pi / n), n=n)
    state[3] += AMPLITUDE * state[0] * wave / np.sqrt(np.mean(wave**2))


def contrast(q, mesh):
    """Area-weighted bed difference between paired PDEs, under identical stepping."""
    diff = q[3, 1] - q[3, 0]
    return float(np.sqrt(np.sum(mesh.area * diff**2) / (mesh.sectors * mesh.area.sum())))


def discriminate(op, params, initial, seed, rings, horizon):
    mesh = Mesh(op, rings, 2 * rings, transverse=PAIR)
    state = mesh.reconstruct(initial)
    scores = {}
    for name in ("invariant", "perturbed"):
        if name == "perturbed":
            disturb_bed(state, seed)
        q = conserved(np.stack([state, state], axis=1))
        end, report = mesh.advance(q, params, horizon)
        scores[name] = contrast(end, mesh)
        scores["min_gap"] = min(scores.get("min_gap", 1.0), report["min_gap"])
        scores["budget"] = max(scores.get("budget", 0.0), report["budget_max_abs"])
    return scores
