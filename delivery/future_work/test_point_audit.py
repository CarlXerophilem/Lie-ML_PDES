"""Offline regressions. No degree search, solution profiles or learned features."""

import json
from pathlib import Path
import unittest
from unittest.mock import patch

import sympy as s

import point_audit as pa
from flume import load_runs
from lie_reduce.bed import bed_spec
from lie_reduce.cli import BUILTIN_MODELS
from lie_reduce.determining import _simplify_field
from qm4zoo_inverse import observation_kernel, collisions

LOGS = Path(__file__).resolve().parents[1] / "logs/future_work"


class PointAudit(unittest.TestCase):
    def test_eliminate_all_independent_arguments_before_splitting(self):
        t, x, h = s.symbols("t x h")
        f = s.Function("F")(t, x, h)
        forced = {f.diff(h), f.diff(x), f.diff(t, 2)}
        self.assertEqual(_simplify_field([f], forced), [s.Function("F")(t)])

    def test_shared_prolongation(self):
        spec = BUILTIN_MODELS["E1"]()
        j = spec.jets
        t, x = j.independent
        with patch.object(j, "prolong", wraps=j.prolong) as prolong:
            actions = j.act_on_system(spec.equations, [t, x, 0, 0, 0])
            prolong.assert_called_once()
        # Simultaneous time and space scaling gives each first derivative weight -1.
        pa.check(*(action + eq for action, eq in zip(actions, spec.equations)))

    def test_reject_derivatives(self):
        for build in (*BUILTIN_MODELS.values(), lambda: bed_spec(flux="Q(u)")[0]):
            j = build().jets
            t = j.independent[0]
            jet = next(v for v in j.jets.values() if v not in j.dependent)
            for bad in (s.sin(jet), s.Function("F")(t).diff(t)):
                with self.subTest(bad=bad), self.assertRaisesRegex(ValueError, "point generators"):
                    j.prolong([bad] + [0] * (len(j.independent) + len(j.dependent) - 1))

    def test_shared_rows(self):
        with patch("sympy.itermonomials", side_effect=AssertionError("polynomial search")):
            self.assertEqual(pa.audit(), json.loads((LOGS / "point_audit.json").read_text()))

    def test_arbitrary_flux(self):
        spec, _ = bed_spec(flux="Q(u)")
        j = spec.jets
        t, x = j.independent
        for a, b, c in [(1, 0, 0), (0, 1, 0), (0, 0, 1), (t, x, 0)]:
            for eq in spec.equations:
                pa.check(j.act(eq, (a, b, 0, 0, c)).xreplace(spec.shell()[0]))

    def test_observations(self):
        recorded = json.loads((LOGS / "qm4zoo_inverse.json").read_text())
        data = collisions(load_runs()[0])
        self.assertEqual(data["repeats"], recorded["full"]["repeats"])
        self.assertEqual(data["runs"], recorded["full"]["runs"])
        self.assertEqual(data["distinct_clip_means"], recorded["full"]["distinct_clip_means"])
        self.assertEqual(len(data["repeats"]["6/5"]), 10)
        self.assertAlmostEqual(data["best_in_sample_log_rmse"], 0.40657158355)
        for name, row in recorded["flux_kernel"].items():
            self.assertEqual(observation_kernel(BUILTIN_MODELS[name]()), row)
        self.assertIsNone(recorded["identified_pde"])


if __name__ == "__main__":
    unittest.main()
