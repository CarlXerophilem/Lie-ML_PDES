"""Compile implicit equations and the point action, without integrating an ODE symbolically."""

from dataclasses import dataclass
from functools import lru_cache

import numpy as np
from scipy.integrate import solve_ivp
import sympy as sp

from lie_reduce.determining import symmetries
from lie_reduce.models import polar_e2_spec
from lie_reduce.multid import reduce_nd
from lie_reduce.validation import check_ivp, finite


class OutsideChart(ArithmeticError):
    """A local reduction cannot safely continue through this state."""


def check_wet(state, g, *, margin=0.04):
    """Use the full speed. This implies a subcritical radial Froude number too."""
    if not np.isfinite(g).all() or np.any(np.asarray(g) <= 0):
        raise OutsideChart("positive finite gravity required")
    h, v, w = finite(np.asarray(state), "state")[:3]
    speed2 = v * v + w * w
    if np.any(h <= 1e-7) or np.any(speed2 <= 1e-10):
        raise OutsideChart("dry or stagnant state")
    gap = 1 - speed2 / (g * h)
    if np.any(gap <= margin):
        raise OutsideChart("subcritical margin exhausted")
    return float(np.min(gap))


def select(basis, spec, motion, datum=0):
    """Find a Lie combination by its action on the base and the bed datum at the origin."""
    constants = sp.symbols(f"a:{len(basis)}")
    field = sp.Matrix(basis).T * sp.Matrix(constants)
    origin = dict.fromkeys(spec.jets.independent + spec.jets.dependent, 0)
    rows = [field[-1].subs(origin) - datum]
    for component, target in zip(field[:3], motion, strict=True):
        rows.extend(sp.Poly(component - target, *origin).coeffs())
    solution = sp.linsolve(rows, constants)
    if not solution or any(c in solution.free_symbols for c in constants):
        raise OutsideChart("requested base action has no unique generator in the point kernel")
    return tuple(field.subs(dict(zip(constants, next(iter(solution)), strict=True))))


@dataclass(frozen=True)
class Operator:
    """Only the verified vector field and action are cached. No trajectories are cached."""

    axis: str
    orders: tuple
    parameters: tuple
    matrix_rhs: object
    lift: object
    certificate: dict

    def system(self, coordinate, state, params):
        if len(params) != len(self.parameters) or len(state) != sum(self.orders):
            raise ValueError("unexpected parameter or state dimension")
        if min(params[:3]) <= 0:
            raise OutsideChart("require positive gravity and transport coefficients")
        if params[3] < 0 or (self.axis == "radius" and params[4] < 1):
            raise OutsideChart("require nonnegative rotation and admissible exponent")
        check_wet(state, params[0])
        if self.axis == "radius" and (coordinate <= 0 or abs(state[1]) <= 1e-6):
            raise OutsideChart("require positive radius and nonzero radial discharge")
        A, b = self.matrix_rhs(coordinate, *state, *params)
        A = finite(np.array(A, dtype=float), "principal matrix")
        b = finite(np.array(b, dtype=float), "right-hand side")
        return A, b

    def rhs(self, coordinate, state, params):
        A, b = self.system(coordinate, state, params)
        if np.linalg.cond(A) > 1e9:
            raise OutsideChart("near-singular principal matrix")
        highest = np.linalg.solve(A, b)
        if max(self.orders) == 1:
            return highest
        # The lower jets are coordinates in the first-order system.
        second = np.flatnonzero(np.array(self.orders) == 2)
        result = np.r_[highest, highest[second]]
        result[second] = state[len(self.orders) :]
        return result

    def integrate(self, grid, state, params, *, method="DOP853", rtol=2e-10):
        grid = np.asarray(grid, dtype=float)
        if (
            grid.ndim != 1
            or grid.size < 2
            or not np.isfinite(grid).all()
            or not np.all(np.diff(grid) > 0)
        ):
            raise ValueError("expected increasing integration coordinates")
        result = solve_ivp(
            self.rhs,
            (grid[0], grid[-1]),
            state,
            args=(tuple(params),),
            t_eval=grid,
            method=method,
            rtol=rtol,
            atol=rtol * 0.01,
        )
        check_ivp(result, f"{method} on the {self.axis} chart", samples=grid.size)
        check_wet(result.y, params[0])
        return result.y


