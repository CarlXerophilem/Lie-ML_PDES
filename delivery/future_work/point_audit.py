"""Smooth point checks for the SVE families. See point_audit.md for the integrations."""

import contextlib
import io
import json
from pathlib import Path
import sys

import sympy as s

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from check_thesis_math_audit import lie_witnesses
from lie_reduce.models import (
    JetSpace,
    PDESpec,
    exchange_spec,
    planar_e2_spec,
    polar_e2_spec,
    euler_spec,
    scalar_spec,
)
from lie_reduce import scalar_certificate as scalar


def check(*residuals):
    for expr in residuals:
        if s.cancel(expr) != 0 and s.factor(s.powsimp(s.expand(expr))) != 0:
            raise ArithmeticError(expr)


def point_rows(spec, equations, parameters, names):
    """First-order balances only. Split free spatial jets and shared parameters."""
    j = JetSpace(spec.jets.independent, spec.jets.dependent, 1)
    z = j.independent + j.dependent
    shell = PDESpec(spec.name, j, equations, spec.principal).shell()[0]
    free = [v for v in j.jets.values() if v not in shell and v not in z]
    field = [s.Function(name)(*z) for name in names]
    higher_jets = set(spec.jets.jets.values()) - set(j.jets.values())
    if any(eq.free_symbols & higher_jets for eq in equations):
        raise ValueError("Second-order flux survived extraction")
    rows = []
    for action in j.act_on_system(equations, field):
        # No splitting in state coordinates. Unknowns depend on all of them.
        rows.append(s.Poly(action.xreplace(shell), *free, *parameters))
    return z, field, rows


def necessity(spec, shields=False):
    """Extract constant coefficient in the transport/diffusion parameters."""
    exchange = spec.name == "E_exch"
    if exchange:
        g, K, G, omega, kd, ke, Da = spec.parameters
        drop, params, names = {G: 0, K: 0, Da: 0}, (g, omega, kd, ke), "TXYHULZA"
    else:
        g, K, G, f, m = spec.parameters
        drop, params, names = {G: 0, K: 0}, (g, f), "TXYHULZ"
    eqs = [eq.xreplace(drop) for eq in spec.equations]
    if shields:
        h, u, v, _ = spec.jets.dependent
        cd = s.Symbol("Cd", positive=True)
        params = (g, cd)
        for i, w in enumerate((u, v), 1):
            eqs[i] = eqs[i].subs(f, 0) + cd * s.sqrt(u * u + v * v) * w / h
    z, fields, polys = point_rows(spec, eqs, params, names)
    atoms = fields + [a.diff(b) for a in fields for b in z]
    rows = [row for poly in polys for row in poly.coeffs()]
    (solution,) = s.linsolve(rows, atoms)
    sub = dict(zip(atoms, solution))
    t, x, y, h, u, v, B, *_ = z
    T, X, Y, H, U, L, Z, *extra = fields
    # Check only the consequences used in the proof, including all dependencies.
    constraints = [
        a.diff(b)
        for a, allowed in [
            (T, [t]),
            (X, [x] if exchange else [x, y]),
            (Y, [y] if exchange else [x, y]),
            (Z, [x, y, B]),
        ]
        for b in z
        if b not in allowed
    ]
    a, b = T.diff(t), X.diff(x)
    c = b - a
    constraints += [H - 2 * h * c, H.diff(h) - Z.diff(B), H.diff(x) + Z.diff(x), H.diff(y) + Z.diff(y)]
    if exchange:
        (A,) = extra
        constraints += [
            X - x * c,
            Y.diff(y) - a,
            Z - 2 * B * c,
            A - 2 * z[-1] * c,
            U - u * c,
            L - v * c,
            Z.diff(B) - 2 * b + a,
        ]
    else:
        d = Y.diff(x)
        constraints += [
            Y.diff(y) - b,
            X.diff(y) + d,
            U - c * u + d * v,
            L - c * v - d * u,
            Z.diff(B) - (b if shields else 2 * b - a),
        ]
    check(*(expr.xreplace(sub) for expr in constraints))
    return dict(rows=len(rows), first_jet_slots=len(atoms), consequences=len(constraints))


