"""Wet rectangular Saint-Venant–Exner FV audit; SI units, NumPy only."""

from __future__ import annotations

import argparse
from dataclasses import asdict, dataclass
import hashlib
import json
from pathlib import Path
import platform
from typing import Callable

import numpy as np
from numpy.typing import NDArray

Array = NDArray[np.float64]
Source = Callable[[float], Array]
COMPONENTS = ("h_m", "hu_m2_s", "hv_m2_s", "bed_m")
LX, LY = 4.0, 3.0


@dataclass(frozen=True)
class Params:
    g: float = 9.81
    porosity: float = 0.40
    drag: float = 0.008
    density_ratio: float = 2.65
    grain_m: float = 0.0015
    theta_critical: float = 0.047
    bedload_coeff: float = 8.0
    slope_coeff: float = 3.0

    def __post_init__(self) -> None:
        if not all(np.isfinite(list(asdict(self).values()))):
            raise ValueError("nonfinite parameters")
        if not (
            self.g > 0
            and 0 <= self.porosity < 1
            and self.drag > 0
            and self.density_ratio > 1
            and self.grain_m > 0
            and self.theta_critical > 0
            and self.bedload_coeff > 0
            and self.slope_coeff >= 0
        ):
            raise ValueError("parameters outside model domain")

    @property
    def solids(self) -> float:
        return 1 - self.porosity

    @property
    def shields_factor(self) -> float:
        return self.drag / ((self.density_ratio - 1) * self.g * self.grain_m)

    @property
    def mobility_scale(self) -> float:
        return self.bedload_coeff * np.sqrt((self.density_ratio - 1) * self.g * self.grain_m**3)


def mobility(w: Array, p: Params) -> tuple[Array, Array]:
    """Return solid transport magnitude M and its velocity direction (zero if inactive)."""
    speed2 = np.sum(w * w, axis=-1)
    excess = np.maximum(p.shields_factor * speed2 - p.theta_critical, 0.0)
    mag = p.mobility_scale * excess**1.5
    direction = np.divide(
        w, np.sqrt(speed2)[..., None], out=np.zeros_like(w), where=(mag > 0)[..., None]
    )
    return mag, direction


def mirrored(a: Array, axis: int, flip: int | None = None) -> tuple[Array, Array]:
    """Return left/right cells on every internal and boundary face."""
    b = np.moveaxis(a, axis, 0)
    lower, upper = b[:1].copy(), b[-1:].copy()
    if flip is not None:
        lower[..., flip] *= -1
        upper[..., flip] *= -1
    return (
        np.moveaxis(np.concatenate((lower, b)), 0, axis),
        np.moveaxis(np.concatenate((b, upper)), 0, axis),
    )


def diffusive_sediment_flux(bed: Array, mag: Array, axis: int, delta: float, beta: float) -> Array:
    bl, br = mirrored(bed, axis)
    ml, mr = mirrored(mag, axis)
    return -beta * (ml + mr) / 2 * (br - bl) / delta


def hydro_faces(q: Array, axis: int, p: Params) -> tuple[Array, Array, float]:
    """Return two corrected face fluxes (one for each cell) and max LF speed."""
    ql, qr = mirrored(q, axis, 1 + axis)
    bed = np.maximum(ql[..., 3], qr[..., 3])
    wl, wr = ql[..., 1:3] / ql[..., 0, None], qr[..., 1:3] / qr[..., 0, None]
    hl = np.maximum(0.0, (ql[..., 0] + ql[..., 3]) - bed)
    hr = np.maximum(0.0, (qr[..., 0] + qr[..., 3]) - bed)
    # Upper bound uses original depths, which also bounds |un| at reconstructed dry faces.
    a = np.maximum(
        np.abs(wl[..., axis]) + np.sqrt(p.g * ql[..., 0]),
        np.abs(wr[..., axis]) + np.sqrt(p.g * qr[..., 0]),
    )

    def state_flux(h: Array, w: Array) -> tuple[Array, Array]:
        uc = np.concatenate((h[..., None], h[..., None] * w), axis=-1)
        flux = w[..., axis, None] * uc
        flux[..., 1 + axis] += p.g / 2 * h**2
        return uc, flux

    ul, fl = state_flux(hl, wl)
    ur, fr = state_flux(hr, wr)
    base = (fl + fr - a[..., None] * (ur - ul)) / 2
    # Mirroring already gives zero normal mass flux; set it explicitly at walls.
    np.moveaxis(base, axis, 0)[[0, -1], ..., 0] = 0
    f_l, f_r = base.copy(), base.copy()
    f_l[..., 1 + axis] += p.g / 2 * (ql[..., 0] ** 2 - hl**2)
    f_r[..., 1 + axis] += p.g / 2 * (qr[..., 0] ** 2 - hr**2)
    return f_l, f_r, float(a.max())


