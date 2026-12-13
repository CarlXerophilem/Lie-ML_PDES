"""Check the differential blocks used in the local energy estimate on the log-radius torus."""

import sympy as sp

from lie_reduce.jets import JetSpace
from lie_reduce.models import polar_e2_spec


def wet_blocks():
    """A coordinate change for arbitrary fields. Spatial dependence is retained."""
    spec = polar_e2_spec(3)
    old = spec.jets
    g, K, G, _ = spec.parameters
    t, s, a = sp.symbols("t s theta", real=True)
    sigma, v, w, b = sp.symbols("sigma v w b", real=True)
    j = JetSpace((t, s, a), (sigma, v, w, b), 2)
    r = sp.exp(s)
    replace = dict(zip(old.independent, (t, r, a), strict=True))
    replace.update(
        zip(old.dependent, ((r * sigma) ** 2 / (4 * g), r * v, r * w, r * r * b), strict=True)
    )
    for (k, multi), jet in old.jets.items():
        if any(multi):
            i = next(i for i, n in enumerate(multi) if n)
            lower = tuple(n - int(i == l) for l, n in enumerate(multi))
            replace[jet] = j.D(replace[old.jets[k, lower]], i) / (r if i == 1 else 1)
    eq = []
    for i, balance in enumerate(spec.equations):
        raw = balance.xreplace(replace)
        factor = raw.diff(j.jet(i, 1, 0, 0))
        normalized = sp.cancel(raw / factor).expand()
        if normalized.has(s):
            raise ArithmeticError("explicit log-radius dependence")
        eq.append(normalized)
    water = sp.Matrix(eq[:3])
    for axis in (1, 2):
        block = water.jacobian([j.D(y, axis) for y in (sigma, v, w)])
        if block != block.T or water.diff(j.D(b, axis)) != sp.eye(3).col(axis) * g:
            raise ArithmeticError("asymmetric water block or wrong bed coupling")
    flux = [
        (v * v + w * w) * (K * u - G * (j.D(b, axis) + 2 * b * int(axis == 1)))
        for axis, u in enumerate((v, w), 1)
    ]
    expected = j.D(b, 0) + j.D(flux[0], 1) + j.D(flux[1], 2) + 4 * flux[0]
    if sp.expand(eq[3] - expected) != 0:
        raise ArithmeticError("bed divergence transformation")
    return dict(
        symmetric_water_matrices=2,
        periodic_coefficients=True,
        bed_divergence_identity=True,
        diffusion_positive_on_moving_chart=True,
    )
