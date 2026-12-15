"""Compactly supported weak-form balance residuals (W_h, W_m, W_B) on interior space-time windows."""
from __future__ import annotations

import numpy as np
import torch


def build_interior_test_basis(
    xi_grid: np.ndarray,
    th_grid: np.ndarray,
    t_grid: np.ndarray,
    n_modes: int = 4,
) -> dict[str, np.ndarray]:
    """Construct C_c^infty-like sin^2-enveloped interior test functions and physical area-weighted derivatives.

    Note: Physical area element on (xi = log r, theta) is r^2 dxi dtheta = exp(2*xi) dxi dtheta.
    """
    XI, TH, TT = np.meshgrid(xi_grid, th_grid, t_grid, indexing='ij')
    L_xi = float(xi_grid[-1] - xi_grid[0])
    L_th = float(th_grid[-1] - th_grid[0])
    T_span = float(t_grid[-1] - t_grid[0])
    dxi = float(xi_grid[1] - xi_grid[0])
    dth = float(th_grid[1] - th_grid[0])
    dt = float(t_grid[1] - t_grid[0])

    ux = (XI - xi_grid[0]) / L_xi
    uth = (TH - th_grid[0]) / L_th
    ut = (TT - t_grid[0]) / T_span

    ex = np.sin(np.pi * ux) ** 2
    eth = np.sin(np.pi * uth) ** 2
    et = np.sin(np.pi * ut) ** 2

    dex = 2.0 * np.sin(np.pi * ux) * np.cos(np.pi * ux) * (np.pi / L_xi)
    deth = 2.0 * np.sin(np.pi * uth) * np.cos(np.pi * uth) * (np.pi / L_th)
    det = 2.0 * np.sin(np.pi * ut) * np.cos(np.pi * ut) * (np.pi / T_span)

    R = np.exp(XI)
    cos_th = np.cos(TH)
    sin_th = np.sin(TH)
    # Physical volume element r^2 dxi dtheta dt
    vol_weight = (R ** 2) * dxi * dth * dt

    psi_list, psi_t_list, psi_x_list, psi_y_list = [], [], [], []
    mode_tuples = [
        (kx, kth, kt)
        for kt in range(2)
        for kx in range(7)
        for kth in range(7)
    ]
    if n_modes > len(mode_tuples):
        raise ValueError(f'n_modes={n_modes} exceeds {len(mode_tuples)} low-frequency 3D modes')
    for kx, kth, kt in mode_tuples[:n_modes]:
        mx = np.cos(kx * np.pi * ux)
        mth = np.cos(kth * np.pi * uth)
        mt = np.cos(kt * np.pi * ut)
        dmx = -(kx * np.pi / L_xi) * np.sin(kx * np.pi * ux)
        dmth = -(kth * np.pi / L_th) * np.sin(kth * np.pi * uth)
        dmt = -(kt * np.pi / T_span) * np.sin(kt * np.pi * ut)

        psi = (ex * mx) * (eth * mth) * (et * mt)
        psi_t = (ex * mx) * (eth * mth) * (det * mt + et * dmt)
        dpsi_xi = (dex * mx + ex * dmx) * (eth * mth) * (et * mt)
        dpsi_th = (ex * mx) * (deth * mth + eth * dmth) * (et * mt)
        # Convert (xi, theta) derivatives back to Cartesian (x, y) via chain rule
        dpsi_r = dpsi_xi / R
        dpsi_phi = dpsi_th / R
        psi_x = cos_th * dpsi_r - sin_th * dpsi_phi
        psi_y = sin_th * dpsi_r + cos_th * dpsi_phi

        psi_list.append(psi)
        psi_t_list.append(psi_t)
        psi_x_list.append(psi_x)
        psi_y_list.append(psi_y)

    return {
        'vol_weight': vol_weight,
        'psi': np.stack(psi_list, axis=0),
        'psi_t': np.stack(psi_t_list, axis=0),
        'psi_x': np.stack(psi_x_list, axis=0),
        'psi_y': np.stack(psi_y_list, axis=0),
    }


def weak_exner_residual_torch(
    B: torch.Tensor,
    phi_x: torch.Tensor,
    phi_y: torch.Tensor,
    basis: dict[str, torch.Tensor],
) -> torch.Tensor:
    """Compute W_B = int (B * psi_t + Phi . grad(psi)) r^2 dxi dtheta dt across k modes."""
    w = basis['vol_weight']
    integrand = B.unsqueeze(0) * basis['psi_t'] + phi_x.unsqueeze(0) * basis['psi_x'] + phi_y.unsqueeze(0) * basis['psi_y']
    return torch.sum(w.unsqueeze(0) * integrand, dim=(1, 2, 3))


def weak_hydrodynamic_residuals_np(
    h: np.ndarray,
    u: np.ndarray,
    v: np.ndarray,
    bx: np.ndarray,
    by: np.ndarray,
    g: float,
    f: float,
    basis: dict[str, np.ndarray],
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Compute conservative weak water continuity W_h and momentum W_mx, W_my residuals."""
    w = basis['vol_weight']
    hu = h * u
    hv = h * v
    W_h = np.sum(w[None] * (h[None] * basis['psi_t'] + hu[None] * basis['psi_x'] + hv[None] * basis['psi_y']), axis=(1, 2, 3))
    p_hyd = 0.5 * g * h * h
    fxx = h * u * u + p_hyd
    fxy = h * u * v
    fyy = h * v * v + p_hyd
    # W_mx using zeta = (psi_k, 0); W_my using zeta = (0, psi_k)
    src_x = -(g * h * bx + f * h * (-v))  # - (g h B_x + f h (-v)) -> note f J w = f(-v, u), check sign: +f J w => -f h (-v) = +f h v in mom_x?
    # Recall E2 momentum: w_t + (w.grad)w + g grad(h+B) - f v = 0 (u-row), + f u = 0 (v-row)
    # In weak form (TODO.md §5.4): int [ h u psi_t - (g h B_x - f h v) psi + fxx psi_x + fxy psi_y ] = 0
    src_x = -(g * h * bx - f * hv)
    src_y = -(g * h * by + f * hu)
    W_mx = np.sum(w[None] * (hu[None] * basis['psi_t'] + src_x[None] * basis['psi'] + fxx[None] * basis['psi_x'] + fxy[None] * basis['psi_y']), axis=(1, 2, 3))
    W_my = np.sum(w[None] * (hv[None] * basis['psi_t'] + src_y[None] * basis['psi'] + fxy[None] * basis['psi_x'] + fyy[None] * basis['psi_y']), axis=(1, 2, 3))
    return W_h, W_mx, W_my
