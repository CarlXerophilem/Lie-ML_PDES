"""Batch P0.2: Nuisance-projected identifiability analysis, profile sweeps, and pre-unblinding bounds."""

from __future__ import annotations

import numpy as np


def nuisance_projected_information(
    S_theta: np.ndarray,
    S_lambda: np.ndarray | None = None,
    col_scales: np.ndarray | None = None,
    rcond: float = 1e-12,
) -> dict:
    """Compute S_perp = (I - S_lambda S_lambda^+) S_theta and I_eff = S_perp^T S_perp via QR/SVD.

    Never counts regularization curvature as measurement information.
    """
    St = np.asarray(S_theta, dtype=float)
    if col_scales is not None:
        St = St * np.asarray(col_scales, dtype=float)[None, :]
    if S_lambda is not None and S_lambda.size > 0:
        Sl = np.asarray(S_lambda, dtype=float)
        U, singular, _ = np.linalg.svd(Sl, full_matrices=False)
        Q_lam = U[:, singular > rcond * singular[0]]
        S_perp = St - Q_lam @ (Q_lam.T @ St)
    else:
        S_perp = St

    I_eff = S_perp.T @ S_perp
    _, svals, Vt = np.linalg.svd(S_perp, full_matrices=St.shape[0] < St.shape[1])
    tol = rcond * max(S_perp.shape) * np.linalg.norm(St, 2)
    eff_rank = int(np.sum(svals > tol))
    weak_dir = Vt[-1].tolist() if len(Vt) else []
    min_sv = float(svals[-1]) if len(svals) == St.shape[1] else 0.0

    return {
        "effective_rank": eff_rank,
        "param_dim": St.shape[1],
        "full_col_rank": bool(eff_rank == St.shape[1]),
        "singular_values": [float(v) for v in svals],
        "min_singular_value": min_sv,
        "weak_direction": weak_dir,
        "I_eff": I_eff.tolist(),
    }


def profile_likelihood_sweep(
    loss_fn,
    theta_hat: np.ndarray,
    weak_dir: np.ndarray,
    alphas: np.ndarray,
) -> dict:
    """Sweep along weak singular direction to detect non-identifiable flat manifolds."""
    th = np.asarray(theta_hat, dtype=float)
    d = np.asarray(weak_dir, dtype=float)
    d = d / max(float(np.linalg.norm(d)), 1e-12)
    vals = [float(loss_fn(th + float(a) * d)) for a in alphas]
    base = float(loss_fn(th))
    return {
        "base_loss": base,
        "alphas": [float(a) for a in alphas],
        "profile_losses": vals,
        "max_increase": float(max(vals) - base),
    }


def pre_unblinding_separation(
    predictions_1: np.ndarray,
    predictions_2: np.ndarray,
    L_star: np.ndarray | None,
    eps_1: float,
    eps_2: float,
) -> dict:
    """Compute sampled upper bound on d_* = inf ||L_*(mu_1 - mu_2)||_2 before unblinding.

    By triangle inequality, d_* > eps_1 + eps_2 certifies no reading can satisfy both budgets.
    """
    P1 = np.atleast_2d(np.asarray(predictions_1, dtype=float))
    P2 = np.atleast_2d(np.asarray(predictions_2, dtype=float))
    if P1.shape[1] != P2.shape[1] or min(eps_1, eps_2) < 0 or not np.isfinite(eps_1 + eps_2):
        raise ValueError("invalid observation dimensions or budgets")
    if L_star is not None:
        P1 = P1 @ L_star.T
        P2 = P2 @ L_star.T
    # Pairwise distances across allowed nuisance/initial-state draws
    dists = np.linalg.norm(P1[:, None, :] - P2[None, :, :], axis=2)
    d_upper = float(np.min(dists))
    budget_sum = float(eps_1 + eps_2)
    if not np.isfinite(dists).all():
        raise ValueError("nonfinite prediction")
    fixed = len(P1) == len(P2) == 1
    return {
        "d_star_upper_bound": d_upper,
        "budget_sum": budget_sum,
        "distinguishable_by_triangle_ineq": bool(fixed and d_upper > budget_sum),
        "evidence_note": "fixed_pair" if fixed else "finite_search_upper_bound_only",
    }
