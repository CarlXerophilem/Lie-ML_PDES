<!-- Math rendering: GitHub MathJax / KaTeX compatible LaTeX. Use $...$ or standalone $$ blocks; no custom macros or injected scripts. -->

# Repository Issues, Closed Unknown-Flux Milestones, and Open Boundaries

Synced and reconciled against `https://github.com/CarlXerophilem/Lie-ML_PDES` (base `703afff`, offline mirror synced 2026-12-14 due to Windows Schannel `SEC_E_UNTRUSTED_ROOT` TLS constraint on `github.com`).

## Closed Issues & Deliverables

### 1. Repository Simplification & Peer-Review Reproducibility (Closed)
- **Pinned working-tree pruning:** Consolidated duplicated documentation (`docs/Lie_reduction_en.md`, `docs/Lie_SVE_workflow_architecture.md`), stale static config/PDF copies (`configs/*`, `delivery/annular-transcritical-theorem-20261101/pdf/local-continuation.pdf`), and 16 superseded static run logs under pinned commit `"1b1a8a7"` in [`.old/CoT.json`](../.old/CoT.json).
- **Unified reproduction entry point:** Added [`delivery/reproduce.py`](reproduce.py) supporting stage-wise execution (`symbolic`, `audit`, `tests`, `evolution`, `validity`, `all`) and updated [`delivery/reproduce_all.sh`](reproduce_all.sh). All 8 frozen compact-dissertation receipt JSONs and `delivery/logs/planar_ml/weights_lnn_pinn.npz` remain intact.

### 2. First-Principles SymPy Refactoring Without Hardcoded Intermediates (Closed)
- **Variational integrating factor & Lagrangian gate (`delivery/lie_reduce/`):**
  - Replaced hardcoded integrating-factor tuples in [`reduce.py`](lie_reduce/reduce.py) (`_solve_variational_multiplier`) with algebraic shifted-Euler operator elimination ($O(1)$ fast path at $n=1$).
  - Added [`lagrangian_gate.py`](lie_reduce/lagrangian_gate.py) (Gate 0): derives $\mathcal{E}_L, \mathcal{E}_P, \mathcal{E}_{L,Q}$ pullbacks directly from $(1+1)\mathrm{D}$ Eulerian balances via $\dd s = h\dd x - hu\dd t$, collapses any smooth unknown flux $Q(h,u,B_x)$ to compatible scalar potential form ($30 \to 12$ affine prolongation search), rejects $\mathcal{E}_P$'s omitted bed-advection term, and certifies the $(2+1)\mathrm{D}$ area-preserving relabelling gauge obstruction.
- **Unrestricted determining splits & quotient compiler:**
  - Replaced hardcoded `stage_0` lists in [`scalar_certificate.py`](lie_reduce/scalar_certificate.py) with algorithmic collision-free uniform jet-power elimination (verified by `check_thesis_scalar_resonances.py --repo-m5`).
  - Added [`unknown_flux.py`](lie_reduce/unknown_flux.py) (`P1.1`): extends [`multid.py`](lie_reduce/multid.py) (`eliminate=False`) to derive the 4-row $\langle R, D \rangle$ physical-time quotient ($\det M_G = r^6$) and 5-state radial quotient ($\det A_r = V(V^2-gh)\partial_{p_r}\phi_r$), enforcing 4 fault-injection controls and differential-ansatz rejection in [`validation.py`](lie_reduce/validation.py).
  - Replaced static slices/formulas with live algorithmic subalgebra selectors and symbolic `sp.dsolve` / `reduce_nd` reductions across [`symbolic_new_model2026.py`](symbolic_new_model2026.py), [`verify_planar.py`](verify_planar.py), and [`reproduce_sve2026.py`](reproduce_sve2026.py).

