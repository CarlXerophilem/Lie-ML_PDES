"""Two-dimensional finite volumes in physical polar components on the punctured plane.

Arrays have shape (4, ..., rings, sectors). The middle axes allow many trials at once.
The angle is periodic. Adjacent log-radius tiles are related by the verified group
action, without an imposed trace or any access to an ODE time derivative.
"""

import numpy as np

from .quotient import OutsideChart, check_wet


def conserved(state):
    h, v, w, bed = state
    return np.stack((h, h * v, h * w, bed))


def primitive(q):
    h, hv, hw, bed = q
    if np.any(h <= 0):
        raise OutsideChart("dry finite volume")
    return np.stack((h, hv / h, hw / h, bed))


def slope(back, forward):
    """Monotonized central limiter on equal computational spacings."""
    centered = 0.5 * (back + forward)
    bound = 2 * np.minimum(np.abs(back), np.abs(forward))
    return np.where(back * forward > 0, np.clip(centered, -bound, bound), 0.0)


def flux(left, right, bed_gradient, params, normal):
    g, K, G, _ = params
    if np.minimum(left[0], right[0]).min() <= 0:
        raise OutsideChart("dry reconstructed face")

    def physical(y):
        h, v, w, bed = y
        speed2 = v * v + w * w
        un = y[normal]
        mass = h * un
        out = np.stack((mass, mass * v, mass * w, speed2 * (K * un - G * bed_gradient)))
        out[normal] += 0.5 * g * h * h
        return out, np.abs(un) + np.sqrt(g * h)

    fl, al = physical(left)
    fr, ar = physical(right)
    return 0.5 * (fl + fr - np.maximum(al, ar) * (conserved(right) - conserved(left)))


