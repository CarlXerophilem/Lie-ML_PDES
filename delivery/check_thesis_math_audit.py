"""Read-only witnesses for thesis_math_audit.md. Run with Python and SymPy."""

from __future__ import annotations

from decimal import Decimal
from fractions import Fraction as F
from hashlib import sha256
import json
from pathlib import Path
import re
from statistics import mean, median

import sympy as s

DELIVERY = Path(__file__).resolve().parent
ROOT = DELIVERY.parent
FROZEN = "7774cfc292cefe9dbd1a20f4c2cf0f5c3359719d4961adad83caedec0378020a"


def receipt(relative):
    return json.loads((DELIVERY / "logs" / relative).read_text(encoding="utf-8"), parse_float=Decimal)


def zero(expr):
    assert s.simplify(expr) == 0, expr


def lie_witnesses():
    t, x, y, a, eps = s.symbols("t x y a epsilon", real=True)
    # Invariance under time translation is not the PDE u_t + u_x = 0.
    U = x
    assert s.diff(U, t) == 0 and s.diff(U, t) + s.diff(U, x) == 1
    # Formal first jets of u_x=0, u_y=xu need not be jets of local solutions.
    assert s.diff(x * a, x) - 0 == a
    assert s.diff(s.exp(eps * x) * a, eps, x).subs(eps, 0) == a

    u, h, g, q = s.symbols("u h g q", positive=True)
    A = s.Matrix([[u, h, 0], [g, u, g], [0, q, 0]])
    B = u / g * A**2 - u * u / g * A - q * u * s.eye(3)
    J = s.Matrix(3, 3, s.symbols("J:9"))
    C = A * J - J * A
    for v in [s.trace(C), u * s.trace(A * C), s.trace(B * C)]:
        zero(v)
    assert (u * A)[0, 1] == h * u and s.expand(B[0, 1]) == h * u**2 / g
    C0 = C.subs({g: 2, u: 1, h: 1, q: 1, **dict(zip(J, s.diag(1, 0, 0)))})
    assert C0 == s.Matrix([[0, -1, 0], [2, 0, 0], [0, 0, 0]])
    assert ((2 - 1) * C0[1, 0], (1 - s.Rational(1, 2)) * C0[1, 0]) == (2, 1)
    assert A.det() == -u * g * q

    m, tt, tx, xt, xx, Eh, Eu = s.symbols("m tau_t tau_x xi_t xi_x eta_h eta_u")
    dA = s.Matrix([[Eu, Eh, 0], [0, Eu, 0], [0, (m - 1) * q * Eu / u, 0]])
    full_C = C + (tt - xx) * A + tx * A**2 - xt * s.eye(3) + dA
    r1, r2, r3 = [s.expand(s.trace(w * full_C)) for w in (s.eye(3), u * A, B)]
    reduced = s.solve([r1, r2], [Eh, Eu], dict=True)[0]
    compat = s.expand((-2 * g * u * r3).subs(reduced))
    zero(compat.coeff(h) + 2 * g * u**2 * (g * m * q * tx + xt))
    zero(
        compat.subs({m: 1, xt: -g * q * tx})
        + 3 * g * g * q * q * tx * u * u
        - 4 * g * q * (tt - xx) * u**3
    )
    zero(compat.subs({tx: 0, xt: 0}) + 2 * g * q * u**3 * (m - 3) * (tt - xx))

    # Same scalar field in P and L; different reconstructed Eulerian beds.
    label = s.Symbol("s", real=True)
    phi = label + t + t * t / 2
    p, q1 = s.diff(phi, t), s.diff(phi, label)
    A1 = q1 * s.diff(phi, t, 2) - g * s.diff(phi, label, 2) / q1**2
    assert (p, q1, A1, s.diff(phi, t, label)) == (1 + t, 1, 1, 0)
    assert s.diff(A1, t) == s.diff(p * A1 / q1, label) == 0
    inv = x - t - t * t / 2
    bed_p = (-label / g).subs(label, inv)
    bed_l = (-phi / g).subs(label, inv)
    zero(s.diff(bed_p, t) - (1 + t) / g)
    zero(s.diff(bed_l, t))

    t0, s0, amp, k = s.symbols("t0 s0 A0 kappa", positive=True)
    wave = amp * s0 ** s.Rational(1, 3) * t0 ** s.Rational(2, 3)
    u0, p0 = s.diff(wave, t0), s.diff(wave, s0)
    at = p0 * s.diff(wave, t0, 2) - g * s.diff(wave, s0, 2) / p0**2
    printed = s.diff(at, t0) - 3 * g * k * s.diff(u0**2 * s.diff(wave, t0, s0) / p0, s0)
    compatible = printed - s.diff(u0 * at / p0, s0)
    for factor, denom, eq in ((12, 81, printed), (4, 27, compatible)):
        zero(
            eq * denom * amp * s0 ** s.Rational(1, 3) * t0 ** s.Rational(5, 3)
            + 4 * ((factor * g * k - 1) * amp**3 + 27 * g)
        )
    print(
        "Lie witnesses: invariance implication, jet realizability, left-nullspace weights (2, 1), P/L beds"
    )


