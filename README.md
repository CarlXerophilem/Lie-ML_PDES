<!-- Math rendering: GitHub MathJax / KaTeX compatible LaTeX. Use $...$ or standalone $$ blocks; no custom macros or injected scripts. -->

# Parameter-Dependent Lie Symmetries and Semi-Analytical Solutions of Nonlinear PDEs

Yihong Xiao · MATH 4890 · Wenzhou-Kean University

This dissertation studies Saint–Venant–Exner systems through exact symmetry reductions, reconstruction of physical fields and local regular or singular profiles. The computational experiments compare classical and learned representations on prescribed invariant families; ML is supplementary and does not improve the overall result.

| Start here | Contents |
|---|---|
| [Compact dissertation](draft/dissertation_wku_compact.pdf) | Authoritative manuscript. [LaTeX source](draft/dissertation_wku_compact.tex). |
| [Madrid defense](draft/defense_wku_madrid.pdf) | Defense snapshot from before this dissertation update. [LaTeX source](draft/defense_wku_madrid.tex). |
| [Delivery user manual](delivery/README.md) | End-to-end PDE-to-ODE reducer CLI (`delivery/reduce_pde.py`), log directory map, and mathematical/computational limits. |
| [Manuscript workflow](draft/README.md) | Flowcharts connecting hypotheses, evidence, figures and slides. |
| [Reproduction and verification](delivery/VERIFICATION.md) | Maintained entry points, hypothesis ledger, run logs and source checks. |
| [Proof and benchmark repairs](delivery/mathematics_quality_repairs.md) | Corrected rank and saddle arguments, exact counterexamples, and the observation-only inverse replay. |
| [Mathematical audit and correction disposition](delivery/thesis_math_audit.md) | Frozen-source counterexamples, revised uniform determining rows, proof scope, and receipt-backed numerical corrections. |
| [Follow-up research](delivery/future_work/README.md) | Local critical points and jumps, a wet-wall prototype, and held-out tests on measured flume data. |
| [References](ref/README.md) | Inventory of cited literature, publisher links and the literature audit. |
| [Research path](delivery/research_path.md) | Commit chronology, past experiments, negative results and archive map. |

## Run the interactive comparison

~~~sh
python -m pip install -r delivery/requirements-live.txt
python delivery/reproduce.py demo
~~~

Python computes both time evolutions locally. The HTML5 viewer advances the two-dimensional balances on random points and independently integrates the Lie quotient. It compares the two paths at withheld sites, shows the separate radial calculation and tests three measured datasets. Close the page to discard the fields. See [the experiment guide](delivery/evolution/README.md) for offline use, data provenance, reproducible diagnostics and the distinction between symmetry and identifiability.

## Dissertation at a glance

**Goal.** Identify when a parameter-dependent symmetry can generate physically admissible reference solutions for water over a mobile bed.

**Method.** Determine point symmetries on declared charts, check orbit rank and data, reduce the PDE directly to scalar ODEs via symbolic first integrals, resolve local regular or singular branches analytically, and reconstruct the original fields. Audit the published scalar equation $P$ separately. The compatible material equation $M$ ($\mathcal E_L$) yields an exact local reconstruction of the original Eulerian model $E_1$.

**Results.** The positive $1+1$ charts admit exact local point-algebra classifications for real $m\ge1$. The manuscript proves material reconstruction of the water and mobile bed, derives local bed-drift profiles for $C^2$ velocity fluxes with $Q'(u_0)\ne0$, and constructs a convergent cubic Laurent branch. The separate $(2+1)$D model $\mathcal E_2$ admits exactly two local analytic depth crossings at a compatible wet saddle ($\Delta_c=N=0$, $\det\mathbf J_*<0$). On eight held-out annular profiles, Chebyshev collocation gives median sampled discrepancies of $3.70\times10^{-11}$ in water depth and $3.01\times10^{-13}$ in bed elevation against the [numerical reference](delivery/logs/planar_ml/planar_ode_results.json). These are not continuous error enclosures. The tested neural remainder predictor was less accurate than Chebyshev on this benchmark.

**Scope.** The planar symmetry calculation is restricted to a shared affine class, and the radial throughflow tests use an open annulus. The follow-up treats selected local non-saddle regimes and a stationary jump under a stated weak formulation. General initial–boundary value problems, global jump selection, and spatial field calibration remain open.

## Novelty & Scientific Credibility

Every mathematical claim is separated by proof tier, machine-checked by [`CompactArithmetic.lean`](delivery/formal/CompactArithmetic.lean) (Lean 4.33.0, zero `sorryAx`) and [`check_global_local_validity.py`](delivery/check_global_local_validity.py), and gated continuously in [`.github/workflows/verify.yml`](.github/workflows/verify.yml):

