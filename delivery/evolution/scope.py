"""Replay the registered search classes. No reduced profiles or expressions are serialized."""

import sympy as sp

from lie_reduce.bed import bed_spec, discover
from lie_reduce.cli import BUILTIN_MODELS
from lie_reduce.determining import symmetries
from lie_reduce.models import planar_e2_spec, polar_e2_spec
from lie_reduce.jets import JetSpace
from verify_kernel import affine_certificate
from lie_reduce.multid import reduce_nd
from lie_reduce.reduce import reduce
from point_audit import audit
from .cloud import fluxes
from .regularity import wet_blocks
from .transverse import ambiguity


def reject_derivatives(spec):
    j = spec.jets
    units = sp.eye(len(j.independent) + len(j.dependent)).tolist()
    field = units[0]
    cases = [v for (index, multi), v in j.jets.items() if any(multi)]
    t = j.independent[0]
    cases.extend([sp.Symbol(cases[0].name), sp.diff(sp.Function("U")(t), t)])
    for derivative in cases:
        trial = [*field[:-1], derivative]
        try:
            j.prolong(trial)
        except ValueError as exc:
            if "jets" not in str(exc):
                raise
        else:
            raise ArithmeticError(f"{spec.name} prolonged a differential generator")
        result = reduce(spec, [trial, *units[1 : len(j.independent) - 1]])
        if result.status != "rejected" or "differential" not in result.reason:
            raise ArithmeticError(f"{spec.name} did not reject before quotient construction")
    return len(cases)


def covariant_bed():
    """Lift the planar point action to an arbitrary vector flux.

    The two additional coordinates encode only how the flux transforms. No
    transport formula and no derivatives in a generator are used. The cubic and
    linear subfamilies supply independent exact upper bounds.
    """
    t, x, y = sp.symbols("t x y", real=True)
    h, u, v, b, q, s = sp.symbols("h u v B q1 q2", real=True)
    g, f = sp.symbols("g f", real=True)
    j = JetSpace((t, x, y), (h, u, v, b, q, s), 1)
    dt, dx, dy = (lambda e, i=i: j.D(e, i) for i in range(3))
    equations = (
        dt(h) + dx(h * u) + dy(h * v),
        dt(u) + u * dx(u) + v * dy(u) + g * dx(h + b) - f * v,
        dt(v) + u * dx(v) + v * dy(v) + g * dy(h + b) + f * u,
        dt(b) + dx(q) + dy(s),
    )
    shell = {dt(p): dt(p) - e for p, e in zip((h, u, v, b), equations, strict=True)}
    basis = [tuple(sp.eye(9).row(i)) for i in (0, 1, 2, 6)]
    basis.append((0, -y, x, 0, -v, u, 0, -s, q))
    dilation = (0, x, y, 2 * h, u, v, 2 * b, 3 * q, 3 * s)
    for field in (*basis, dilation):
        rows = j.act_on_system(equations, field)
        if any(sp.expand(a.xreplace(shell)) != 0 for a in rows):
            raise ArithmeticError("covariant flux transformation failed")
    upper = affine_certificate()
    if upper["unknowns"] - upper["stacked_rank"] != len(basis):
        raise ArithmeticError("uniform affine upper bound changed")
    return dict(
        shared_dimension=len(basis),
        uniform_upper_rank=upper["stacked_rank"],
        homogeneous_dimension=upper["unknowns"] - upper["cubic_rank"],
        condition="autonomous, bed-datum independent, rotation-covariant planar vector flux",
        extra_condition="dilation requires the indicated weight-three flux action for this lift",
    )


def cartesian_flux():
    """Bind the numerical flux to the four parent residuals on unrestricted jets."""
    spec = planar_e2_spec(3)
    j = spec.jets
    h, u, v, b = j.dependent
    dt, dx, dy = (lambda e, i=i: j.D(e, i) for i in range(3))
    water, x, y, bed = spec.equations
    chi, scale = sp.symbols("chi scale", real=True)
    jacobian = dy(h) * dx(b) - dx(h) * dy(b)
    conserved = (h, h * u, h * v, b)
    expected = (water, u * water + h * x, v * water + h * y, bed + chi * jacobian)

    def evaluate(a):
        return fluxes(
            a**2 * h,
            a**3 * h * u,
            a**3 * h * v,
            a * u,
            a * v,
            a * dx(b),
            a * dy(b),
            a**2 * (u**2 + v**2),
            spec.parameters,
            chi,
        )

    base = evaluate(1)
    degrees = (2, 3, 3, 2)
    for field, residual, row, moved, k in zip(
        conserved, expected, base, evaluate(scale), degrees, strict=True
    ):
        f, g, source = row
        if sp.expand(dt(field) + dx(f) + dy(g) - source - residual):
            raise ArithmeticError("point-cloud flux differs from the Cartesian model")
        for entry, lifted, power in zip(row, moved, (k + 1, k + 1, k), strict=True):
            if sp.expand(lifted - scale**power * entry):
                raise ArithmeticError("incompatible cloud homogeneity")
    return dict(conservative_rows=len(base), state_weights=degrees, skew_term_verified=True)


def scope():
    coverage = {}
    for name, build in BUILTIN_MODELS.items():
        spec = build()
        exponent = next((p for p in spec.parameters if p.name == "m"), None)
        result = symmetries(spec, degree=1, exponent=exponent)
        coverage[name] = dict(
            rank=result["rank"],
            dimension=len(result["basis"]),
            sufficient=result["full_prolongation_verified"],
            rejected_derivatives=reject_derivatives(spec),
        )
    arbitrary = {}
    for flux in ("Q(u)", "Q(h,u)", "Q(h,u,B)"):
        free, _ = bed_spec(flux)
        fields, method = discover(free)
        if "shared by arbitrary" not in method:
            raise ArithmeticError("incomplete search on the autonomous bed family")
        arbitrary[flux] = dict(dimension=len(fields), rejected_derivatives=reject_derivatives(free))
    samples = {}
    for m in (1, 3, 5):
        spec = polar_e2_spec(m)
        _, r, _ = spec.jets.independent
        h, v, w, b = spec.jets.dependent
        fields = ((0, 0, 1, 0, 0, 0, 0), (0, r, 0, 2 * h, v, w, 2 * b))
        res = reduce_nd(spec, fields, eliminate=False)
        expected = "verified" if m == 3 else "rejected"
        if res.status != expected or (m != 3 and "on-shell" not in res.reason):
            raise ArithmeticError(f"unexpected dilation result for exponent {m}")
        samples[str(m)] = res.status
    rows = audit()
    return dict(
        search="total degree at most one in the model's point coordinates, generic parameter stratum",
        models=coverage,
        arbitrary_bed=arbitrary,
        planar_flux=covariant_bed(),
        wet_blocks=wet_blocks(),
        cloud_flux=cartesian_flux(),
        transverse_flux=ambiguity(),
        dilation=samples,
        shared_smooth_rows=rows["shared_necessary_rows"],
        uniform_scalar_checks=sorted(rows["one_dimensional"]),
        limitation="The polar and Cartesian affine classes differ. No exhaustive classification of closures.",
    )
