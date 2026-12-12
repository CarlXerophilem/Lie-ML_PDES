"""Fast independent checks for the bounded experimental IBVP solver."""

import unittest

import numpy as np

from ibvp import Params, drag_step, lake_test, manufactured, mobility, simulate


class TestIBVP(unittest.TestCase):
    def test_mobility_threshold_and_direction(self):
        p = Params()
        speed = np.sqrt(p.theta_critical / p.shields_factor)
        w = speed * np.array([[0, 0], [0.99, 0], [0, -1.01]])
        mag, direction = mobility(w, p)
        self.assertEqual(mag[0], 0)
        self.assertEqual(mag[1], 0)
        self.assertGreater(mag[2], 0)
        np.testing.assert_array_equal(direction, [[0, 0], [0, 0], [0, -1]])

    def test_drag_split_preserves_depth_and_reduces_speed(self):
        p = Params()
        initial = np.array([[[0.5, 1.2, -1.4, 0.2]]])
        full = initial.copy()
        double = initial.copy()
        drag_step(full, 0.8, p)
        drag_step(double, 0.4, p)
        drag_step(double, 0.4, p)
        np.testing.assert_allclose(full, double, atol=1e-15, rtol=0)
        np.testing.assert_array_equal(full[..., (0, 3)], initial[..., (0, 3)])
        self.assertLess(np.linalg.norm(full[..., 1:3]), np.linalg.norm(initial[..., 1:3]))

    def test_stepped_lake_and_viscosity_negative_control(self):
        receipt = lake_test(Params())
        self.assertLess(max(receipt['max_abs_state_change'].values()), 1e-13)
        self.assertGreater(receipt['naive_bed_lf_negative_control_max_tendency_m_s'], 0.01)

    def test_nonzero_source_ledger(self):
        p = Params()
        q0, s = np.zeros((3, 5, 4)), np.zeros((3, 5, 4))
        q0[..., 0], q0[..., 3] = 0.4, 0.12
        s[..., 0], s[..., 3] = -0.1, 0.02
        dx, dy, end = 0.2, 0.4, 0.15
        q, r = simulate(q0, dx, dy, end, p, source=lambda _: s)
        np.testing.assert_allclose(q, q0 + end * s, rtol=0, atol=1e-14)
        self.assertAlmostEqual(r['integrated_water_source_m3'], end * 3 * 5 * dx * dy * (-0.1))
        self.assertAlmostEqual(
            r['integrated_solid_bed_source_m3'], end * 3 * 5 * dx * dy * p.solids * 0.02
        )
        self.assertLess(r['max_water_budget_defect_m3'], 1e-14)
        self.assertLess(r['max_solid_bed_budget_defect_m3'], 1e-14)

    def test_dry_input_rejected(self):
        with self.assertRaisesRegex(ValueError, 'strictly wet'):
            simulate(np.zeros((3, 3, 4)), 1.0, 1.0, 0.1, Params())

    def test_manufactured_source_against_continuous_finite_differences(self):
        p, t, e, b_eps = Params(), 0.23, 1e-5, 1e-4
        x = np.array([0.21, 1.32, 2.08, 3.46, 3.82])
        y = np.array([0.12, 0.24, 1.09, 1.82, 2.56])

        def state(a, b, c=t):
            return manufactured(a, b, c, p)

        def slope(a, b):
            return np.stack(
                (
                    state(a + b_eps, b)[..., 3] - state(a - b_eps, b)[..., 3],
                    state(a, b + b_eps)[..., 3] - state(a, b - b_eps)[..., 3],
                ),
                axis=-1,
            ) / (2 * b_eps)

        def flux(a, b, axis):
            q = state(a, b)
            h = q[..., 0]
            w = q[..., 1:3] / h[..., None]
            mag, unit = mobility(w, p)
            f = w[..., axis, None] * q
            f[..., 1 + axis] += p.g / 2 * h**2
            f[..., 3] = mag * (unit[..., axis] - p.slope_coeff * slope(a, b)[..., axis]) / p.solids
            return f

        numerical = (state(x, y, t + e) - state(x, y, t - e)) / (2 * e)
        numerical += (flux(x + e, y, 0) - flux(x - e, y, 0)) / (2 * e)
        numerical += (flux(x, y + e, 1) - flux(x, y - e, 1)) / (2 * e)
        q = state(x, y)
        h = q[..., 0]
        w = q[..., 1:3] / h[..., None]
        mag, _ = mobility(w, p)
        self.assertTrue(np.any(mag == 0) and np.any(mag > 0))
        numerical[..., 1:3] += p.g * h[..., None] * slope(x, y)
        numerical[..., 1:3] += p.drag * np.linalg.norm(w, axis=-1)[..., None] * w
        np.testing.assert_allclose(manufactured(x, y, t, p, True), numerical, rtol=0, atol=5e-9)


if __name__ == '__main__':
    unittest.main()