| Verified Novel Contribution | Explicit Non-Claims & Credibility Guardrails |
|---|---|
| **Lagrangian Source Repair ($\mathcal E_L$ vs $\mathcal E_P$ & Gate 0):** Uncovered omitted bed advection $-D_s((\phi_t/\phi_s)\mathcal A)$ in prior scalar model $P$ ([`symbolic_sve2026.py`](delivery/symbolic_sve2026.py)); [`lagrangian_gate.py`](delivery/lie_reduce/lagrangian_gate.py) collapses arbitrary $(1+1)$D $C^2$ fluxes $Q(h,u,B_x)$ to scalar form ($30 \to 12$) and certifies the $(2+1)$D relabelling obstruction. | Direct continuation between printed source $\mathcal E_P$ and compatible $\mathcal E_L$ is explicitly deferred; singular boundary/dry-bed charts are excluded. |
| **Complete $m\ge 1$ Classification & $m=5$ Uniform Rows:** Proved smooth-to-affine strata across $\mathcal E_1,\mathcal E_P,\mathcal E_L$ with collision-free uniform jet elimination ([`scalar_certificate.py`](delivery/lie_reduce/scalar_certificate.py)). | $(2+1)$D classification covers shared affine generators (rank $50/56$ at $m=3$, dimension $5$ across exponents), not unrestricted smooth point fields. |
| **Annular Briot–Bouquet Saddle & Contraction Bounds:** Two local analytic crossings ($\Delta_c=N=0$, $\det\mathbf J_*<0$), rotating sediment bowl, and $\ell^1$ Laurent contraction kernel-checked in Lean 4. | Neural surrogates (`LNN-PINN`) do *not* beat classical 1D Chebyshev accuracy on matched radial budgets; local existence guarantees no global continuum radius. |
| **Two-Gate Unknown-Flux Closure & 6-Column Ledger:** Unspecified-flux quotient compiler (`det M_G=r^6`, `det A_r`), observation-kernel rejection ($Y=h\partial_h-u\partial_u-v\partial_v$), off-orbit weak separation of $\chi h\mathcal Jp$, and matrix slope coercivity $-\operatorname{sym}(D_p\Phi)\succeq \nu I_2$ ([`closed_loop.py`](delivery/evolution/closed_loop.py), [`ISSUES.md`](delivery/ISSUES.md)). | Public experimental datasets (`QM4ZOO`, `Kinect`, `A Coruña` fishway) remain strictly `observable_only`; zero raw trajectories/fields/weights are persisted, and AI assistance is disclosed in the manuscript's AI Assistance Disclosure appendix. |

**Keywords.** Parameter-dependent Lie symmetries, jet bundles, invariant reduction, Saint–Venant–Exner system, material reconstruction, transcritical Briot–Bouquet branches, Laurent series, Chebyshev collocation, structure-constrained neural approximation.

## Quick start

For a first symbolic check, use Python 3.10 or later in a fresh environment.

```bash
python -m pip install -e .
python delivery/reproduce.py smoke
python delivery/reproduce.py symbolic
```

Fresh results go under `build/reproduction/`. The [Python replay guide](delivery/README.md)
lists offline tests, numerical dependencies, measured-data runs and optional training.
The core requires SymPy only. Installation also supports `python -m lie_reduce`
and the former `python delivery/reduce_pde.py` entry point. Use a trusted local
Python module exporting `PDESpec` to analyze your own equations. See the
[API and CLI manual](delivery/lie_reduce/README.md) for a complete example.

| Task | Entry point |
|---|---|
| Symbolic classification, quotient and first integrals | `lie-reduce --model M --strata --smooth-check --output build/M.json` |
| Reproduce the current paper's symbolic claims | `bash delivery/reproduce_all.sh` |
| Build dissertation and slides | `bash delivery/build_pdfs.sh` |
| Re-run the planar ODE, figure macro & discovery benchmarks | `bash delivery/reproduce_ml.sh` (opt-in, install `delivery/requirements-ml.txt` first) |
| Historical comparisons | [`bin/`](bin/README.md) (`verify_klausen.py`; superseded legacy scripts preserved at `dc9a445`) |
| Cited papers and DOI access | [`ref/`](ref/README.md), [DOI inventory](ref/doi_inventory.json) |

The reducer accepts exact SymPy PDE specifications on a declared chart and
returns a report of admitted generators, attempted reductions, verified
quotients, first integrals and unsolved cases. It does not guarantee that every
PDE admits an ODE quotient or closed form. Parameter search is class-bounded;
local analytic existence and physical admissibility require separate tests.
The main proof and experimental evidence are explained in
[the delivery manual](delivery/README.md) and [verification dossier](delivery/VERIFICATION.md).

## Research history

[CoT.json](.old/CoT.json) preserves selected, dated public research milestones,
commit links and an inventory of the former archive. It is not a complete
conversation transcript. Original historical files are retrievable from the
pinned pre-cleanup commit; the cleanup does not rewrite Git history.
See the [research path](delivery/research_path.md) and
[artifact audit](delivery/artifact_audit.md) for evidence and negative controls.
