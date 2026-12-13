"""Numerical acceptance rules shared by the optional SciPy callers."""

from collections import Counter
from dataclasses import dataclass, field

import numpy as np
from scipy.optimize import least_squares


class RejectedFit(ValueError):
    """The solver stopped without a usable estimate."""


NUMERIC_ERRORS = (ArithmeticError, ValueError, np.linalg.LinAlgError, RuntimeError)


def finite(values, stage):
    if not np.all(np.isfinite(values)):
        raise RejectedFit(f"{stage} produced nonfinite values")
    return values


def check_ivp(result, stage, *, allow_event=False, samples=None):
    """Accept only successful finite integrations with their requested coverage."""
    statuses = (0, 1) if allow_event else (0,)
    if not result.success or result.status not in statuses:
        raise ArithmeticError(f"{stage} failed: {result.message}")
    if samples is not None and len(result.t) != samples:
        raise ArithmeticError(f"{stage} returned an incomplete grid")
    finite(result.t, stage)
    finite(result.y, stage)
    return result


def check_fit(fit, residual, bounds=(-np.inf, np.inf), *, tolerance=None):
    """Require termination and recompute the original residual without a penalty."""
    if not fit.success or fit.status <= 0:
        effort = f"{fit.nfev} evaluations" if hasattr(fit, "nfev") else f"{fit.nit} iterations"
        raise RejectedFit(f"optimizer status {fit.status} after {effort}: {fit.message}")
    x = finite(fit.x, "optimizer")
    if np.any(x < bounds[0]) or np.any(x > bounds[1]):
        raise RejectedFit("estimate outside bounds")
    finite([fit.cost, fit.optimality], "optimizer diagnostics")
    if hasattr(fit, "jac") and isinstance(fit.jac, np.ndarray):
        finite(fit.jac, "optimizer Jacobian")
    recorded = finite(fit.fun, "solver residual")
    actual = np.atleast_1d(finite(residual(x), "physical residual"))
    if (
        not actual.size
        or actual.shape != recorded.shape
        or not np.allclose(actual, recorded, rtol=1e-7, atol=1e-10)
    ):
        raise RejectedFit("residual changed on unpenalized replay")
    if tolerance is not None and np.max(np.abs(actual)) >= tolerance:
        raise RejectedFit(f"residual failed the {tolerance:g} threshold")
    return fit


@dataclass
class FitAudit:
    """Permit trial steps outside a chart. Never accept a penalty as an estimate."""

    stage: str
    rejected_trials: Counter = field(default_factory=Counter)

    def solve(self, residual, initial, bounds, **options):
        initial = np.asarray(initial, dtype=float)
        initial_residual = finite(residual(initial), self.stage)

        def trial(x):
            try:
                return finite(residual(x), self.stage)
            except NUMERIC_ERRORS as exc:
                self.rejected_trials[f"{type(exc).__name__}: {exc}"] += 1
                return np.full(np.shape(initial_residual), 1e4)

        fit = least_squares(trial, initial, bounds=bounds, **options)
        return check_fit(fit, residual, bounds)

    def record(self, error=None):
        return {
            "stage": self.stage,
            "rejected_trials": dict(self.rejected_trials),
            "failure": f"{type(error).__name__}: {error}" if error is not None else None,
        }
