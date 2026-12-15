"""Fixed-feature neural fluxes and bounded multiple shooting for the synthetic check."""

from __future__ import annotations

import numpy as np


class FeatureFlux:
    """Restricted moving-frame network with fixed tanh features and linear skip.

    A, D, C multiply h*w, -h*p, h*Jp respectively. The slope Jacobian
    has symmetric part -h*D*I. Coercivity is checked at evaluation sites.
    """

    scale_periodic = True

    def __init__(self, weights):
        self.weights = np.array(weights, copy=True)
        self.weights.setflags(write=False)
        self.min_nu = np.inf

    def coefficients(self, s):
        a, b, c, d, e, k, l = self.weights
        t = np.tanh(4 * s)
        return a + b * s + c * t, d + e * s, k + l * t

    def __call__(self, h, u, v, bx, by):
        A, D, C = self.coefficients((u * u + v * v) / h)
        return h * (A * u - D * bx - C * by), h * (A * v - D * by + C * bx)

    def section_quotient_q(self, H, V, W, Z):
        return self(H, V, W, 2 * Z, 0.0)[0]

    def cloud_terms(self, h, u, v, bx, by, g):
        """Local Jacobian row-sum step estimate. No stability theorem is assumed."""
        s = (u * u + v * v) / h
        A, D, C = self.coefficients(s)
        nu = h * D
        if not np.isfinite(nu).all() or np.any(nu <= 0):
            raise ValueError("noncoercive learned bed flux")
        self.min_nu = min(self.min_nu, float(np.min(nu)))
        _, b, c, _, e, _, l = self.weights
        dt = 4 * (1 - np.tanh(4 * s) ** 2)
        # Bound the first-order bed row in primitive variables for any unit normal.
        speed, slope = np.hypot(u, v), np.hypot(bx, by)
        linear = np.abs(A) * speed + np.hypot(D, C) * slope
        ds = np.abs(b + c * dt) * speed + np.hypot(e, l * dt) * slope
        bed = linear + s * ds + np.sqrt(2) * (h * np.abs(A) + 2 * speed * ds)
        adv = np.maximum(bed, speed + np.maximum(np.sqrt(2) * h, 2 * g))
        return *self(h, u, v, bx, by), adv, h * np.hypot(D, C)


class SectionFeatures:
    """A separate scalar network, with no extension to off-orbit slopes."""

    def __init__(self, weights):
        self.weights = weights.copy()

    def section_quotient_q(self, H, V, W, Z):
        x = np.stack([H, V, W, Z], axis=-1)
        return self.weights[0] + x @ self.weights[1:5] + np.tanh(4 * x) @ self.weights[5:]


def weak_design(window):
    """Differentiate the weak moments exactly in the seven linear readouts."""
    h, u, v, bx, by, B = (window[k] for k in ("h", "u", "v", "bx", "by", "B"))
    basis = window["basis"]
    w = basis["vol_weight"]

    def moment(value):
        return (value * w).sum(axis=(1, 2, 3)) / w.sum()

    columns = []
    for unit in np.eye(7):
        fx, fy = FeatureFlux(unit)(h, u, v, bx, by)
        columns.append(moment(basis["psi_x"] * fx + basis["psi_y"] * fy))
    return np.column_stack(columns), -moment(basis["psi_t"] * B)