def face_contribution(left: Array, right: Array, axis: int, delta: float) -> Array:
    # The cell's upper face uses the correction on its left; lower uses its right.
    diff = np.moveaxis(left, axis, 0)[1:] - np.moveaxis(right, axis, 0)[:-1]
    return np.moveaxis(-diff / delta, 0, axis)


def drag_step(q: Array, dt: float, p: Params) -> None:
    """Exact quadratic-drag substep at fixed h and B; modifies q in place."""
    m = q[..., 1:3]
    q[..., 1:3] = m / (1 + dt * p.drag * np.linalg.norm(m, axis=-1)[..., None] / q[..., 0, None] ** 2)


def simulate(
    q0: Array,
    dx: float,
    dy: float,
    end: float,
    p: Params,
    cfl: float = 0.35,
    source: Source | None = None,
) -> tuple[Array, dict]:
    """First-order split FV time evolution, on a strictly wet cell domain."""
    q = np.array(q0, dtype=float, copy=True)
    if (
        q.ndim != 3
        or q.shape[-1] != 4
        or min(q.shape[:2]) < 2
        or not np.all(np.isfinite(q))
        or np.min(q[..., 0]) <= 0
    ):
        raise ValueError("expected finite, strictly wet (nx, ny, 4) initial cells")
    if not np.all(np.isfinite([dx, dy, end, cfl])) or min(dx, dy, end) <= 0 or not 0 < cfl <= 1:
        raise ValueError("invalid grid, horizon or CFL")

    def volume(qv: Array) -> Array:
        return dx * dy * np.array([qv[..., 0].sum(), p.solids * qv[..., 3].sum()])

    t, steps, dt_min, dt_max = 0.0, 0, np.inf, 0.0
    balance = volume(q)
    source_volume = np.zeros(2)
    budget_defect = np.zeros(2)
    min_h, max_froude = float(q[..., 0].min()), 0.0
    max_active, min_active, max_move = 0.0, 1.0, 0.0
    max_cfl_h, max_cfl_d, max_wall_water, max_wall_sediment = 0.0, 0.0, 0.0, 0.0
    while t < end:
        w = q[..., 1:3] / q[..., 0, None]
        max_froude = max(
            max_froude, float(np.max(np.linalg.norm(w, axis=-1) / np.sqrt(p.g * q[..., 0])))
        )
        mag, direction = mobility(w, p)
        adv = mag[..., None] * direction
        rhs = np.zeros_like(q)
        hydro_rate = 0.0
        for axis, delta in enumerate((dx, dy)):
            fl, fr, speed = hydro_faces(q, axis, p)
            rhs[..., :3] += face_contribution(fl, fr, axis, delta)
            hydro_rate += speed / delta
            al, ar = mirrored(adv, axis, axis)
            sediment = (al[..., axis] + ar[..., axis]) / 2
            sediment += diffusive_sediment_flux(q[..., 3], mag, axis, delta, p.slope_coeff)
            water_wall = np.moveaxis(fl[..., 0], axis, 0)[[0, -1]]
            bed_wall = np.moveaxis(sediment, axis, 0)[[0, -1]]
            max_wall_water = max(max_wall_water, float(np.max(np.abs(water_wall))))
            max_wall_sediment = max(max_wall_sediment, float(np.max(np.abs(bed_wall))))
            rhs[..., 3] += face_contribution(sediment, sediment, axis, delta) / p.solids
        diffusion_rate = 2 * p.slope_coeff * float(mag.max()) / p.solids * (dx**-2 + dy**-2)
        source_rate = 0.0
        if source is not None:
            s = source(t)
            if s.shape != q.shape or not np.all(np.isfinite(s)):
                raise ValueError("source must have the finite grid state shape")
            source_rate = float(np.maximum(-s[..., 0] / q[..., 0], 0).max())
            rhs += s
        dt = min(end - t, cfl / (hydro_rate + diffusion_rate + source_rate))
        if steps >= 20_000 or t + dt <= t:
            raise RuntimeError("bounded step budget exhausted or time increment stagnated")
        if source is not None:
            source_volume += dt * volume(s)
        q += dt * rhs
        if not np.all(np.isfinite(q)) or q[..., 0].min() <= 0:
            raise RuntimeError(f"wet/finite state contract failed at t={t + dt:.17g}")
        drag_step(q, dt, p)
        w_after = q[..., 1:3] / q[..., 0, None]
        if not np.all(np.isfinite(w_after)):
            raise RuntimeError("drag update produced nonfinite velocity")
        min_h = min(min_h, float(q[..., 0].min()))
        active = float(np.mean(mag > 0))
        max_active, min_active = max(max_active, active), min(min_active, active)
        max_froude = max(
            max_froude, float(np.max(np.linalg.norm(w_after, axis=-1) / np.sqrt(p.g * q[..., 0])))
        )
        max_move = max(max_move, float(np.max(np.abs(q[..., 3] - q0[..., 3]))))
        max_cfl_h = max(max_cfl_h, dt * (hydro_rate + source_rate))
        max_cfl_d = max(max_cfl_d, dt * diffusion_rate)
        dt_min, dt_max = min(dt_min, dt), max(dt_max, dt)
        budget_defect = np.maximum(budget_defect, np.abs(volume(q) - balance - source_volume))
        t += dt
        steps += 1

    result = dict(
        steps=steps,
        dt_min_s=dt_min,
        dt_max_s=dt_max,
        min_depth_m=min_h,
        max_froude=max_froude,
        min_active_cell_fraction=min_active,
        max_active_cell_fraction=max_active,
        max_bed_change_m=max_move,
        max_hydro_source_cfl=max_cfl_h,
        max_frozen_diffusion_cfl=max_cfl_d,
        initial_water_m3=balance[0],
        initial_solid_bed_m3=balance[1],
        integrated_water_source_m3=source_volume[0],
        integrated_solid_bed_source_m3=source_volume[1],
        max_water_budget_defect_m3=budget_defect[0],
        max_solid_bed_budget_defect_m3=budget_defect[1],
        max_wall_water_flux_m2_s=max_wall_water,
        max_wall_sediment_flux_m2_s=max_wall_sediment,
    )
    return q, result