### 3. Unknown-Flux Blind Pipeline (`P0.1`–`P2.2`) & Shallow-Water Data Flow (Closed)
- **`P0.1`–`P0.3` Blind Protocol, Identifiability & Point SVD:** Implemented isolated truth vault / scorer [`evolution/blind_protocol.py`](evolution/blind_protocol.py), nuisance-projected Fisher information $I_{\rm eff} = S_\perp^\top S_\perp$ & pre-unblinding separation $d_* > \epsilon_1 + \epsilon_2$ [`evolution/identifiability.py`](evolution/identifiability.py), 4-group transverse ambiguity $\chi h\mathcal{J}p$ falsification [`evolution/transverse.py`](evolution/transverse.py), and sensor-kernel rejection $Y = h\partial_h - u\partial_u - v\partial_v$ + 56/44/42 prolongation SVD [`evolution/point_discovery.py`](evolution/point_discovery.py).
- **`P1.1`–`P1.4` Moving-Frame Lie-NN & Structural Screen:** Implemented $SO(2)$-covariant weight-$3$ `MovingFrameFluxNet` vs `QuotientScalarNet` with multiple shooting [`evolution/moving_frame_nn.py`](evolution/moving_frame_nn.py), interior $C_c^\infty$-like weak balances $(\mathcal{W}_h,\mathcal{W}_m,\mathcal{W}_B)$ [`evolution/weak_balance.py`](evolution/weak_balance.py), and overdetermined missing-slope falsification [`evolution/structural_blind.py`](evolution/structural_blind.py).
- **`P2.1` Real Shallow-Water Observations (`observable_only`):** [`evolution/observations.py`](evolution/observations.py) audits:
  - **QM4ZOO** ([DOI:10.57745/QM4ZOO](https://doi.org/10.57745/QM4ZOO)): 24 runs, 45 meter samples, 9 distinct discharges, tie floor `0.4066`, 3 `UC3_C7_LF_33` conflicts, 13 complete 4-hour bin runs (`status: observable_only`).
  - **Kinect dam-break** ([Zenodo 17777387](https://zenodo.org/records/17777387)): 11 usable transitions across 6 cases (excluding final `O4`), `26368` sites, event-indexed only (`status: observable_only`).
  - **A Coruña fishway** ([Zenodo 16787119](https://zenodo.org/records/16787119)): 89 depth + 101 velocity VTU stations, 0 coincidences within $10^{-6}$, 5-strip holdouts + orbit-restricted check (`status: observable_only`).
- **`P2.2` 4-Tier Global/Local Validity, Lean 4 & HTML5 6-Column Ledger:**
  - [`check_global_local_validity.py`](check_global_local_validity.py) and 6 `decide +kernel` theorems in [`formal/CompactArithmetic.lean`](formal/CompactArithmetic.lean) verify local/global admissibility, $S^1$ single-valuedness, multiply connected closed-form periods, matrix coercivity $-\operatorname{sym}(D_p\Phi)\succeq \nu I_2$, and Grönwall bounds.
  - [`check_evolution_report.py`](check_evolution_report.py) audits zero-leakage compliance on `delivery/logs/evolution/summary.json`.
  - [`web-demo/data-to-pde.html`](../web-demo/data-to-pde.html) and [`web-demo/workflow.js`](../web-demo/workflow.js) expose the 6-column Evidence Ledger gating parent-PDE export, `Cache-Control: no-store`, and `pagehide` session cleanup.

## Open Scientific & Physical Boundaries (Intentionally Left Open)

1. **Deferred $\mathcal{E}_P$–$\mathcal{E}_L$ continuation:** Common solutions and global branch continuation between printed source $\mathcal{E}_P$ and compatible $\mathcal{E}_L$ remain outside scope (`AGENTS.md`).
2. **Unrestricted $(2+1)\mathrm{D}$ smooth point classification:** The affine 56/44/42 classification (`future_work/verify_kernel.py`, `evolution/point_discovery.py`) covers linear/affine trial fields on positive wet charts, not arbitrary smooth point vector fields for general closures $\Phi(h,\mathbf w,p)$.
3. **Global jump-radius selection & coupled IBVPs:** Piecewise-smooth continuous-bed radial jumps preserve Rankine–Hugoniot conditions and water energy dissipation locally without predicting global jump radii, proving a coupled total entropy, or closing wet/dry free-boundary IBVPs.
4. **General non-cubic $H^k$ commutator closure:** Matrix slope coercivity $-\operatorname{sym}(D_p\Phi)\succeq \nu I_2$ is checked on sampled states, whereas full nonlinear Sobolev energy closure for arbitrary learned non-cubic $\Phi_\theta(h,\mathbf w,p)$ remains an open theorem.
5. **Empirical spatial calibration from public field data:** Upgrading any of QM4ZOO, Kinect, or A Coruña fishway beyond `observable_only` requires new co-located, co-timed depth-averaged velocity, mobile-bed, and boundary/initial measurements.
