"""Scattered Cartesian flux differentiation on a dilation-periodic annular tile.

Each column of a batch has its own free state at every site. No faces, cells,
orbit profiles or quotient derivatives enter the evolution operator.
"""

import numpy as np
from scipy.sparse import csr_matrix, eye
from scipy.spatial import cKDTree

from .domain import OutsideChart, check_wet

WIDTH = 0.9
NEIGHBORS = 24


def sites(count, seed, width=WIDTH):
    """Sequential inhibition of uniform random proposals in the periodic log chart."""
    if count < 128 or not 0.5 <= width <= 2:
        raise ValueError("need at least 128 sites and a regular tile width")
    box = np.array([width, 2 * np.pi])
    spacing = np.sqrt(np.prod(box) / count)
    trial = np.random.default_rng(seed).random((5 * count, 2)) * box
    pairs = cKDTree(trial, boxsize=box).query_pairs(0.60 * spacing, output_type="ndarray")
    # Only an earlier accepted proposal may remove a later one.
    mask = csr_matrix((np.ones(len(pairs), bool), tuple(pairs.T)), shape=(len(trial),) * 2)
    blocked = np.zeros(len(trial), bool)
    keep = []
    for i in range(len(trial)):
        if not blocked[i]:
            keep.append(i)
            if len(keep) == count:
                return trial[keep] - (width / 2, 0)
            blocked[mask.indices[mask.indptr[i] : mask.indptr[i + 1]]] = True
    raise OutsideChart("could not separate the requested cloud")


def neighbors(points, query, width, k=NEIGHBORS):
    """Nearest periodic images, with no reconstruction through a rectangular grid."""
    box = np.array([width, 2 * np.pi])
    tree = cKDTree(points % box, boxsize=box)
    distances, ids = tree.query(query % box, k=k + 1)
    if np.any(distances[:, -1] - distances[:, -2] <= 1e-12):
        raise OutsideChart("ambiguous cutoff in nearest-site search")
    distances, ids = distances[:, :k], ids[:, :k]
    delta = points[ids] - query[:, None, :]
    delta -= np.rint(delta / box) * box
    if np.any(box / 2 - abs(delta) <= 1e-12):
        raise OutsideChart("ambiguous periodic image")
    return ids, distances, delta[..., 0], delta[..., 1]


def stencils(points, query, width):
    """Fit a local Cartesian cubic in a frame centered at each query, with unit radius."""
    ids, distances, ds, da = neighbors(points, query, width)
    length = distances[:, -1:]
    if np.any(length <= 0) or np.any(distances[:, 1] < 1e-10):
        raise OutsideChart("coincident sites in local stencil")
    x = (np.exp(ds) * np.cos(da) - 1) / length
    y = np.exp(ds) * np.sin(da) / length
    basis = np.stack(
        (np.ones_like(x), x, y, x * x, x * y, y * y, x**3, x * x * y, x * y * y, y**3), axis=-1
    )
    w = np.exp(-2 * (distances / length) ** 2)
    u, singular, vh = np.linalg.svd(basis * w[..., None], full_matrices=False)
    if np.any(singular[:, -1] <= 0):
        raise OutsideChart('rank-deficient cubic point stencil')
    condition = float(np.max(singular[:, 0] / singular[:, -1]))
    if not np.isfinite(condition) or condition > 1e4:
        raise OutsideChart("ill-conditioned cubic point stencil")
    fit = (vh[:, :, :3].swapaxes(1, 2) / singular[:, None, :]) @ u.swapaxes(1, 2)
    fit *= w[:, None, :]
    defect = float(np.max(np.abs(fit @ basis - np.eye(3, 10))))
    if defect > 1e-10:
        raise OutsideChart("lost polynomial reproduction")
    fit[:, 1:] /= length[:, None, :]
    return ids, ds, fit, condition, defect


def matrix(ids, weights, n):
    indptr = np.arange(0, ids.size + 1, ids.shape[1])
    return csr_matrix((weights.ravel(), ids.ravel(), indptr), shape=(len(ids), n))