def scaling(spec, weights):
    """Full equations, including all diffusions. Compare with each time weight."""
    j = spec.jets
    field = [w * z for w, z in zip(weights, j.independent + j.dependent)]
    actions = j.act_on_system(spec.equations, field)
    field_weights = weights[len(j.independent) :]
    return [
        s.expand(action - weight * eq)
        for action, weight, eq in zip(actions, field_weights, spec.equations)
    ]


def full_checks():
    cart, polar, exch = planar_e2_spec(), polar_e2_spec(), exchange_spec()
    result = {}
    for spec, weights in [(cart, (0, 1, 1, 2, 1, 1, 2)), (polar, (0, 1, 0, 2, 1, 1, 2))]:
        m = spec.parameters[-1]
        *water, bed = scaling(spec, weights)
        flux_div = spec.equations[-1] - spec.principal[-1]
        check(*water, bed - (m - 3) * flux_div)
        result[spec.name] = "bed defect (m-3) div(q_b)"
    Da = exch.parameters[-1]
    *other, defect = scaling(exch, (0, 1, 0, 2, 1, 1, 2, 2))
    diffusion = exch.equations[-1].coeff(Da) * Da
    check(*other, defect + 2 * diffusion)
    if not diffusion:
        raise ArithmeticError("missing suspended diffusion")
    result["E_exch"] = "defect -2 times suspended diffusion residual"
    # At a flat bed with v=0, u>0 and only u_x nonzero, q_x=C*(d*u**2-tc)**(3/2).
    # Under t,x,u -> lambda*t,lambda**2*x,lambda*u, the required flux weight is 3.
    u, d, tc = s.symbols("u d tc", positive=True)
    excess = d * u * u - tc
    flux = excess ** s.Rational(3, 2)
    check(s.diff(u * flux.diff(u) - 3 * flux, u) - 3 * tc * d * u / s.sqrt(excess))
    result["Shields"] = "active flux defect derivative 3*tc*d*u/sqrt(excess) per unit prefactor"
    return result


def one_dimensional():
    e = euler_spec()
    g, K, m = e.parameters
    z, (T, X, *_), rows = point_rows(e, e.equations, (), "TXHUZ")
    t, x, h, u, B = z
    hx, ux, bx = [e.jets.jet(i, 0, 1) for i in range(3)]
    q = K * m * u ** (m - 1)
    check(
        rows[0].coeff_monomial(bx**2) - g * h * T.diff(B),
        rows[0].coeff_monomial(ux * bx) - h * (2 * u * T.diff(B) - X.diff(B)),
        rows[1].coeff_monomial(bx**2) - g * (-g * T.diff(u) + u * T.diff(B) - X.diff(B)),
        rows[2].coeff_monomial(hx**2) - g * q * T.diff(h),
        rows[2].coeff_monomial(hx * ux) + q * X.diff(h),
        rows[2].coeff_monomial(bx**2) - g * (q * T.diff(B) + X.diff(u)),
    )
    with contextlib.redirect_stdout(io.StringIO()):
        lie_witnesses()
    out = {"E1": "six projectability coefficients and trace witnesses"}
    for name in ("P", "M"):
        spec = scalar_spec(name)
        check(spec.shell_certificate()["determinant_on_shell"] - spec.jets.jet(0, 0, 1))
        # Link the independent uniform-row proof to the live third-order operator.
        p, q, g, k = scalar.p, scalar.q, scalar.g, scalar.k
        amp = q * scalar.a - g * scalar.c / q**2
        delta = scalar.D(amp, 0) - g * scalar.m * k * scalar.D(p ** (scalar.m - 1) * scalar.b / q, 1)
        if name == "M":
            delta -= scalar.D(p * amp / q, 1)
        rename = {spec.jets.jet(0, *idx): jet for idx, jet in scalar.J.items()}
        check(spec.equations[0].xreplace(rename) - delta)
        cert = scalar.verify_uniform_rows("P" if name == "P" else "L")
        out[name] = dict(groups=cert["group_count"], terms=cert["term_count"])
    return out


def audit():
    if not __debug__:
        raise RuntimeError("Run without -O for certificate assertions")
    return dict(
        one_dimensional=one_dimensional(),
        shared_necessary_rows=dict(
            E2_planar=necessity(planar_e2_spec()),
            E_exch=necessity(exchange_spec()),
            Shields=necessity(planar_e2_spec(), True),
        ),
        full_dilation_checks=full_checks(),
    )


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2))
