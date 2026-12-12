"""Restricted SVE PDE emitter. Does not accept fitted proxies as physical parameters."""

from __future__ import annotations

import argparse
from dataclasses import asdict, dataclass, fields
import json
from math import isfinite
from pathlib import Path

import sympy as s

T, X, Y = s.symbols("t x y", real=True)
COORDS = (T, X, Y)
H, U, V, B = [s.Function(f)(*COORDS) for f in ("h", "u", "v", "B")]
W = s.Matrix([U, V])
J = s.Matrix([[0, -1], [1, 0]])
I = s.eye(2)
COMMON = ("time_translation", "x_translation", "y_translation", "bed_shift", "rotation")


@dataclass(frozen=True)
class E2:
    g: float
    K: float
    G: float
    m: float
    f: float

    def __post_init__(self):
        check_real(self)
        if min(self.g, self.K, self.G) <= 0 or self.m < 1 or self.f < 0:
            raise ValueError("E2 requires g,K,G>0, m>=1, f>=0")


@dataclass(frozen=True)
class Shields:
    g: float
    Cd: float
    porosity: float
    diameter: float
    density_ratio: float
    threshold: float
    amplitude: float
    slope: float

    def __post_init__(self):
        check_real(self)
        if (
            min(self.g, self.Cd, self.diameter, self.threshold, self.amplitude) <= 0
            or self.slope < 0
            or self.density_ratio <= 1
            or not 0 <= self.porosity < 1
        ):
            raise ValueError("invalid positive Shields parameters, density ratio or porosity")


def check_real(params):
    for field in fields(params):
        value = getattr(params, field.name)
        if type(value) is not int and (type(value) is not float or not isfinite(value)):
            raise ValueError(f"{field.name} must be a finite real number")


def grad(z):
    return s.Matrix([s.diff(z, X), s.diff(z, Y)])


def div(z):
    return s.diff(z[0], X) + s.diff(z[1], Y)


def symbolic_residuals(model, parameters):
    """Equations in smooth interior coordinates; bed diffusion kept in flux form."""
    momentum = H * W
    speed2 = (W.T * W)[0]
    if model == "e2":
        g, K, G, m, f = parameters
        qs = speed2 ** ((m - 1) / 2) * (K * W - G * grad(B))
        bed_capacity = 1
        forcing = f * J * momentum
    elif model == "shields":
        g, Cd, p, d, sr, tc, A, beta = parameters
        base = (sr - 1) * g * d
        excess = Cd * speed2 / base - tc
        active = (
            A * d * s.sqrt(base) * excess ** s.Rational(3, 2) * (W / s.sqrt(speed2) - beta * grad(B))
        )
        # Keep 1/sqrt(speed2) entirely inside the active branch (well-defined at rest).
        qs = active.applyfunc(lambda q: s.Piecewise((q, excess > 0), (0, True)))
        bed_capacity = 1 - p
        forcing = Cd * s.sqrt(speed2) * W
    else:
        raise ValueError(f"unknown kernel: {model}")
    stress = H * W * W.T + g * H**2 * I / 2
    mass = s.diff(H, T) + div(momentum)
    mom = (
        momentum.diff(T) + s.Matrix([div(stress.row(i)) for i in range(2)]) + g * H * grad(B) + forcing
    )
    bed_time = bed_capacity * s.diff(B, T)
    return mass, mom, bed_time, qs


def emit(model: str, config: dict, boundary: str = "interior") -> dict:
    """Emit a template instance, not an identified or calibrated equation."""
    classes = {"e2": E2, "shields": Shields}
    if model not in classes:
        raise ValueError(f"unknown kernel: {model}")
    if boundary not in ("interior", "open_annulus", "closed_rectangle"):
        raise ValueError("unknown boundary chart")
    if boundary == "open_annulus" and model != "e2":
        raise ValueError("annular quotient only implemented for E2")
    if boundary == "closed_rectangle" and model != "shields":
        raise ValueError("closed-wall contract attached only to the Shields candidate")
    if not isinstance(config, dict):
        raise ValueError("parameters must be a JSON object")
    params = classes[model](**config)
    p = [s.Rational(str(getattr(params, f.name))) for f in fields(params)]
    mass, mom, bed_time, qs = symbolic_residuals(model, p)
    return {
        "schema": "lie-sve-kernel/1",
        "model": model,
        "parameters": asdict(params),
        "provenance": "manual_template_parameters",
        "field_calibrated": False,
        "boundary_chart": boundary,
        "interior_shared_affine_generators": list(COMMON),
        "boundary_geometry_compatible_candidates": {
            "interior": list(COMMON),
            "open_annulus": ["time_translation", "bed_shift", "rotation"],
            "closed_rectangle": ["time_translation", "bed_shift"],
        }[boundary],
        "boundary_qualification": "Compatible with geometry and homogeneous laws; fixed initial or forcing data can break these.",
        "closure_specific_point_symmetries": (
            ["cubic_dilation_interior"] if model == "e2" and params.m == 3 else []
        ),
        "annular_reduction": (
            {
                "subalgebra": ["rotation", "d_dt+c*d_dB"],
                "base_rank": 2,
                "point_rank": 2,
                "transversal": "t=0,y=0,x>0 (local polar chart)",
                "extra_conditions": "r>0,h>0,|w|>0,C1!=0; sonic graph has separate gates",
            }
            if boundary == "open_annulus"
            else None
        ),
        "admitted_state": "h>0, |w|>0" if model == "e2" else "h>0, including rest",
        "wall_laws": (
            ["w dot n = 0", "Q_s dot n = 0", "use d_n B = 0 on active faces"]
            if boundary == "closed_rectangle"
            else []
        ),
        "smooth_conservative_water_equations_latex": [s.latex(mass), *map(s.latex, mom)],
        "bed_time_latex": s.latex(bed_time),
        "bed_flux_latex": list(map(s.latex, qs)),
        "bed_equation": "bed_time + div(bed_flux)=0",
        "stability_scope": (
            "uniform flat-bed moving-base linear L2 bound for f=0; not annular or nonlinear stability"
            if model == "e2" and params.f == 0
            else (
                "not certified by the Fourier result for f!=0"
                if model == "e2"
                else "bounded wet finite-volume tests are separate; no active-bed PDE stability certification"
            )
        ),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", choices=("e2", "shields"))
    parser.add_argument("config", type=Path, help="JSON object containing only closure parameters")
    parser.add_argument(
        "--boundary", choices=("interior", "open_annulus", "closed_rectangle"), default="interior"
    )
    args = parser.parse_args()
    try:
        config = json.loads(args.config.read_text(encoding="utf-8-sig"))
        doc = emit(args.model, config, args.boundary)
    except (TypeError, ValueError, OSError) as exc:
        parser.error(str(exc))
    print(json.dumps(doc, indent=2))


if __name__ == "__main__":
    main()
