"""Regression tests for replay, optimizer rejection and corrected run keys."""

from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import sys
import unittest
from unittest.mock import patch

import numpy as np
import sympy as sp

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from _profile_learning import _compile_reference_solver
from lie_reduce.validation import FitAudit, RejectedFit, check_fit
from planar.classical import collocate


class NumericalAcceptance(unittest.TestCase):
    def test_budget_finiteness_and_replay(self):
        audit = FitAudit("fixture")

        def fun(x):
            return x - 0.25

        with self.assertRaisesRegex(RejectedFit, "status 0"):
            audit.solve(fun, [0.0], (-1, 1), max_nfev=1)
        fit = audit.solve(fun, [0.0], (-1, 1))
        self.assertTrue(fit.success)
        with self.assertRaisesRegex(RejectedFit, "bounds"):
            check_fit(fit, fun, (-1, 0))
        with self.assertRaisesRegex(RejectedFit, "nonfinite"):
            check_fit(fit, lambda x: [np.nan])
        with self.assertRaisesRegex(RejectedFit, "replay"):
            check_fit(fit, lambda x: x + 1)
        with self.assertRaisesRegex(RejectedFit, "iterations"):
            stopped = SimpleNamespace(success=False, status=0, nit=3, message="BVLS budget")
            check_fit(stopped, fun)
        fit.jac[...] = np.nan
        with self.assertRaisesRegex(RejectedFit, "Jacobian"):
            check_fit(fit, fun)
        fit.x[0] = np.inf
        with self.assertRaisesRegex(RejectedFit, "nonfinite"):
            check_fit(fit, fun)

    def test_penalty_plateau_is_not_a_fit(self):
        def residual(x):
            if x[0] > 0:
                raise ArithmeticError("left chart")
            return np.array([1.0])

        def stuck(trial, initial, **_):
            x = np.array([0.75])
            return SimpleNamespace(x=x, fun=trial(x), success=True, status=1, cost=5e7, optimality=0)

        audit = FitAudit("warm")
        with patch("lie_reduce.validation.least_squares", stuck):
            with self.assertRaisesRegex(ArithmeticError, "left chart"):
                audit.solve(residual, [0], (-1, 1))
        self.assertEqual(audit.record()["rejected_trials"], {"ArithmeticError: left chart": 1})

    def test_no_invalid_collocation_coefficients(self):
        broken = SimpleNamespace(frak_undivided=lambda s, w, ell: np.nan)
        with self.assertRaisesRegex(RejectedFit, "nonfinite"):
            collocate(broken, 1, 1, 0.5, 5)

    def test_reference_integrator_reports_failure(self):
        z, x = sp.symbols("z x")
        solver, mode = _compile_reference_solver(z + x, z, [x], None, 0.0)
        self.assertEqual(mode, "compiled_dop853_ast")
        self.assertTrue(np.isfinite(solver([0.2, 0.0, 0.2], None, [1])).all())
        with patch("_profile_learning.solve_ivp", side_effect=RuntimeError("forced failure")):
            with self.assertRaisesRegex(ArithmeticError, "DOP853.*forced failure"):
                solver([0.2], None, [1])

    def test_active_join(self):
        import verify_hardening_and_realdata as active

        with TemporaryDirectory() as out, patch.object(active, "OUT_REAL", out):
            data = active.run_real_flume_test()
        keys = {r["key"] for r in data["runs"]}
        self.assertEqual(len(keys), 24)
        self.assertIn("UC3_C7_LF_33", keys)
        self.assertNotIn("UC3_C7_SF_34", keys)
        self.assertEqual(len(data["provenance"]["clip_key_conflicts"]), 3)
        self.assertEqual([data["groups"][f"UC{i}"]["n_runs"] for i in (1, 2, 3)], [8, 6, 10])
