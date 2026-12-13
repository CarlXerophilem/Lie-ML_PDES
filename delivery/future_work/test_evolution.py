"""Offline invariants for the numerical workflow. Never write computed fields."""

from contextlib import closing
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
import sys
import unittest
from unittest.mock import patch

import numpy as np
import sympy as sp

sys.path[:0] = [str(parent) for parent in Path(__file__).resolve().parents[:2]]
from evolution.balance import Mesh, conserved, primitive
from evolution.cartesian import check_cartesian
from evolution.cloud import Cloud, Locations, Sensors, discrepancy, lift, sites
from evolution.experiments import LEVELS, compare_clouds, design, equivariance, probes, split
from evolution.known import gauges
from evolution.instruments import compare, locations, channels
from evolution.live import frames
from evolution.observations import kernel_map, outlet_scores, spatial_scores
from evolution.quotient import Operator, OutsideChart, check_wet, radial_operator, time_operator
from evolution.regularity import wet_blocks
from evolution.transverse import PAIR, STRENGTH, ambiguity, discriminate, disturb_bed, wave
from evolution.scope import cartesian_flux, covariant_bed, reject_derivatives
from lie_reduce.bed import bed_spec, discover
from lie_reduce.models import euler_spec
from lie_reduce.reduce import Graph, reduce


class Coverage(unittest.TestCase):
    def test_arbitrary_flux(self):
        for law, dimension in (("Q(u)", 4), ("Q(h,u)", 4), ("Q(h,u,B)", 3)):
            spec, _ = bed_spec(law)
            fields, search = discover(spec)
            self.assertIn("shared by arbitrary", search)
            self.assertEqual(len(fields), dimension)
            self.assertGreater(reject_derivatives(spec), 0)
        self.assertEqual(covariant_bed()["shared_dimension"], 5)
        self.assertEqual(cartesian_flux()["conservative_rows"], 4)
        self.assertEqual(wet_blocks()["symmetric_water_matrices"], 2)

    def test_refuse_differential_section(self):
        spec = euler_spec()
        t, x = spec.jets.independent
        z = sp.Symbol("z")
        F = sp.Function("F")(z)
        bad = Graph(z, x, (F,), (F + t * F.diff(z),), {t: 0, x: z})
        field = (1, 0, 0, 0, 0)
        for generator in (field, [field]):
            for section in (
                bad,
                replace(bad, lifts=(F,), profiles=(F.diff(z),)),
                replace(bad, lifts=(F,), orbit_coordinates={x: F.diff(z)}),
            ):
                rejected = reduce(spec, generator, section=section)
                self.assertEqual(rejected.status, "rejected")
                self.assertIn("differential", rejected.reason)
        for name in ("h_0_7", "h_xt", "u_xx"):
            trial = (*field[:-1], sp.sin(sp.Symbol(name)))
            self.assertIn("differential", reduce(spec, trial).reason)