def compile_system(spec, fields, axis, extra=()):
    """Lower a verified order-one/two system to a guarded numerical mass-matrix solve."""
    reduction = reduce_nd(spec, fields, eliminate=False)
    if reduction.status != "verified":
        raise OutsideChart(reduction.reason)
    proof = reduction.checks
    for item in ("chart_jacobian", "weight_determinant"):
        if proof[item]["status"] != "proved_nonzero":
            raise OutsideChart(f"unresolved {item}")
    graph, equations = reduction.graph, reduction.equations
    z, profiles = graph.z, graph.profiles
    if graph.base[0 if axis == "time" else 1] != z:
        raise OutsideChart("section has the wrong independent coordinate")
    orders = tuple(
        max(
            (
                int(d.derivative_count)
                for eq in equations
                for d in eq.atoms(sp.Derivative)
                if d.expr == p
            ),
            default=0,
        )
        for p in profiles
    )
    if any(n not in (1, 2) for n in orders):
        raise OutsideChart("unsupported differential order")
    leading = [p.diff(z, n) for p, n in zip(profiles, orders, strict=True)]
    A, b = sp.linear_eq_to_matrix(equations, leading)
    if A.rows != A.cols or sp.simplify(A.det()) == 0:
        raise OutsideChart("singular principal system")
    variables = (*profiles, *(p.diff(z) for p, n in zip(profiles, orders, strict=True) if n == 2))
    parameters = (*spec.parameters, *extra)
    dummy = sp.symbols(f"state:{len(variables)}")
    replace = dict(zip(variables, dummy, strict=True))

    def compile_fn(args, expr):
        return sp.lambdify(args, expr, "numpy", cse=True, docstring_limit=0)

    matrix_rhs = compile_fn(
        (z, *dummy, *parameters), (A.xreplace(replace).tolist(), list(b.xreplace(replace)))
    )
    action = compile_fn(
        (*graph.orbit, *dummy[: len(profiles)], *extra), tuple(p.xreplace(replace) for p in graph.lifts)
    )

    def lift(coord, angle, displacement, state, *coefficients):
        values = action(coord, angle, displacement, *state[:4], *coefficients)
        return np.stack(np.broadcast_arrays(*values, coord, angle, displacement)[: len(profiles)])

    checks = {k: proof[k] for k in ("base_orbit_rank", "subalgebra", "on_shell", "invariant_surface")}
    checks.update(transverse=True, invertible_weight=True, full_pullback=True)
    return Operator(axis, orders, tuple(map(str, parameters)), matrix_rhs, lift, checks)


@lru_cache(maxsize=1)
def time_operator():
    """Discover the affine polar point kernel. Keep time as the quotient coordinate."""
    spec = polar_e2_spec(3)
    discovery = symmetries(spec, degree=1)
    basis = discovery["basis"]
    r = spec.jets.independent[1]
    angle = select(basis, spec, (0, 0, 1))
    scale = select(basis, spec, (0, r, 0))
    op = compile_system(spec, (angle, scale), "time")
    op.certificate.update(affine_dimension=len(basis), determining_rank=discovery["rank"])
    return op


@lru_cache(maxsize=1)
def radial_operator():
    """Directly verify the rotation and time/bed translation for a free exponent."""
    spec = polar_e2_spec()
    c = sp.Symbol("c", real=True)
    fields = ((0, 0, 1, 0, 0, 0, 0), (1, 0, 0, 0, 0, 0, c))
    return compile_system(spec, fields, "radius", (c,))