def radial_witnesses():
    r, H = s.symbols("r H", positive=True)
    rstar = {r: 1, H: 1}
    V, W = 1 / (r * H), 1 / r - r  # g=C1=C2=G=1, f=2.
    S = V**2 + W**2
    gamma, C3 = -s.Rational(11, 3), s.Rational(19, 6)
    Q = C3 / r - gamma * r / 2
    D, N = H - V**2, H * (S / r + 2 * W - (6 * V - Q / S))
    zero(D.subs(rstar))
    zero(N.subs(rstar))
    J = s.Matrix([D, N]).jacobian([r, H]).subs(rstar)
    assert J == s.Matrix([[2, 3], [s.Rational(23, 3), 14]]) and J.det() == 5
    assert s.Rational(4, 3) * (6 * (3 - 2) - 2 * (3 + 1)) - gamma == 1  # f=0 margin only.

    # Independent unpinning of C3/G at the degenerate, f=0 anchor (m,k)=(7/2,9).
    t = s.symbols("t", positive=True)
    r1, H1, V1, W1 = t**3, t**-2, t**-1, t**-3
    ag = s.Rational(5, 4)
    gam = 3 * 2**ag
    c3 = gam / 2 + 7 * 2**ag
    S1 = V1**2 + W1**2
    f0 = 3 * H1 * (S1 / r1 - 9 * V1 + (c3 / r1 - gam * r1 / 2) / S1**ag)
    moments = [s.simplify(s.diff(f0, t, j).subs(t, 1)) for j in range(4)]
    assert moments == [0, 0, 0, -4860]  # x=t**3-1, so x^3 coefficient is -4860/162.
    assert F(int(moments[3]), 162) == -30

    hm, hp = s.Rational(1, 2), (s.sqrt(65) - 1) / 4
    zero(hm * hp * (hm + hp) / 2 - 1)
    loss = s.simplify((hp - hm) ** 3 / (4 * hm * hp))
    zero(loss - (671 - 65 * s.sqrt(65)) / 256)
    assert hm < 1 < hp and 671**2 > 65**3
    print(
        "Radial witnesses: invalid rotating f=0 margin (det=5), cubic unpinning (d=-30), entropy loss"
    )


def contraction_constants():
    R = M = F(1, 4)
    a = 1 - R * M
    C = F(3, 24) / a**2 + F(3, 4) * R * (M**2 / a + M / (12 * a**3))
    lip = (
        F(3, 4) * R / (12 * a**3)
        + F(3, 4) * R * (2 * M / a + 1 / (12 * a**3))
        + F(3, 7) * R**2 * (M**2 / a**2 + M / (4 * a**4))
    )
    assert C == F(8611, 54000) < M and lip == F(33547, 236250) < 1
    z, u, v = s.symbols("z u v")
    delta = u + (1 + u) * ((1 - v) ** -3 - 1) + z * (1 + u) / (1 - v) + (2 + u) * z * z
    p = dict.fromkeys((z, u, v), s.Rational(1, 16))
    rad = delta.subs(p)
    assert rad == s.Rational(5092367, 13824000)
    assert (1 - rad) ** -1 < 2
    assert ((s.diff(delta, u) + s.diff(delta, v)).subs(p)) / (1 - rad) ** 2 < 16
    assert min(F(1, 16), F(1, 64), F(1, 32)) == F(1, 64)
    print(f"Contraction arithmetic: Picard radius 1/64, Laurent C={C}, L={lip}")


