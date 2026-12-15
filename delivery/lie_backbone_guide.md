# Lie Symmetry as a Mathematical Backbone for Unknown Nonlinear PDEs

This note positions the dissertation's two-gate semi-analytical pipeline relative to [arXiv:2011.00871](https://arxiv.org/pdf/2011.00871) and major open-source Lie-ML repositories.

## Why `arXiv:2011.00871` Is Only Static Algebra Classification

[Chen, He, Lal, and Majumder (arXiv:2011.00871)](https://arxiv.org/pdf/2011.00871) apply machine learning to finite-dimensional Lie-algebra tables (Cartan matrices, root weights, and tensor-product branching rules). That setting has **no independent variables, no jet bundles $J^n(E)$, no total derivatives $D_i$, no prolonged tangency $\operatorname{pr}^{(n)}X(\Delta)|_{\Delta=0}=0$, and no quotient reductions of PDEs**.

## Comparison Against Modern Lie-ML & Weak-Discovery Repositories

| Framework / Repo | Core Mechanism | Where Our SVE Backbone Goes Further |
|---|---|---|
| [`brandstetter-johannes/LPSDA`](https://github.com/brandstetter-johannes/LPSDA) (`brandstetter2022lpsda`) & [`facebookresearch/SSLForPDEs`](https://github.com/facebookresearch/SSLForPDEs) | Augments trajectories / self-supervised losses using **pre-known** Lie point groups | Does not *discover* when a parameter jump ($m=3$ vs $m\ne 3$) breaks scaling $D$, nor guarantee exact equivariance of learned vector fluxes without residual drift |
| [`oduwancheekee/liesolver`](https://github.com/oduwancheekee/liesolver) (`klausen2026`, audited in `bin/verify_klausen.py`) | Superposes symmetry-transformed basis solutions ("bricks") | Restricted to **linear homogeneous** PDEs; breaks on quasilinear SVE hydrodynamics, non-power sediment closures, and transcritical Froude crossings ($\Delta_c=N=0$) |
| [`nzolman/unified-symmetry-ml`](https://github.com/nzolman/unified-symmetry-ml) (`otto2025`) & [`KevinMoonLab/SymmetryML`](https://github.com/KevinMoonLab/SymmetryML) | Learns infinitesimal Lie generators by minimizing Lie-derivative operator residuals / nuclear-norm penalties | Operates on static functions or latent dictionaries without PDE **on-shell jet elimination**, invertible quotient pullbacks ($F_\Phi = M_G \mathcal{R}_\Phi$), or orbit-invisibility identifiability proofs |
| [`MathBioCU/WSINDy_PDE`](https://github.com/MathBioCU/WSINDy_PDE) | Weak-form sparse regression against a fixed polynomial PDE library | Symmetry-blind: vulnerable to constant-flux and $A_i(B)$-vs-$A_i'(B)p_i$ flux/source redundancies, sensor-kernel illusions, and missing bed-slope diffusion |
| **This Dissertation (`lie_reduce/` + `evolution/`)** | **Gate 0 (1-form simplicity) $\to$ Gate 1 (prolongation + identifiability) $\to$ Gate 2 (quotient compiler) $\to$ Gate 3 (moving-frame Lie-NN)** | Collapses $(1+1)$D via exact closed 1-forms ($30 \to 12$ unknowns), rejects bogus sensor symmetries ($h\partial_h-u\partial_u-v\partial_v$) via $\operatorname{pr}^{(1)}Y(F_h)\ne 0$, parameterizes any $SO(2)+D$ flux in 3 moving-frame invariants $(s,\alpha,\beta)$, and *proves* orbit-invisible classes ($\chi hJp$) before fitting |

## Four-Step Principle ("Do Not Hesitate for Simplicity; Do Not Hurry Reduction")

1. **Gate 0 — Lagrangian & 1-Form Pre-Check (`lie_reduce/lagrangian_gate.py`):** In $(1+1)$D, exact water continuity $\mathrm{d}(h\,\mathrm{d}x - hu\,\mathrm{d}t)=0$ collapses any $C^2$ flux $Q(h,u,B_x)$ to a compatible scalar PDE $\mathcal{E}_{L,Q}[\phi]=0$ ($30 \to 12$ unknowns). In $(2+1)$D, it certifies the Jacobian cofactor + infinite-dimensional relabelling gauge obstruction (`dorodnitsyn2023`) and routes to Eulerian coordinates.
2. **Gate 1 — Prolongation & Identifiability Filter (`determining.py`, `point_discovery.py`, `identifiability.py`, `transverse.py`):** Separates observation-only kernels from true PDE symmetries, computes nuisance-projected information $I_{\mathrm{eff}} = S_\perp^\top S_\perp$, and isolates orbit-invisible terms $\chi hJp$ ($\delta = h_y B_x - h_x B_y = 0$ on radial orbits).
3. **Gate 2 — Unspecified-Flux Quotient Compiler (`lie_reduce/unknown_flux.py`):** Derives $\mathcal{R}_\Phi(a,\dot a)=0$ with $\det M_G = r^6 > 0$ (revoking $D$ when weight-3 fails) and radial $A_r$ with $\det A_r = V(V^2-gH)\partial_{p_r}\phi_r$.
4. **Gate 3 — Moving-Frame Lie-NN & Decoupled Dual Validation (`moving_frame_nn.py`, `cloud.py`):** Represents $\Phi_\theta = h[A_\theta(s,\alpha,\beta)\mathbf{w} + C_\theta(s,\alpha,\beta)J\mathbf{w}]$, trains with multiple shooting + weak balances $(\mathcal{W}_h,\mathcal{W}_m,\mathcal{W}_B)$, and cross-checks against an independent GMLS random-cloud PDE solver.