def grid(n: int) -> tuple[Array, Array, float, float]:
    nx, ny = 4 * n, 3 * n
    dx, dy = LX / nx, LY / ny
    x, y = np.meshgrid((np.arange(nx) + 0.5) * dx, (np.arange(ny) + 0.5) * dy, indexing="ij")
    return x, y, dx, dy


def manufactured(x: Array, y: Array, t: float, p: Params, forcing: bool = False) -> Array:
    """Trigonometric wall-compatible solution, and optional exact continuum forcing."""
    k, l = np.pi / LX, np.pi / LY
    cx, cy, sx, sy = np.cos(k * x), np.cos(l * y), np.sin(k * x), np.sin(l * y)
    c2y, s2y = np.cos(2 * l * y), np.sin(2 * l * y)
    ha, ba = 0.025 * np.cos(1.3 * t), 0.006 * np.sin(1.7 * t)
    ua, va = 0.84 * np.cos(0.7 * t), 0.68 * np.cos(0.5 * t)
    h = 0.35 + ha * cx * cy
    b = 0.12 + 0.030 * cx * cy + ba * cx * c2y
    u, v = ua * sx * cy, va * cx * sy
    if not forcing:
        return np.stack((h, h * u, h * v, b), axis=-1)

    hx, hy, ht = -k * ha * sx * cy, -l * ha * cx * sy, -1.3 * 0.025 * np.sin(1.3 * t) * cx * cy
    bx = -k * sx * (0.030 * cy + ba * c2y)
    by = -l * cx * (0.030 * sy + 2 * ba * s2y)
    lap_b = -(k * k + l * l) * 0.030 * cx * cy - (k * k + 4 * l * l) * ba * cx * c2y
    bt = 1.7 * 0.006 * np.cos(1.7 * t) * cx * c2y
    ux, uy, ut = k * ua * cx * cy, -l * ua * sx * sy, -0.7 * 0.84 * np.sin(0.7 * t) * sx * cy
    vx, vy, vt = -k * va * sx * sy, l * va * cx * cy, -0.5 * 0.68 * np.sin(0.5 * t) * cx * sy
    speed = np.hypot(u, v)
    sh = ht + u * hx + v * hy + h * (ux + vy)
    su = h * (ut + u * ux + v * uy + p.g * (hx + bx)) + u * sh + p.drag * speed * u
    sv = h * (vt + u * vx + v * vy + p.g * (hy + by)) + v * sh + p.drag * speed * v

    # Differentiate the *continuous* transport closure; no discrete FV flux is used here.
    excess = np.maximum(p.shields_factor * (u * u + v * v) - p.theta_critical, 0.0)
    inv_speed = np.divide(1.0, speed, out=np.zeros_like(speed), where=excess > 0)
    mag = p.mobility_scale * excess**1.5
    mx, my = u * ux + v * vx, u * uy + v * vy
    coeff = 3 * p.mobility_scale * np.sqrt(excess) * p.shields_factor
    div_e = (ux + vy) * inv_speed - (u * mx + v * my) * inv_speed**3
    div_qs = coeff * (
        mx * (u * inv_speed - p.slope_coeff * bx) + my * (v * inv_speed - p.slope_coeff * by)
    )
    div_qs += mag * (div_e - p.slope_coeff * lap_b)
    return np.stack((sh, su, sv, bt + div_qs / p.solids), axis=-1)


