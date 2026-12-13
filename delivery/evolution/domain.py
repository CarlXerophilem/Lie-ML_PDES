"""Pointwise wet-chart checks shared by the PDE and the quotient."""

import numpy as np


class OutsideChart(ArithmeticError):
    """The requested state or local stencil lies outside the numerical chart."""


def check_wet(state, g, *, margin=0.04):
    """Use the full speed. This implies a subcritical radial Froude number too."""
    if not np.isfinite(g).all() or np.any(np.asarray(g) <= 0):
        raise OutsideChart("positive finite gravity required")
    state = np.asarray(state)
    if not np.isfinite(state).all():
        raise OutsideChart("nonfinite state")
    h, v, w = state[:3]
    speed2 = v * v + w * w
    if np.any(h <= 1e-7) or np.any(speed2 <= 1e-10):
        raise OutsideChart("dry or stagnant state")
    gap = 1 - speed2 / (g * h)
    if np.any(gap <= margin):
        raise OutsideChart("subcritical margin exhausted")
    return float(np.min(gap))