def numeric_receipt_checks(frozen_tex):
    def d(x):
        return Decimal(x)

    forward = receipt("planar_ml/planar_ode_results.json")
    test = forward["held_out_tuples"]
    assert len(test) == 8
    res = {p["index"]: p["taylor_K16"]["near_0p9_1p1_max_pde_res"] for p in test}
    tmean = mean(p["taylor_K16"]["seconds"] for p in test) * 1000
    worst = max(res, key=res.get)
    assert worst == 4 and f"{res[worst]:.2E}" == "3.46E-4"
    assert f"{res[1]:.2E}" == "2.71E-11" and round(tmean, 1) == d("34.3")
    print(
        f"Table E.1 frozen Taylor: mean {tmean} ms; max {res[worst]} (tuple {worst}); "
        f"median max {median(res.values())}; tuple 1 only {res[1]}"
    )
    stops = receipt("planar_ml/hardening_audit.json")["inward_sonic_stops"]
    slow = max(stops, key=lambda row: row["r_stop"])
    assert len(stops) == 10 and slow["index"] == 29 and slow["split"] == "train"
    assert d("0.81") < slow["r_stop"] < d("0.813")
    print(f"Table C.1: largest recorded monitor radius {slow['r_stop']}, not <= 0.81")
    if frozen_tex is not None:
        rows = re.findall(
            r"(Train|Test) & \$(\d+)\$ & \$(\d+\.\d+)\$ & \$(\d+\.\d+)\$"
            r" & \$(\d+\.\d+)\$ & \$(\d+\.\d+)\$",
            frozen_tex,
        )
        expected = {
            (it["split"].title(), str(it["index"])): tuple(
                round(it[k], 3) for k in ("m", "kappa", "delta", "r_stop")
            )
            for it in stops
        }
        assert {(split, index): tuple(map(d, fields)) for split, index, *fields in rows} == expected

    obs = receipt("data_discovery/observation_only.json")
    assert (
        obs["weights_sha256"]
        == sha256((DELIVERY / "logs/planar_ml/weights_lnn_pinn.npz").read_bytes()).hexdigest()
    )
    fit, hold = obs["fit_radii"], obs["check_midpoints"]
    assert len(fit) == 25 and len(hold) == 24 and set(fit).isdisjoint(hold)
    assert all(abs((a + b) / 2 - c) < d("1e-14") for a, b, c in zip(fit, fit[1:], hold))
    fits = [value for row in obs["records"] for value in row["methods"].values()]
    assert len(fits) == 48 and sum(r["fit_success"] for r in fits) == 46
    for noise, group in obs["by_noise_median"].items():
        for method, agg in group.items():
            outcomes = [r["methods"][method] for r in obs["records"] if r["noise"] == d(noise)]
            for col in ("scaled_param_rms", "midpoint_max_abs_H", "midpoint_max_abs_Z"):
                assert abs(median(p[col] for p in outcomes) - agg[col]) < d("1e-14")
    if frozen_tex is not None:
        rows = frozen_tex.splitlines()[2644:2650]
        for row, (level, method) in zip(
            rows,
            (
                (lv, method)
                for lv in ("0.0", "0.02")
                for method in ("lnn", "cheb_box_center", "cheb_lnn_start")
            ),
            strict=True,
        ):
            values = re.findall(r"\$([^\$]+)\$", row)[1:]
            assert len(values) == 3
            for cell, col in zip(
                values, ("scaled_param_rms", "midpoint_max_abs_H", "midpoint_max_abs_Z"), strict=True
            ):
                given = d(re.sub(r"\\times10\^\{(-?\d+)\}", r"E\1", cell))
                rounded = obs["by_noise_median"][level][method][col].quantize(given)
                assert given == rounded, (row, given, rounded)

    flume = receipt("future_work/flume.json")
    upstream = flume["experiments"]["upstream"]
    for fold in upstream["folds"]:
        assert set(fold["train_keys"]).isdisjoint(p["key"] for p in fold["predictions"])
    mass = upstream["pooled_mass_metrics"]
    assert [round(mass[m]["rmse_log"], 3) for m in ("power", "threshold_hybrid")] == [
        d("0.604"),
        d("0.611"),
    ]
    strict = flume["legacy_misaligned_sensitivity"]["historical_in_sample"]["strict"]
    assert (round(strict["beta"], 3), round(strict["r2_log"], 3)) == (d("1.614"), d("0.336"))
    maps = receipt("future_work/dambreak.json")["equal_map_mean_scores"]
    assert [round(maps[m]["rmse_mm"], 3) for m in ("ridge", "persistence")] == [d("4.395"), d("4.548")]
    assert sorted(round(v["rmse_mm"], 3) for k, v in maps.items() if k.startswith("tanh")) == [
        d("4.561"),
        d("4.568"),
        d("4.580"),
    ]
    print(
        "Receipt-only check: sonic rows, observation medians, fit/holdout disjointness, flume and Kinect values"
    )


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("run without -O: audit witness checks use assertions")
    from manuscript import compact_source

    manuscript = compact_source()
    print(f"Source: {manuscript.relative_to(ROOT)}")
    matches = sha256(manuscript.read_bytes()).hexdigest() == FROZEN
    source = manuscript.read_text(encoding="utf-8")
    print(
        "Auditing frozen source."
        if matches
        else "Auditing corrected source; pre-repair witnesses are expected to remain reproducible."
    )
    if not matches:
        # Release bindings; the macro generator independently checks their receipt values.
        for binding in (
            r"\input{figures/planar/numbers_audit.tex}",
            r"$\NumAuditTaylorNearMomentumMax$",
            r"$\NumAuditTaylorBuildMeanMs$\,ms",
            r"\AuditSonicMonitorRows\bottomrule",
            r"\AuditObservationRows\bottomrule",
            r"\AuditHistoricalInverseRows\bottomrule",
            r"\AuditLegacyFlumeRows\bottomrule",
        ):
            assert binding in source, f"missing receipt binding: {binding}"
        for stale in (
            r"$17.7$\,ms",
            r"$2.71\times10^{-11}$",
            r"r_{\rm stop}\le\NumMaxSonicStopR",
            r"|\rho|<10^{-7}",
            r"Q_X=0\implies\mathcal R_{\mathfrak h}[F]=0",
        ):
            assert stale not in source, f"stale audited statement: {stale}"
    lie_witnesses()
    radial_witnesses()
    contraction_constants()
    numeric_receipt_checks(source if matches else None)
