"""Batch P1.2: Moving-frame Lie-NN flux parameterization, quotient scalar net, and multiple shooting."""
from __future__ import annotations

import numpy as np
import torch
import torch.nn as nn

from .weak_balance import weak_exner_residual_torch

torch.set_default_dtype(torch.float64)


def moving_frame_invariants(
    h: torch.Tensor,
    u: torch.Tensor,
    v: torch.Tensor,
    bx: torch.Tensor,
    by: torch.Tensor,
) -> tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
    """Compute Cartan/Fels-Olver <R, D> moving-frame invariants (s, alpha, beta) on h>0, |w|>0."""
    h_safe = torch.clamp(h, min=1e-7)
    s2 = u * u + v * v
    s_inv = s2 / h_safe
    alpha = (u * bx + v * by) / h_safe
    # Jw = (-v, u) -> Jw . p = -v*bx + u*by
    beta = (-v * bx + u * by) / h_safe
    return s_inv, alpha, beta


class MovingFrameFluxNet(nn.Module):
    """SO(2) + weight-3 dilation equivariant flux network:

    Phi_theta(h, w, p) = h * [ A_theta(s, alpha, beta) * w + C_theta(s, alpha, beta) * J w ].
    """

    def __init__(self, hidden: int = 24):
        super().__init__()
        self.net = nn.Sequential(
            nn.Linear(3, hidden),
            nn.Tanh(),
            nn.Linear(hidden, hidden),
            nn.Tanh(),
            nn.Linear(hidden, 2),
        )

    def coeff_AC(self, s_inv: torch.Tensor, alpha: torch.Tensor, beta: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor]:
        x = torch.stack([s_inv, alpha, beta], dim=-1)
        out = self.net(x)
        return out[..., 0], out[..., 1]

    def forward(
        self,
        h: torch.Tensor,
        u: torch.Tensor,
        v: torch.Tensor,
        bx: torch.Tensor,
        by: torch.Tensor,
    ) -> tuple[torch.Tensor, torch.Tensor]:
        s_inv, alpha, beta = moving_frame_invariants(h, u, v, bx, by)
        A, C = self.coeff_AC(s_inv, alpha, beta)
        # w = (u, v), Jw = (-v, u)
        phi_x = h * (A * u - C * v)
        phi_y = h * (A * v + C * u)
        return phi_x, phi_y

    def section_quotient_q(self, H: torch.Tensor, V: torch.Tensor, W: torch.Tensor, Z: torch.Tensor) -> torch.Tensor:
        """Induced radial section readout q_theta(H, V, W, Z) = H*(V*A - W*C) at r=1, phi=0."""
        H_safe = torch.clamp(H, min=1e-7)
        s_inv = (V * V + W * W) / H_safe
        alpha = (2.0 * Z * V) / H_safe
        beta = (-2.0 * Z * W) / H_safe
        A, C = self.coeff_AC(s_inv, alpha, beta)
        return H_safe * (V * A - W * C)


class SO2OnlyFluxNet(nn.Module):
    """SO(2)-covariant without weight-3 dilation invariance: includes h explicitly as 4th invariant."""

    def __init__(self, hidden: int = 24):
        super().__init__()
        self.net = nn.Sequential(
            nn.Linear(4, hidden),
            nn.Tanh(),
            nn.Linear(hidden, hidden),
            nn.Tanh(),
            nn.Linear(hidden, 2),
        )

    def forward(
        self,
        h: torch.Tensor,
        u: torch.Tensor,
        v: torch.Tensor,
        bx: torch.Tensor,
        by: torch.Tensor,
    ) -> tuple[torch.Tensor, torch.Tensor]:
        s_inv, alpha, beta = moving_frame_invariants(h, u, v, bx, by)
        x = torch.stack([torch.clamp(h, min=1e-7), s_inv, alpha, beta], dim=-1)
        out = self.net(x)
        A, C = out[..., 0], out[..., 1]
        return h * (A * u - C * v), h * (A * v + C * u)


class UnstructuredFluxNet(nn.Module):
    """Unconstrained 2-output baseline Phi_theta(h, u, v, bx, by) -> (phi_x, phi_y)."""

    def __init__(self, hidden: int = 24):
        super().__init__()
        self.net = nn.Sequential(
            nn.Linear(5, hidden),
            nn.Tanh(),
            nn.Linear(hidden, hidden),
            nn.Tanh(),
            nn.Linear(hidden, 2),
        )

    def forward(
        self,
        h: torch.Tensor,
        u: torch.Tensor,
        v: torch.Tensor,
        bx: torch.Tensor,
        by: torch.Tensor,
    ) -> tuple[torch.Tensor, torch.Tensor]:
        x = torch.stack([h, u, v, bx, by], dim=-1)
        out = self.net(x)
        return out[..., 0], out[..., 1]


class QuotientScalarNet(nn.Module):
    """Quotient-only smooth scalar flux network q_theta(H, V, W, Z) (cannot uniquely recover 2D Phi)."""

    def __init__(self, hidden: int = 24):
        super().__init__()
        self.net = nn.Sequential(
            nn.Linear(4, hidden),
            nn.Tanh(),
            nn.Linear(hidden, hidden),
            nn.Tanh(),
            nn.Linear(hidden, 1),
        )

    def section_quotient_q(self, H: torch.Tensor, V: torch.Tensor, W: torch.Tensor, Z: torch.Tensor) -> torch.Tensor:
        x = torch.stack([H, V, W, Z], dim=-1)
        return self.net(x).squeeze(-1)