class Locations:
    """Physical locations in a log-radius chart, with polar to Cartesian conversions."""

    def __init__(self, points):
        points = np.array(points, dtype=float, copy=True)
        points.flags.writeable = False
        if points.ndim != 2 or points.shape[1] != 2 or len(points) < 1 or not np.isfinite(points).all():
            raise ValueError("expected a finite log-radius and angle at each site")
        self.points, self.n = points, len(points)
        self.s, self.angle = points.T
        self.r = np.exp(self.s)
        self.cs, self.sn = np.cos(self.angle), np.sin(self.angle)
        if np.any(self.r <= 0) or not np.isfinite(self.r).all():
            raise OutsideChart("unrepresentable cloud radius")

    def pack(self, state):
        """Physical polar primitives to normalized Cartesian conserved variables."""
        h, v, w, b = state
        r, c, s = (a.reshape((self.n,) + (1,) * (h.ndim - 1)) for a in (self.r, self.cs, self.sn))
        mass = h / r**2
        return np.stack((mass, mass * (v * c - w * s) / r, mass * (w * c + v * s) / r, b / r**2))

    def unpack(self, q):
        h, x, y, b = q
        r, c, s = (a.reshape((self.n,) + (1,) * (h.ndim - 1)) for a in (self.r, self.cs, self.sn))
        return np.stack((h * r**2, r * (x * c + y * s) / h, r * (y * c - x * s) / h, b * r**2))


class Sensors(Locations):
    """Observation stencils on sites excluded from the PDE degrees of freedom."""

    def __init__(self, cloud, points):
        super().__init__(points)
        ids, ds, fit, self.condition, self.moment_error = stencils(
            cloud.points, self.points, cloud.width
        )
        self.A2, self.A3 = (matrix(ids, fit[:, 0] * np.exp(k * ds), cloud.n) for k in (2, 3))

        self.radial = matrix(ids, fit[:, 1] * np.exp(2 * ds), cloud.n)

    def bed_slope(self, q):
        """Physical radial derivative of a weight-two bed, from the local cubic."""
        slope = self.radial @ q[3]
        return self.r.reshape((self.n,) + (1,) * (slope.ndim - 1)) * slope

    def sample(self, q):
        h, x, y, b = q
        out = np.stack((self.A2 @ h, self.A3 @ x, self.A3 @ y, self.A2 @ b))
        if not np.isfinite(out).all() or np.any(out[0] <= 0):
            raise OutsideChart("invalid observation reconstruction")
        return self.unpack(out)


def fluxes(h, mx, my, u, v, bx, by, speed2, params, chi, bed_flux=None):
    """Physical Cartesian flux rows and sources. Also evaluated on free symbolic jets."""
    g, K, G, f = params
    if bed_flux is None:
        fx = speed2 * (K * u - G * bx) - chi * h * by
        fy = speed2 * (K * v - G * by) + chi * h * bx
    else:
        fx, fy = bed_flux
    pressure = g * h * h / 2
    cross = mx * v
    return (
        (mx, my, 0),
        (mx * u + pressure, cross, -g * h * bx + f * my),
        (cross, my * v + pressure, -g * h * by - f * mx),
        (fx, fy, 0),
    )