def average_manufactured(
    x: Array, y: Array, dx: float, dy: float, t: float, p: Params, forcing: bool = False
) -> Array:
    z = 1 / np.sqrt(3)
    return (
        sum(
            manufactured(x + sx * dx * z / 2, y + sy * dy * z / 2, t, p, forcing)
            for sx in (-1, 1)
            for sy in (-1, 1)
        )
        / 4
    )


def lake_test(p: Params) -> dict:
    x, y, dx, dy = grid(5)
    bed = 0.12 + 0.03 * np.cos(np.pi * x / LX) * np.cos(np.pi * y / LY) + 0.04 * (x > LX / 2)
    q0 = np.stack((0.45 - bed, np.zeros_like(x), np.zeros_like(x), bed), axis=-1)
    q, receipt = simulate(q0, dx, dy, 1.20, p)
    receipt["max_abs_state_change"] = dict(zip(COMPONENTS, np.max(np.abs(q - q0), axis=(0, 1))))
    # Negative control: a bed LF viscosity −a[B]/2 even with Q_s=0 spuriously erodes.
    left, right = mirrored(bed, 0)
    bed_lf = -np.sqrt(p.g * np.max(q0[..., 0])) * (right - left) / 2
    receipt["naive_bed_lf_negative_control_max_tendency_m_s"] = float(
        np.max(np.abs(face_contribution(bed_lf, bed_lf, 0, dx)))
    )
    return receipt


def diffusion_test(p: Params) -> list[dict]:
    """Standalone frozen-mobility stencil check, not a solution of the coupled PDE."""
    peak_mobility, end = 0.006, 0.5
    diffusivity = p.slope_coeff * peak_mobility / p.solids
    k, l = 3 * np.pi / LX, 2 * np.pi / LY
    rows = []
    for n in (4, 8, 16):
        x, y, dx, dy = grid(n)
        bed0 = (
            (np.cos(k * x) * np.cos(l * y))
            * np.sinc(k * dx / (2 * np.pi))
            * np.sinc(l * dy / (2 * np.pi))
        )
        bed, mag = bed0.copy(), np.full_like(bed0, peak_mobility)
        rate = 2 * diffusivity * (dx**-2 + dy**-2)
        # Subcycle enough that the test exposes spatial order with negligible time bias.
        steps = max(1, int(np.ceil(end * rate / 0.03)))
        dt = end / steps
        for _ in range(steps):
            change = np.zeros_like(bed)
            for axis, delta in enumerate((dx, dy)):
                flux = diffusive_sediment_flux(bed, mag, axis, delta, p.slope_coeff)
                change += face_contribution(flux, flux, axis, delta) / p.solids
            bed += dt * change
        exact = bed0 * np.exp(-diffusivity * (k * k + l * l) * end)
        rms = float(np.sqrt(np.mean((bed - exact) ** 2)))
        rows.append(
            dict(
                grid=list(bed.shape),
                steps=steps,
                rms_m=rms,
                frozen_diffusion_cfl=dt * rate,
                order_from_previous=np.log2(rows[-1]["rms_m"] / rms) if rows else None,
            )
        )
    return rows