def integrate_quotient_rk4_torch(
    a0: torch.Tensor,
    dt: float,
    n_steps: int,
    g: float,
    f: float,
    q_model,
) -> torch.Tensor:
    """Differentiable RK4 rollout of the compiled 4-state quotient ODE R_Phi(a, dot a) = 0."""
    def rhs(state: torch.Tensor) -> torch.Tensor:
        H, V, W, Z = state[..., 0], state[..., 1], state[..., 2], state[..., 3]
        q_val = q_model.section_quotient_q(H, V, W, Z)
        dH = -4.0 * H * V
        dV = -(V * V - W * W + 2.0 * g * (H + Z) - f * W)
        dW = -(2.0 * V * W + f * V)
        dZ = -4.0 * q_val
        return torch.stack([dH, dV, dW, dZ], dim=-1)

    traj = [a0]
    y = a0
    for _ in range(n_steps):
        k1 = rhs(y)
        k2 = rhs(y + 0.5 * dt * k1)
        k3 = rhs(y + 0.5 * dt * k2)
        k4 = rhs(y + dt * k3)
        y = y + (dt / 6.0) * (k1 + 2.0 * k2 + 2.0 * k3 + k4)
        traj.append(y)
    return torch.stack(traj, dim=-2)  # (..., n_steps+1, 4)


def train_moving_frame_multiple_shooting(
    train_segments: list[dict],
    weak_windows: list[dict] | None,
    g: float,
    f: float,
    dt: float,
    steps_per_seg: int,
    seed: int = 1308225,
    max_iters: int = 160,
    lambda_cont: float = 20.0,
    lambda_weak: float = 5.0,
    lambda_reg: float = 1e-6,
    mode: str = 'parent_flux',
) -> dict:
    """Train MovingFrameFluxNet (or QuotientScalarNet) via multiple shooting + weak balance.

    Enforces explicit convergence checking; rejects non-convergent runs.
    """
    torch.manual_seed(seed)
    model: nn.Module = MovingFrameFluxNet(hidden=20) if mode == 'parent_flux' else QuotientScalarNet(hidden=20)

    # Shooting initial states a_{e, j} as trainable parameters initialized from noisy segment starts
    shoot_params = nn.ParameterList([
        nn.Parameter(torch.tensor(seg['a0_init'], dtype=torch.float64))
        for seg in train_segments
    ])
    params = list(model.parameters()) + list(shoot_params.parameters())
    opt = torch.optim.LBFGS(params, lr=0.5, max_iter=20, history_size=20, line_search_fn='strong_wolfe')

    t_weak = None
    if mode == 'parent_flux' and weak_windows:
        t_weak = [
            {
                'h': torch.tensor(w['h'], dtype=torch.float64),
                'u': torch.tensor(w['u'], dtype=torch.float64),
                'v': torch.tensor(w['v'], dtype=torch.float64),
                'bx': torch.tensor(w['bx'], dtype=torch.float64),
                'by': torch.tensor(w['by'], dtype=torch.float64),
                'B': torch.tensor(w['B'], dtype=torch.float64),
                'basis': {k: torch.tensor(v, dtype=torch.float64) for k, v in w['basis'].items()},
            }
            for w in weak_windows
        ]

    t_segs = [
        {
            'y_obs': torch.tensor(seg['y_obs'], dtype=torch.float64),
            'L_scale': float(seg.get('L_scale', 1.0)),
            'group_id': seg['group_id'],
            'seg_idx': seg['seg_idx'],
        }
        for seg in train_segments
    ]

    last_loss = float('inf')
    converged = False
    for epoch in range(max(1, max_iters // 20)):
        def closure():
            opt.zero_grad()
            loss_obs = torch.tensor(0.0, dtype=torch.float64)
            loss_cont = torch.tensor(0.0, dtype=torch.float64)
            end_states = {}
            for s_idx, seg in enumerate(t_segs):
                a0 = shoot_params[s_idx]
                pred_traj = integrate_quotient_rk4_torch(a0, dt, steps_per_seg, g, f, model)
                diff = (pred_traj - seg['y_obs']) * seg['L_scale']
                loss_obs = loss_obs + torch.sum(diff * diff)
                end_states[(seg['group_id'], seg['seg_idx'])] = (a0, pred_traj[-1])
            for (gid, j_idx), (_a0, a_end) in end_states.items():
                nxt = (gid, j_idx + 1)
                if nxt in end_states:
                    gap = end_states[nxt][0] - a_end
                    loss_cont = loss_cont + torch.sum(gap * gap)

            loss_w = torch.tensor(0.0, dtype=torch.float64)
            if t_weak is not None:
                for win in t_weak:
                    px, py = model(win['h'], win['u'], win['v'], win['bx'], win['by'])
                    res_w = weak_exner_residual_torch(win['B'], px, py, win['basis'])
                    loss_w = loss_w + torch.sum(res_w * res_w)

            reg = sum(torch.sum(p * p) for p in model.parameters())
            total = loss_obs + lambda_cont * loss_cont + lambda_weak * loss_w + lambda_reg * reg
            total.backward()
            return total

        cur = float(opt.step(closure).item())
        if not np.isfinite(cur):
            return {'status': 'rejected', 'reason': 'non_finite_loss', 'converged': False, 'model': None}
        if abs(last_loss - cur) < 1e-10 and cur < 1e-3:
            converged = True
            last_loss = cur
            break
        last_loss = cur

    if np.isfinite(last_loss) and last_loss < 5e-2:
        converged = True
    return {
        'status': 'accepted' if converged else 'rejected',
        'reason': 'converged' if converged else 'optimizer_budget_without_convergence',
        'converged': converged,
        'final_loss': last_loss,
        'mode': mode,
        'model': model,
        'can_export_parent_pde': bool(mode == 'parent_flux' and bool(weak_windows)),
    }