class Cloud(Locations):
    """Normalized Cartesian mass, momenta and bed at free sites."""

    def __init__(self, points, width=WIDTH):
        super().__init__(points)
        if self.n < NEIGHBORS or not 0.5 <= width <= 2:
            raise ValueError("invalid cloud geometry")
        self.width = width
        self.length = np.sqrt(2 * np.pi * width / self.n)
        ids, ds, fit, self.condition, self.moment_error = stencils(self.points, self.points, width)
        avg, radial, angular = fit.transpose(1, 0, 2)
        dx = self.cs[:, None] * radial - self.sn[:, None] * angular
        dy = self.sn[:, None] * radial + self.cs[:, None] * angular

        # Each homogeneous physical quantity is transported to the query frame.
        def derivative(weight):
            scale = np.exp(weight * ds)
            return matrix(ids, dx * scale, self.n), matrix(ids, dy * scale, self.n)

        self.dx2, self.dy2 = derivative(2)
        self.dx3, self.dy3 = derivative(3)
        self.dx4, self.dy4 = derivative(4)
        # Dampen only the part left unresolved by the local fit.
        self.R2, self.R3 = (
            eye(self.n, format='csr') - matrix(ids, avg * np.exp(k * ds), self.n) for k in (2, 3)
        )
        self.T2, self.T3 = self.R2.T, self.R3.T

    def chart(self, q, g):
        """Guard physical depth and speed, including for the end of an accepted step."""
        h, mx, my, bed = q
        if np.any(h <= 0):
            raise OutsideChart("dry cloud site")
        u, v = mx / h, my / h
        r = self.r.reshape((self.n,) + (1,) * (h.ndim - 1))
        gap = check_wet((h * r * r, u * r, v * r, bed * r * r), g)
        return u, v, gap

    def rate(self, q, params, chi=0.0, *, closure=None):
        """Flux form of the unreduced Cartesian PDE, evaluated at every site."""
        g, K, G, _ = params
        h, mx, my, bed = q
        u, v, gap = self.chart(q, g)
        bx, by = self.dx2 @ bed, self.dy2 @ bed
        speed2 = u * u + v * v
        bed_flux = None
        if closure is not None:
            # Normalized sites require rotation covariance and weight three.
            if np.any(chi) or not getattr(closure, "scale_periodic", False):
                raise OutsideChart("incompatible learned flux on dilation tile")
            fx, fy, adv, diff = closure.cloud_terms(h, u, v, bx, by, g)
            if not all(np.isfinite(z).all() for z in (fx, fy, adv, diff)):
                raise OutsideChart("invalid learned flux or Jacobian")
            bed_flux = fx, fy
        terms = fluxes(h, mx, my, u, v, bx, by, speed2, params, chi, bed_flux)
        dx3, dx4 = (self.dx3, self.dy3), (self.dx4, self.dy4)
        rhs = np.stack(
            [
                -(dx @ x) - dy @ y + source
                for (dx, dy), (x, y, source) in zip((dx3, dx4, dx4, dx3), terms, strict=True)
            ]
        )
        fx, fy, _ = terms[3]
        if closure is None:
            adv = np.sqrt(speed2) + np.sqrt(g * (h + 3 * K * speed2))
            diff = G * speed2
        frequency = np.max((adv + 4 * diff / self.length) / self.length, axis=0)
        for k, R, T in (
            (0, self.R2, self.T2),
            (1, self.R3, self.T3),
            (2, self.R3, self.T3),
            (3, self.R2, self.T2),
        ):
            rhs[k] -= 0.6 * frequency * (T @ (R @ q[k]))
        # A spatial mean on the normalized periodic chart gives a separate balance test.
        c, s = (a.reshape((self.n,) + (1,) * (h.ndim - 1)) for a in (self.cs, self.sn))
        inflow = -4 * np.stack(((mx * c + my * s).mean(axis=0), (fx * c + fy * s).mean(axis=0)))
        return rhs, inflow, gap, frequency

    def evolve(self, q, params, duration, *, chi=0.0, cfl=0.35, closure=None):
        if not 0 < cfl <= 0.45 or not np.isfinite(duration) or duration <= 0:
            raise ValueError("invalid time or Courant factor")
        params = np.asarray(params, dtype=float)
        if closure is not None:
            if params.shape != (2,) or not np.isfinite(params).all() or params[0] <= 0 or params[1] < 0:
                raise OutsideChart("learned closure requires only gravity and rotation")
            params = (params[0], None, None, params[1])
        elif params.shape != (4,):
            raise ValueError("four common physical coefficients required")
        g, _, _, f = params
        if closure is None and (not np.isfinite(params).all() or np.min(params[:3]) <= 0 or f < 0):
            raise OutsideChart("invalid physical coefficients")
        if q.shape[:2] != (4, self.n) or q.ndim not in (2, 3) or not np.isfinite(chi).all():
            raise ValueError("invalid cloud state or flux control")
        if np.ndim(chi) and np.shape(chi) != q.shape[2:]:
            raise ValueError('one transverse coefficient per run required')
        rate_args = {} if closure is None else {"closure": closure}
        elapsed = 0.0
        gap = 1.0
        steps = 0
        ledger = 0.0
        start = q[[0, 3]].mean(axis=1)
        while np.any(elapsed < duration):
            a, fa, ga, limit = self.rate(q, params, chi, **rate_args)
            dt = np.minimum(duration - elapsed, cfl / limit)
            if np.max(dt) <= 0 or not np.isfinite(dt).all() or steps >= 20000:
                raise OutsideChart("cloud time-step budget exhausted")
            b, fb, gb, _ = self.rate(q + dt * a, params, chi, **rate_args)
            c, fc, gc, _ = self.rate(q + 0.25 * dt * (a + b), params, chi, **rate_args)
            q = q + (dt / 6) * (a + b + 4 * c)
            ledger = ledger + (dt / 6) * (fa + fb + 4 * fc)
            gap = min(gap, ga, gb, gc)
            steps += 1
            elapsed += dt
        gap = min(gap, self.chart(q, g)[2])
        residual = q[[0, 3]].mean(axis=1) - start - ledger
        return q, dict(steps=steps, min_gap=gap, balance=residual)


def lift(op, cloud, section):
    """Orbit data at the actual point locations. Never used in Cloud.evolve."""
    site_shape = (cloud.n,) + (1,) * (section.ndim - 1)
    return op.lift(
        0, cloud.angle.reshape(site_shape), cloud.s.reshape(site_shape), np.expand_dims(section, 1)
    )


def discrepancy(cloud, first, second):
    diff = first - second
    weights = cloud.r**2 / np.sum(cloud.r**2)
    rms = np.sqrt(weights @ np.mean(diff**2, axis=0))
    return rms, np.max(np.abs(diff), axis=1)