class Dynamics(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.row = design(1)[0]
        cls.op = time_operator()

    def test_domain_and_guards(self):
        design_a = design(64)
        self.assertTrue(np.array_equal(design_a, design(64)))
        self.assertTrue(
            np.all((design_a[:, 1] / design_a[:, 2] >= 2) & (design_a[:, 1] / design_a[:, 2] <= 10))
        )
        self.assertTrue(
            np.all((design_a[:, 8] >= 1.5) & (design_a[:, 8] <= 3.5) & (design_a[:, 3] >= 0))
        )
        for state in ([-1, 1, 1, 0], [1, 0, 0, 0], [1, 1, 0, 0], [1, 2, 1, 0]):
            with self.assertRaises(OutsideChart):
                check_wet(state, 1)
        with self.assertRaises(OutsideChart):
            self.op.rhs(0, self.row[4:8], [-1, 1, 1, 0])
        self.assertEqual(self.op.certificate["base_orbit_rank"], 2)
        self.assertTrue(self.op.certificate["on_shell"])

    def test_cauchy_refinement_and_independence(self):
        from evolution.experiments import HORIZON

        p, y = split(self.row)
        end = self.op.integrate([0, HORIZON], y, p)[:, -1]
        forbidden = AssertionError("unexpected access to a grid or the quotient integrator")
        with (
            patch.object(Mesh, "advance", side_effect=forbidden),
            patch.object(Operator, "rhs", side_effect=forbidden),
            patch("evolution.quotient.solve_ivp", side_effect=forbidden),
        ):
            results = compare_clouds(self.op, self.row, end, 315)
            times = np.linspace(0, 0.08, 9)
            sensors, readings = gauges(self.op, self.row, times, 652, 256)
        self.assertEqual(sensors.shape, (4, 9))
        diagnostics = compare(self.op, self.row, times, 652, readings)
        self.assertEqual(readings["sediment_bins"].shape, (4,))
        self.assertEqual(readings["velocity"].shape, (2, 64))
        self.assertLess(max(diagnostics.values()), 0.01)
        self.assertTrue(np.all(np.diff([r["rms"] for r in results]) < 0))
        for r in results:
            self.assertGreater(r["min_gap"], 0.04)
            self.assertLess(r["moment"], 1e-10)
            self.assertLess(r["condition"], 1e4)
        self.assertLess(results[-1]["balance"], 1e-5)

    def test_sensor_maps_use_their_own_channels(self):
        p, y = split(self.row)
        cloud = Cloud(sites(256, 21))
        points = Sensors(cloud, locations(291))
        times = np.linspace(0, 0.32, 9)
        q = cloud.pack(lift(self.op, cloud, y))
        data = np.repeat(points.sample(q)[:, :, None], len(times), axis=-1)
        slopes = np.repeat(points.bed_slope(q)[:, None], len(times), axis=-1)
        base = channels(data, slopes, p, times)
        slopes[65:, 3] += 0.02
        altered = channels(data, slopes, p, times)
        for key in ("water_discharge", "depth", "velocity", "bed_increment"):
            self.assertTrue(np.array_equal(altered[key], base[key]))
        self.assertEqual(np.count_nonzero(altered["sediment_bins"] - base["sediment_bins"]), 1)
        with self.assertRaises(ValueError):
            channels(data, slopes, p, times**2)

    def test_irregular_stencils_and_guarded_shapes(self):
        points = sites(256, 301)
        cloud = Cloud(points)
        self.assertEqual(len(np.unique(cloud.s)), cloud.n)
        self.assertEqual(len(np.unique(cloud.angle)), cloud.n)
        self.assertTrue(np.array_equal(points, sites(256, 301)))
        query = Sensors(cloud, probes(301))
        self.assertTrue(set(map(tuple, query.points)).isdisjoint(map(tuple, points)))
        self.assertLess(query.moment_error, 1e-10)
        p, y = split(self.row)
        state = lift(self.op, cloud, y)
        q = cloud.pack(state)
        self.assertLess(np.max(abs(cloud.unpack(q) - state)), 1e-13)
        with self.assertRaises(ValueError):
            cloud.evolve(q, p, -0.01)
        with self.assertRaises(OutsideChart):
            cloud.evolve(q, [-1, *p[1:]], 0.01)
        with self.assertRaises(ValueError):
            cloud.evolve(q, p, 0.01, chi=PAIR)
        with self.assertRaises(OutsideChart):
            circle = np.column_stack((np.zeros(28), np.arange(28) * (2 * np.pi / 28)))
            Cloud(circle)
        points[4] = points[0]
        with self.assertRaises(OutsideChart):
            Cloud(points)

    def test_off_orbit_against_legacy_balance(self):
        """A different discretization for a noninvariant Cauchy problem, only in this test."""
        p, y = split(self.row)

        def data(points):
            state = lift(self.op, points, y)
            for j, weight in enumerate((2, 1, 1, 2)):
                state[j] += 0.002 * points.r**weight * wave(points.points, 100 + j, 0.9)
            return state

        def legacy(k):
            mesh = Mesh(self.op, 8 * k, 32 * k)
            coords = np.broadcast_arrays(mesh.s, mesh.angle)
            points = Locations(np.column_stack([z.ravel() for z in coords]))
            initial = data(points).reshape(4, 8 * k, 32 * k)
            q, report = mesh.advance(conserved(initial), p, 0.08)
            self.assertLess(report["budget_max_abs"], 1e-12)
            # Odd refinement factors preserve the coarsest centres.
            return primitive(q)[:, k // 2 :: k, k // 2 :: k].reshape(4, -1), points

        coarse, query = legacy(1)
        middle, _ = legacy(3)
        fine, _ = legacy(9)
        self.assertLess(discrepancy(query, fine, middle)[0], discrepancy(query, middle, coarse)[0])
        errors = []
        for n in LEVELS:
            cloud = Cloud(sites(n, [n, 163]))
            end, _ = cloud.evolve(cloud.pack(data(cloud)), p, 0.08)
            reading = Sensors(cloud, query.points).sample(end)
            errors.append(discrepancy(query, reading, fine)[0])
        self.assertTrue(np.all(np.diff(errors) < 0))
        self.assertLess(errors[-1], discrepancy(query, fine, middle)[0])

    def test_cartesian_and_radial(self):
        p, y = split(self.row)
        diagnostic = check_cartesian(p, y, np.random.default_rng(4))
        self.assertTrue(np.all(np.diff(list(diagnostic.values())) < 0))
        p, y = split(self.row, "radius")
        op = radial_operator()
        self.assertEqual(op.orders, (1, 1, 1, 2))
        a = op.integrate([1, 1.04], y, p)
        b = op.integrate([1, 1.04], y, p, method="Radau")
        self.assertLess(np.max(abs(a - b)), 1e-7)
        y[1] = 0
        with self.assertRaises(OutsideChart):
            op.integrate([1, 1.04], y, p)

    def test_stream_lifetime(self):
        request = dict(n=256, seed=31, speed=2, step=0, play=True)
        with (
            patch.object(Mesh, "advance", side_effect=AssertionError("grid used by demo")),
            closing(frames(request)) as iterator,
        ):
            self.assertLess(next(iterator)["rms"], 1e-14, "initial projection must coincide")
            packet = next(iterator)
            self.assertGreater(packet["rms"], 0.0)
            self.assertGreater(packet["unseen_rms"], 0.0)
            self.assertEqual(packet["probes"], 64)
        self.assertIsNone(iterator.gi_frame)
        with closing(frames({**request, "disturb": True})) as iterator:
            self.assertGreater(next(iterator)["rms"], 0.0)

    def test_seek_replays_the_same_history(self):
        request = dict(n=256, seed=109, speed=1, step=0, play=True, disturb=True)
        with patch("evolution.live.time.sleep"), closing(frames(request)) as stream:
            for _ in range(9):
                continuous = next(stream)
        with closing(frames({**request, "step": 8, "play": False})) as point:
            replay = next(point)
        # Avoid printing either frame on failure.
        self.assertTrue(continuous == replay, "a seek changed the physical step history")
        self.assertIsNone(point.gi_frame)

    def test_http_lifetime_and_no_store(self):
        from http.client import HTTPConnection
        import json
        import threading
        import time
        from evolution.server import LocalServer

        with LocalServer(0, offline=True) as server:
            worker = threading.Thread(target=server.serve_forever, args=(0.02,), daemon=True)
            worker.start()
            try:
                with closing(HTTPConnection(server.address, timeout=10)) as client:
                    headers = {"Content-Type": "application/json"}
                    payload = json.dumps(dict(n=256, seed=109, speed=2, step=0, play=True))
                    client.request("POST", "/dual", payload, headers)
                    denied = client.getresponse()
                    self.assertEqual(denied.status, 403)
                    denied.read()
                    headers["Origin"] = server.origin
                    client.request("POST", "/dual", payload, headers)
                    with client.getresponse() as response:
                        self.assertIn("no-store", response.getheader("Cache-Control"))
                        self.assertEqual(json.loads(response.readline())["step"], 0)
                        self.assertEqual(server.streams, 1)
                start = time.monotonic()
                while server.streams and time.monotonic() - start < 2:
                    time.sleep(0.02)
                self.assertEqual(server.streams, 0)
            finally:
                server.shutdown()
                worker.join(timeout=1)

    def test_distinct_fluxes_share_the_quotient(self):
        self.assertTrue(all(ambiguity().values()))
        p, y = split(self.row)
        test = discriminate(self.op, p, y, 501, 1024, 0.08)
        self.assertGreater(test["perturbed"], 1e-6)
        # The continuum identity does not force a discrete cancellation.
        self.assertLess(test["leakage_ratio"], 0.05)
        self.assertGreater(test["min_gap"], 0.04)

    def test_skew_flux_orientation_and_refinement(self):
        p, y = split(self.row)
        errors = []
        for n in LEVELS:
            cloud = Cloud(sites(n, [99, n]))
            state = lift(self.op, cloud, y)
            disturb_bed(state, cloud, 99)
            q = cloud.pack(np.stack([state, state], axis=-1))
            rate = cloud.rate(q, p, chi=PAIR)[0][3]
            # Independent angular differences of just the input perturbation.
            eps = 1e-5
            plus, minus = (wave(cloud.points + [0, d], 99, cloud.width) for d in (eps, -eps))
            b_theta = 0.005 * state[0] * (plus - minus) / (2 * eps)
            expected = 2 * state[0] * b_theta / cloud.r**4
            errors.append(np.sqrt(np.mean(((rate[:, 1] - rate[:, 0]) / STRENGTH - expected) ** 2)))
        self.assertTrue(np.all(np.diff(errors) < 0), errors)

    def test_equivariance_on_noninvariant_data(self):
        p, y = split(self.row)
        cloud = Cloud(sites(512, 31))
        state = lift(self.op, cloud, y)
        state += np.random.default_rng(33).normal(0, 1e-4, state.shape)
        results = equivariance(self.op, cloud, state, p, 614)
        self.assertGreater(results.pop("missing_velocity_action"), 1e-3)
        self.assertLess(max(results.values()), 1e-11)

    def test_pair_is_two_independent_steps(self):
        p, y = split(self.row)
        cloud = Cloud(sites(256, 31))
        state = lift(self.op, cloud, y)
        disturb_bed(state, cloud, 121)
        q = cloud.pack(state)
        pair, _ = cloud.evolve(np.stack([q, q], axis=-1), p, 0.08, chi=PAIR)
        for i, chi in enumerate(PAIR):
            one, _ = cloud.evolve(q, p, 0.08, chi=chi)
            self.assertLess(np.max(abs(one - pair[:, :, i])), 1e-13)


class SensorTests(unittest.TestCase):
    def test_offline_cache_misses_do_not_download(self):
        from evolution import measurements
        import inlet

        with (
            TemporaryDirectory() as empty,
            patch.object(measurements, "BUILD", Path(empty)),
            patch.object(inlet, "CACHE", Path(empty) / "inlet"),
            patch.object(inlet, "urlopen", side_effect=AssertionError("unexpected meter download")),
            patch.object(
                measurements, "urlopen", side_effect=AssertionError("unexpected archive download")
            ),
        ):
            for read in (measurements.flume, measurements.fishway, measurements.surveys):
                with self.assertRaises(FileNotFoundError):
                    read(offline=True)

    def test_corrupt_fishway_cache_is_rejected(self):
        from evolution import measurements

        with TemporaryDirectory() as empty, patch.object(measurements, "BUILD", Path(empty)):
            path = Path(empty) / "fishway" / measurements.ARCHIVE
            path.parent.mkdir()
            path.write_bytes(b"broken")
            with self.assertRaisesRegex(ValueError, "checksum"):
                measurements.fishway(offline=True)

    def test_rigid_frame_covariance(self):
        rng = np.random.default_rng(7)
        x, y = rng.normal(size=(2, 80, 2))
        rot = np.array([[0, 1], [-1, 0]])
        a = kernel_map(x, y, spatial=True)(x)
        b = kernel_map(x @ rot + 2, y @ rot, spatial=True)(x @ rot + 2)
        self.assertLess(np.max(abs(a @ rot - b)), 1e-10)
        self.assertLess(spatial_scores(x, y)["frame_defect"], 1e-10)

    def test_held_out_targets_never_enter_features(self):
        from flume import load_runs

        runs = load_runs()[0]
        obs = {r.key: dict(meter_l_s=r.q_l_s, feed_fraction=0.0) for r in runs}
        changed = [
            replace(r, report_mass_kg=2 * r.report_mass_kg) if r.uc == "UC1" else r for r in runs
        ]
        training, predictions = [], []

        def track(x, y):
            model = kernel_map(x, y)
            training.append(y.copy())

            def predict(z):
                predictions.append(model(z))
                return predictions[-1]

            return predict

        with patch("evolution.observations.kernel_map", track):
            scores = outlet_scores(runs, obs)["held_out"]
            other = outlet_scores(changed, obs)["held_out"]
        # The first fold of each run excludes UC1 completely.
        np.testing.assert_array_equal(training[0], training[3])
        np.testing.assert_array_equal(predictions[0], predictions[3])
        self.assertNotEqual(scores["UC1"], other["UC1"])