def checks() -> dict:
    p = Params()
    rest = lake_test(p)
    x, y, dx, dy = grid(8)
    q0 = average_manufactured(x, y, dx, dy, 0.0, p)
    q, wet = simulate(q0, dx, dy, 0.50, p)
    q_half, half = simulate(q0, dx, dy, 0.50, p, cfl=0.175)
    wet["half_cfl_run"] = half
    wet["half_cfl_max_abs_difference"] = dict(zip(COMPONENTS, np.max(np.abs(q - q_half), axis=(0, 1))))

    rows = []
    end = 0.50
    for n in (4, 8, 16, 32):
        x, y, dx, dy = grid(n)
        q0 = average_manufactured(x, y, dx, dy, 0.0, p)
        exact = average_manufactured(x, y, dx, dy, end, p)
        q, stats = simulate(
            q0, dx, dy, end, p, source=lambda t: average_manufactured(x, y, dx, dy, t, p, True)
        )
        rms = np.sqrt(np.mean((q - exact) ** 2, axis=(0, 1)))
        order = None if not rows else np.log2(np.array(list(rows[-1]["rms"].values())) / rms)
        rows.append(
            dict(
                grid=list(q.shape[:2]),
                stats=stats,
                rms=dict(zip(COMPONENTS, rms)),
                order_from_previous=None if order is None else dict(zip(COMPONENTS, order)),
            )
        )

    diffusion = diffusion_test(p)
    all_runs = [rest, wet, half] + [row["stats"] for row in rows]
    gates = dict(
        wet_positive=all(r["min_depth_m"] > 0 for r in all_runs),
        wall_fluxes_exactly_zero=all(
            r["max_wall_water_flux_m2_s"] == 0 and r["max_wall_sediment_flux_m2_s"] == 0
            for r in all_runs
        ),
        budgets_close=all(
            r["max_water_budget_defect_m3"] < 1e-12 and r["max_solid_bed_budget_defect_m3"] < 1e-12
            for r in all_runs
        ),
        lake_at_rest=max(rest["max_abs_state_change"].values()) < 1e-13,
        naive_lf_erodes_lake=rest["naive_bed_lf_negative_control_max_tendency_m_s"] > 1e-3,
        unforced_transport_active=wet["max_bed_change_m"] > 1e-6
        and 0 < wet["min_active_cell_fraction"] <= wet["max_active_cell_fraction"] < 1,
        refinement_rms_decreases_all_components=all(
            min(row["order_from_previous"].values()) > 0 for row in rows[1:]
        ),
        frozen_diffusion_refines=all(1.8 < row["order_from_previous"] < 2.3 for row in diffusion[1:]),
        timestep_limits_respected=all(
            r["max_hydro_source_cfl"] <= 0.35 + 1e-14 and r["max_frozen_diffusion_cfl"] <= 0.35 + 1e-14
            for r in all_runs
        ),
    )
    gates = {name: bool(passed) for name, passed in gates.items()}
    return dict(
        track="bounded_wet_ibvp",
        result="pass" if all(gates.values()) else "fail",
        all_external_benchmark_gates_passed=False,
        external_benchmarks={
            "Burger_et_al_FV": "not run: different model and solver",
            "Ersing_Winters_DG": "not run: different model and solver",
        },
        python=platform.python_version(),
        numpy=np.__version__,
        solver_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        parameters=asdict(p),
        domain_m=[LX, LY],
        gates=gates,
        lake_at_rest=rest,
        unforced=wet,
        manufactured=rows,
        standalone_frozen_mobility_diffusion=diffusion,
        scope="Wet rectangular smooth-flow experiment; stepped-bed lake only, no shock, dry, entropy or field certification.",
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, help="write JSON receipt instead of stdout")
    args = parser.parse_args()
    result = checks()
    line = json.dumps(result, indent=2, allow_nan=False) + "\n"
    if args.output is None:
        print(line, end="")
    else:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(line, encoding="utf-8")
    return int(result["result"] != "pass")


if __name__ == "__main__":
    raise SystemExit(main())