def train_moving_frame_multiple_shooting(
    train_segments,
    weak_windows,
    g,
    f,
    dt,
    steps_per_seg,
    seed=1308225,
    max_iters=160,
    lambda_cont=20.0,
    lambda_weak=5.0,
    lambda_reg=1e-8,
    mode="parent_flux",
):
    """Estimate a fixed-feature neural readout and segment starts jointly.

    No optimizer outcome authorizes PDE export. A converged model is a candidate
    for in-memory validation only. The fixed feature map needs no random seed.
    """
    from scipy.optimize import least_squares
    from .identifiability import nuisance_projected_information

    def reject(reason):
        return dict(
            status="rejected",
            reason=reason,
            converged=False,
            model=None,
            can_export_parent_pde=False,
        )

    if dt <= 0 or steps_per_seg < 1 or lambda_reg < 0 or lambda_cont < 0:
        return reject("invalid_training_request")
    if not train_segments or mode not in ("parent_flux", "quotient_only") or max_iters < 1:
        return reject("invalid_training_request")
    parent = mode == "parent_flux"
    n, network = (7, FeatureFlux) if parent else (9, SectionFeatures)
    evidence = {}
    if parent:
        if not weak_windows or lambda_weak <= 0:
            return reject("missing_weak_observations")
        designs = [weak_design(win) for win in weak_windows]
        X, y = (np.concatenate(items) for items in zip(*designs))
        if not np.isfinite(X).all() or not np.isfinite(y).all():
            return reject("nonfinite_weak_design")
        info = nuisance_projected_information(X, rcond=1e-9)
        # Independent variation of h and B is necessary. Quadrature on a
        # radial field alone can give a spuriously nonzero weak column.
        cross = max(transverse_signal(win) for win in weak_windows)
        if not np.isfinite(cross) or cross <= 1e-8 or not info["full_col_rank"]:
            return reject("insufficient_excitation")
        evidence = dict(
            weak_rank=info["effective_rank"],
            weak_columns=n,
            min_singular_value=info["min_singular_value"],
            cross_rms=cross,
        )

    starts = np.stack([s["a0_init"] for s in train_segments])
    observed = np.stack([s["y_obs"] for s in train_segments])
    scale = np.array([s.get("L_scale", 1.0) for s in train_segments])[:, None, None]
    ids = {(s["group_id"], s["seg_idx"]): i for i, s in enumerate(train_segments)}
    pairs = [(i, ids[g0, j + 1]) for (g0, j), i in ids.items() if (g0, j + 1) in ids]
    if (
        len(ids) != len(starts)
        or observed.shape != (len(starts), steps_per_seg + 1, 4)
        or not np.isfinite(observed).all()
        or not np.all(scale > 0)
    ):
        return reject("invalid_observations")

    def residual(p, penalize=True):
        net = network(p[:n])
        initial = p[n:].reshape(-1, 4)
        trajectory = section_steps(initial, dt, steps_per_seg, g, f, net)
        rows = [((trajectory - observed) * scale).ravel()]
        for i, j in pairs:
            rows.append(np.sqrt(lambda_cont) * (trajectory[i, -1] - initial[j]))
        if parent:
            rows.append(np.sqrt(lambda_weak) * (X @ p[:n] - y))
        if penalize:
            rows.append(np.sqrt(lambda_reg) * p[:n])
        return np.concatenate(rows)

    x0 = np.r_[np.zeros(n), starts.ravel()]
    lower = np.full_like(x0, -np.inf)
    lower[n::4] = 1e-7
    if parent:
        lower[3:5] = 0.0  # nonnegative diffusivity coefficients
    try:
        result = least_squares(
            residual,
            x0,
            bounds=(lower, np.inf),
            max_nfev=max_iters,
            ftol=1e-11,
            xtol=1e-11,
            gtol=1e-10,
        )
        if not result.success or not np.isfinite(result.x).all():
            return reject("optimizer_budget_or_failure")
        raw = residual(result.x, penalize=False)
        if not np.isfinite(raw).all() or np.max(np.abs(raw)) > 0.01:
            return reject("unacceptable_unpenalized_residual")
        if not np.isfinite(result.optimality) or result.optimality > 1e-6:
            return reject("nonstationary_fit")
        from .domain import check_wet

        model = network(result.x[:n])
        fitted = section_steps(result.x[n:].reshape(-1, 4), dt, steps_per_seg, g, f, model)
        check_wet(fitted.transpose(2, 0, 1), g)
        if parent:
            for win in weak_windows:
                check_wet([win[k] for k in ("h", "u", "v", "B")], g)
                model.cloud_terms(*(win[k] for k in ("h", "u", "v", "bx", "by")), g)
    except (ValueError, ArithmeticError, np.linalg.LinAlgError) as exc:
        return reject(f"{type(exc).__name__}: {exc}")
    return dict(
        status="accepted",
        reason="candidate_for_validation",
        converged=True,
        final_loss=float(raw @ raw),
        mode=mode,
        model=model,
        evidence=evidence,
        can_export_parent_pde=False,
    )


def transverse_signal(win):
    bx, by = win["bx"], win["by"]
    if "hx" not in win or "hy" not in win:
        return 0.0
    det = win["hy"] * bx - win["hx"] * by
    return float(np.sqrt(np.mean(det**2)))


def section_steps(initial, dt, steps, g, f, net):
    def rhs(a):
        H, V, W, Z = a.T
        q = net.section_quotient_q(H, V, W, Z)
        return np.column_stack(
            (-4 * H * V, -V * V + W * W - 2 * g * (H + Z) + f * W, -2 * V * W - f * V, -4 * q)
        )

    values = [initial]
    for _ in range(steps):
        a = values[-1]
        k1 = rhs(a)
        k2 = rhs(a + dt * k1 / 2)
        k3 = rhs(a + dt * k2 / 2)
        k4 = rhs(a + dt * k3)
        values.append(a + dt * (k1 + 2 * k2 + 2 * k3 + k4) / 6)
    return np.stack(values, axis=1)