class Mesh:
    def __init__(self, operator, rings=24, sectors=None, width=0.9, *, transverse=None):
        if operator.axis != "time" or operator.orders != (1, 1, 1, 1):
            raise ValueError("expected the verified time chart")
        self.sectors = rings if sectors is None else sectors
        if min(rings, self.sectors) < 6 or not 0 < width <= 2:
            raise ValueError("need at least six cells per direction and a valid tile width")
        self.operator = operator
        self.transverse = transverse
        self.width = width
        self.ds = width / rings
        self.da = 2 * np.pi / self.sectors
        edges = np.linspace(-width / 2, width / 2, rings + 1)[:, None]
        self.s = edges[:-1] + self.ds / 2
        self.angle = (np.arange(self.sectors) + 0.5) * self.da
        self.r = np.exp(self.s)
        self.face = np.exp(edges)
        self.area = 0.5 * np.diff(self.face**2, axis=0) * self.da
        self.dr = np.diff(self.face, axis=0)
        self.inv_r_mean = self.dr * self.da / self.area
        self.center_dist = 2 * np.sinh(self.ds / 2) * self.face
        self.center_span = 2 * np.sinh(self.ds) * self.r

    def reconstruct(self, state):
        return self.operator.lift(0, self.angle, self.s, np.asarray(state)[..., None, None])

    def radial_faces(self, y, params):
        wrap = self.operator.lift
        extended = np.concatenate(
            (
                wrap(0, 0, -self.width, y[..., -2:, :]),
                y,
                wrap(0, 0, self.width, y[..., :2, :]),
            ),
            axis=-2,
        )
        d = np.diff(extended, axis=-2)
        half = 0.5 * slope(d[..., :-1, :], d[..., 1:, :])
        left = extended[..., 1:-2, :] + half[..., :-1, :]
        right = extended[..., 2:-1, :] - half[..., 1:, :]
        bed_gradient = d[3, ..., 1:-1, :] / self.center_dist
        face = flux(left, right, bed_gradient, params, 1)
        source = (extended[3, ..., 3:-1, :] - extended[3, ..., 1:-3, :]) / self.center_span
        return face * self.face * self.da, source

    def angular_faces(self, y, params):
        forward = np.roll(y, -1, axis=-1) - y
        back = np.roll(forward, 1, axis=-1)
        half = 0.5 * slope(back, forward)
        left = y + half
        right = np.roll(y - half, -1, axis=-1)
        gradient = forward[3] / (self.r * self.da)
        face = flux(left, right, gradient, params, 2)
        source = 0.5 * (forward[3] + back[3]) / (self.r * self.da)
        return face * self.dr, source

    def transverse_faces(self, y):
        """Face integrals of h times the rotated bed gradient. Mixed differences telescope."""
        wrap = self.operator.lift
        two = np.concatenate(
            (wrap(0, 0, -self.width, y[..., -1:, :]), y, wrap(0, 0, self.width, y[..., :1, :])), axis=-2
        )[[0, 3]]
        edge = (two[..., 1:, :] + two[..., :-1, :]) * 0.5
        height, bed = (edge + np.roll(edge, -1, axis=-1)) * 0.5
        last = np.roll(bed, 1, axis=-1)
        radial = -0.5 * (height + np.roll(height, 1, axis=-1)) * (bed - last)
        angular = 0.5 * (height[..., 1:, :] + height[..., :-1, :]) * np.diff(bed, axis=-2)
        return radial, angular

    def rate(self, q, params):
        """Return a conservative rate and the net radial influx of water and bed."""
        y = primitive(q)
        h, v, w, _ = y
        g, _, _, f = params
        gap = check_wet(y, g)
        radial, br = self.radial_faces(y, params)
        angular, ba = self.angular_faces(y, params)
        if self.transverse is not None:
            extra_r, extra_a = self.transverse_faces(y)
            radial[3] += self.transverse * extra_r
            angular[3] += self.transverse * extra_a
        dq = (np.roll(angular, 1, axis=-1) - angular - np.diff(radial, axis=-2)) / self.area
        dq[1] += h * ((w * w + 0.5 * g * h) * self.inv_r_mean - g * br + f * w)
        dq[2] -= h * (v * w * self.inv_r_mean + g * ba + f * v)
        net = (radial[..., 0, :] - radial[..., -1, :]).sum(axis=-1)
        return dq, net[[0, 3]], gap

    def advance(self, q, params, duration, cfl=0.34):
        """SSPRK3 with an advective plus diffusive step restriction and integral budget."""
        if not 0 < cfl <= 0.45 or duration <= 0:
            raise ValueError("invalid duration or Courant factor")
        g, K, G, f = params
        if np.any(f < 0):
            raise OutsideChart("require nonnegative rotation")
        if min(np.min(v) for v in (g, K, G)) <= 0:
            raise OutsideChart("nonpositive physical coefficient")
        elapsed = 0.0
        steps, defect, minimum = 0, 0.0, 1.0
        while elapsed < duration:
            h, v, w, _ = primitive(q)
            speed2 = v * v + w * w
            wave = np.sqrt(g * (h + 3 * K * speed2))
            freq = ((np.abs(v) + wave) / self.ds + (np.abs(w) + wave) / self.da) / self.r
            freq += 2 * G * speed2 * (self.ds**-2 + self.da**-2) / (self.r**2)
            if self.transverse is not None:
                # Use the same conservative step restriction for both members of each pair.
                freq = freq + 2 * np.abs(self.transverse) * h / (self.ds * self.da * self.r**2)
            dt = min(duration - elapsed, cfl / float(np.max(freq)))
            if not dt > 0 or steps >= 20000:
                raise OutsideChart("finite-volume step budget exhausted")
            a, fa, ga = self.rate(q, params)
            y1 = q + dt * a
            b, fb, gb = self.rate(y1, params)
            y2 = q + 0.25 * dt * (a + b)
            c, fc, gc = self.rate(y2, params)
            new = q + (dt / 6) * (a + b + 4 * c)
            change = ((new[[0, 3]] - q[[0, 3]]) * self.area).sum(axis=(-2, -1))
            predicted = (dt / 6) * (fa + fb + 4 * fc)
            defect = max(defect, float(np.max(np.abs(change - predicted))))
            minimum = min(minimum, ga, gb, gc, check_wet(primitive(new), g))
            q = new
            elapsed += dt
            steps += 1
        return q, dict(steps=steps, budget_max_abs=defect, min_gap=minimum)
