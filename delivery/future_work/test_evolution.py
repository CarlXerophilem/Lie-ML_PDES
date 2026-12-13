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

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from evolution.balance import Mesh, conserved, primitive
from evolution.cartesian import check_cartesian
from evolution.experiments import HORIZON, design, grid_error, split
from evolution.live import frames
from evolution.observations import kernel_map, outlet_scores, spatial_scores
from evolution.quotient import OutsideChart, check_wet, radial_operator, time_operator
from evolution.regularity import wet_blocks
from evolution.transverse import PAIR, STRENGTH, ambiguity, discriminate, disturb_bed
from evolution.scope import covariant_bed, reject_derivatives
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
        p, y = split(self.row)
        t = 0.18
        end = self.op.integrate([0, t], y, p)[:, -1]

        # The PDE step may use the action but has no access to a profile solver.
        def forbidden(*args):
            return self.fail("ODE right-hand side used by PDE")

        errors = []
        for n in (8, 16, 32):
            mesh = Mesh(replace(self.op, matrix_rhs=forbidden), n)
            init = mesh.reconstruct(y)
            with patch("evolution.quotient.solve_ivp", forbidden):
                q, report = mesh.advance(conserved(init), p, t)
            self.assertGreater(report["min_gap"], 0.04)
            self.assertLess(report["budget_max_abs"], 1e-12)
            errors.append(grid_error(mesh, q, end)[0])
        self.assertTrue(np.all(np.diff(errors) < 0))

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
        request = dict(n=12, seed=31, speed=2, step=0, play=True)
        with closing(frames(request)) as iterator:
            self.assertLess(next(iterator)["rms"], 1e-14, "initial projection must coincide")
            self.assertGreater(next(iterator)["rms"], 0.0)
        self.assertIsNone(iterator.gi_frame)
        with closing(frames({**request, "disturb": True})) as iterator:
            self.assertGreater(next(iterator)["rms"], 0.0)

    def test_seek_replays_the_same_history(self):
        request = dict(n=12, seed=109, speed=1, step=0, play=True, disturb=True)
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
                    payload = json.dumps(dict(n=12, seed=109, speed=2, step=0, play=True))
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
        test = discriminate(self.op, p, y, 501, 12, 0.08)
        self.assertEqual(test["invariant"], 0.0)
        self.assertGreater(test["perturbed"], 1e-6)
        self.assertLess(test["budget"], 1e-12)

    def test_skew_flux_orientation_and_refinement(self):
        p, y = split(self.row)
        errors = []
        for n in (12, 24, 48):
            mesh = Mesh(self.op, n, 2 * n, transverse=PAIR)
            state = mesh.reconstruct(y)
            disturb_bed(state, 99)
            q = conserved(np.stack([state, state], axis=1))
            rate = mesh.rate(q, p)[0][3]
            # Separate derivative test on the initial data, using the dilation action for h.
            k = np.fft.fftfreq(2 * n, d=1 / (2 * n))
            bed_angle = np.fft.ifft(1j * k * np.fft.fft(state[3])).real
            expected = 2 * state[0] * bed_angle / mesh.r**2
            delta = (rate[1] - rate[0]) / STRENGTH - expected
            errors.append(np.sqrt(np.mean(delta**2)))
        self.assertTrue(np.all(np.array(errors[:-1]) > 3.5 * np.array(errors[1:])))

    def test_angular_rotation(self):
        p, y = split(self.row)
        mesh = Mesh(self.op, 12)
        u = mesh.reconstruct(y)
        u += np.random.default_rng(33).normal(0, 1e-4, u.shape)

        def shift(a):
            return np.roll(a, 3, axis=-1)

        def step(x):
            return primitive(mesh.advance(conserved(x), p, HORIZON / 12)[0])

        self.assertLess(np.max(abs(step(shift(u)) - shift(step(u)))), 1e-12)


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
