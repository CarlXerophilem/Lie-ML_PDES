# Compact dissertation mathematical audit — evidence ledger

- **Run:** `compact-math-audit-2026-12-09`, staged parallel mathematical review, interactive; release checks passed.
- **Frozen input:** `draft/dissertation_wku_compact.tex` at `9e1bf52dda9d665ac67b8b89b770209a4c2335a0`, SHA-256 `7774cfc292cefe9dbd1a20f4c2cf0f5c3359719d4961adad83caedec0378020a`. Read the transcribed models, linked receipts and specified primary sources as evidence, not as truth by assertion.
- **Objective and success:** List the mathematical errors identifiable in the frozen thesis, with source-line anchors, scope/severity, a witness or precise missing obligation, and a practical correction. Explain the disposition of each Gemini checkpoint. Report failed or unattempted verifications separately.
- **Deliverables:** `delivery/thesis_math_audit.md`, this ledger and a small replay of exact witnesses if useful. Keep published manuscript, receipts, demo and Git refs unchanged. No paid runs, remote mutations, installations, new ML campaigns, or full interval or Lean certification inferred from this request.
- **Non-claims:** Not a proof of absence of further errors; existing CAS regressions are not trusted-kernel certificates, and floating-point observations are not continuum proofs. No user deadline or hard token budget supplied. Use short, bounded, CPU-light local checks; one sequential existing regression suite at a time.

| Node | Dependency | Target / acceptance evidence | Output / stop rule | State |
|---|---|---|---|---|
| `symmetry` | Frozen input | Thm 2.7 in the rendered PDF, App A.1/B, smooth-to-affine and adjoints; exact exponent/jet/stratum witnesses | M01/M02 proofs and replays; [scalar checker](check_thesis_scalar_resonances.py) | accepted |
| `radial` | Frozen input | Ch. 3–4, app A.2/C and §5.3 analytic claims; hypothesis/counterexample or exact derivation | M08–M14, exact counterexamples and explicit continuum boundary | accepted |
| `integration` | Frozen input | Remaining theory, empirical figures and protocol, primary anchors and verification design | Classified errata and an independent [counterexample/receipt checker](check_thesis_math_audit.py); no empirical refit | qualified |
| `fresh-review` | Evidence-ready subset of the above | Fresh falsification of release blockers and distinguishing Gemini’s true vs false positives | See decisions below | accepted |
| `release` | Review rulings | Readable prioritized ledger, reproducible checks, manuscript hash unchanged | [Audit report](thesis_math_audit.md) and two replay entry points | accepted |

## Fresh-review package (candidate statements, revision 1)

| Claim | Frozen anchors | Raw evidence / test | Reviewer verdict |
|---|---|---|---|
| `L1` | 615–629, 2077; `delivery/lie_reduce/determining.py:223–231` | `check_thesis_scalar_resonances.py --repo-m5`; compare exponent-power supports before and after affine restriction and the freshly specialized ranks | **Accepted, M02:** independent replay gives unrestricted collision at 5 and affine set unchanged; both specialized ranks 8. Uniform rows remove any reliance on unrestricted distinct powers. |
| `L2` | 226, 301, 423–431 | Test invariant graph `U=x` under `∂t` for `u_t+u_x=0`; test formal jets vs actual solutions for `u_x=0, u_y=xu` under `u -> exp(εx)u`. Check exactly which matrix directions need invertibility. | **Accepted, M03–M05:** false implications and incorrect projection codomain; scalar section restriction itself is valid and no invertibility needed for only the forward implication from a residual factorization. |
| `L3` | 367–385, 2176 | `φ=s+t+t²/2` on `t>0` with arbitrary `g,κ>0`, `m≥1`; compare the two bed primitives and the Eulerian Exner residual. | **Accepted, M06:** P-bed residual is `(1+t)/g` even though both scalar operators vanish. Compatible reconstruction theorem stands. |
| `L4` | 2079 | Test derivative block `C=[A_E,J]` with `g=2,h=u=q=1,J=diag(1,0,0)`; recompute all contracted constraints with traces. | **Accepted, M01:** printed functionals give 2 and 1; corrected ones give zero and yield the later constraints, including the `m=1` branch. |
| `R1` | 1456–1465, 1892–1895, 2158, 2171 | `delivery/future_work/critical.md` threshold coefficients; substitute `(m,k)=(7/2,9)` and compare the pinned vs independent-`C3` paths. Test the f=0 margin applied outside its chart. | **Accepted, M08–M09:** cubic unpinning is not a saddle-node, and exact rotating examples have an extrapolated positive margin but no saddle. Keep the actual theorem and sampled benchmark scopes separate. |
| `R2` | 1440–1453, 1603–1610, 1629, 2130–2137, 2395 | Slope test `J(1,ℓ)^T=λ(1,ℓ)^T`, official [Rong Prop. 2.1](https://arxiv.org/pdf/1307.3823), coefficient-space resolvent, Laurent self-map bound vs coefficient sum. | **Qualified, M11–M13:** proof clarification and valid tighter bound, not failures of the three analytic theorems. |
| `D1` | 1660, 1796, 2352, 2420–2425 | Aggregate `held_out_tuples[*].taylor_K16` from `delivery/logs/planar_ml/planar_ode_results.json`; inspect max `r_stop` in `hardening_audit.json` and `reference` / `reference_w` in `delivery/planar/model.py`. | **Accepted, C01–C03:** Taylor timing and max mismatch, false rounded upper inequality, monitor not root, and the claimed smooth switch is absent. |

The independent reviewer checked the candidates in a fresh context and the controller reconciled disagreements by exact substitutions or source definitions rather than votes. Other report rows are bounded manuscript/code/receipt comparisons or stated proof access gaps, not independent formal certificates.

## Sources used (bounded pass, 2026-12-09)

| ID | Source/version | Primary evidence and boundary |
|---|---|---|
| `S22` | [Paliathanasis 2022](https://www.mdpi.com/2073-8994/14/8/1679), bundled publisher PDF SHA-256 `54fa53cf28ff2f3cb224e45eece88e7f5d2184303a81ddd47ff8058304b16d86` | Equations (25), (78) checked against PDF; publisher page reconfirmed identity but equation search in the web tool failed. The printed formulas do not certify the thesis's corrections. |
| `S26` | [Paliathanasis–Leon–Leach 2026](https://www.mdpi.com/2227-7390/14/3/433), bundled v3 publisher PDF SHA-256 `2b853b7ecf58820105384d8931dcd1f989fd0a1cb2ea7553430f4cd55e8cc5f5` | Eq. (7), Prop. 1, §2.2/Table 3 and §§3.4–3.5, using printed formula vs separately tested identity. |
| `SBB` | [Rong, arXiv:1307.3823v1](https://arxiv.org/pdf/1307.3823) | Primary Prop. 2.1, positive integers excluded in arbitrary dimension; no quantitative radius supplied for the thesis's benchmarks. |
| `SRED` | [Anderson, Fels and Torre, arXiv:math-ph/9910015v2](https://arxiv.org/abs/math-ph/9910015) | Primary source for separating invariant-section geometry and reduced equations, not a certification of the project's chart receipts. |
| `SDATA` | [QM4ZOO catalog](https://entrepot.recherche.data.gouv.fr/dataset.xhtml?persistentId=doi%3A10.57745%2FQM4ZOO), [Segovia-Burillo et al.](https://www.tandfonline.com/doi/abs/10.1080/00221686.2025.2602056) | Dataset/study identity checked. Dataset-version API and pinned Zenodo page were not available through the web tool on this pass. For exact data inputs and versions use the manuscript's committed provenance, not the catalog snippet. This is not a fresh download or re-fit. |
| `SSOLVER` | [SciPy solve_ivp status and events](https://docs.scipy.org/doc/scipy/reference/generated/scipy.integrate.solve_ivp.html) | Confirms meaning of 1 and −1 and the scope of event detection; project source decides the numerical threshold. |

The primary source pass was limited to the listed disputed formulas, theorem/protocol definitions and data identities. No exhaustive assessment of the bibliography or priority claims was made.

## Replay and release

- Workspace at the frozen Git commit, Windows, Python 3.14.2, SymPy 1.14.0, NumPy 2.3.5, SciPy 1.17.1; standard runs set `PYTHONDONTWRITEBYTECODE=1` and thread limits of one. Each standard subprocess had a 150-second timeout; none hit it. No token telemetry or user budget was supplied. No external write or installation was done.
- **Independent scripts:** `python -B delivery/check_thesis_math_audit.py` verified exact witnesses, algebraic constants and frozen receipt comparisons, and `python -B delivery/check_thesis_scalar_resonances.py --repo-m5` verified full unrestricted support, uniform rows, and fixed-$m=5$ affine/Hessian checks. The first script's new downstream-factor assertion initially used the wrong prefactor; correcting the assertion to the exact coefficient $-2gqu^3$ made the full replay pass. This was an audit-side test correction, not a change to the input or a dismissal of the original left-nullspace failures.
- **Maintained symbolic commands:** `python -B delivery/{symbolic_sv2022,symbolic_sve2026,symbolic_new_model2026,verify_planar}.py` (four separate invocations) and `python -B delivery/reproduce_sve2026.py --order 6 --output build/thesis-math-audit-20261209/source_reproduction.json`. Outputs and timing metadata under the ignored `build/thesis-math-audit-20261209/`. All exited 0, including 42/42 planar checks. These do not prove the unrestricted collision coverage by themselves.
- **Follow-up:** `python -B delivery/check_mathematics_quality.py` passed, including existing negative controls. `python -B -m pytest -q -p no:cacheprovider delivery/future_work/test_flume.py delivery/future_work/test_ibvp.py` passed 12/12. `python -B delivery/future_work/critical.py --output build/thesis-math-audit-20261209/radial_replay.json` passed. Read-only calls to `verify_kernel.affine_certificate()` and `fourier_certificate()` reproduced exact cubic rank 50 and stacked rank 51; 180 Fourier probes and the growing backward-diffusion control were checked separately from the algebraic identities.
- **Released locally:** `delivery/thesis_math_audit.md`, `delivery/thesis_math_audit_ledger.md`, `delivery/check_thesis_math_audit.py`, `delivery/check_thesis_scalar_resonances.py`. Frozen source hash and tracked worktree unchanged. No new PDF, fits, global interval certificates, or Lean proofs. The two pre-existing untracked items (web demo and local license) were left alone.

## Correction and publication run

- **Objective:** repair the frozen compact manuscript against M01–M14 and C01–C08; add runnable evidence where the first audit identified proof or provenance gaps. Build and inspect the compact PDF, then publish a guarded fast-forward of the maintained GitHub main branch. The user authorized publication of the correction.
- **Inputs:** audit above; base `9e1bf52dda9d665ac67b8b89b770209a4c2335a0`; historical numerical receipts are read-only. Leave the archived defense, archive object store, local license and web demo alone. No new data training, nonlinear stability results, full interval continuation, or Lean status inferred. No hard budget/deadline supplied.
- **DAG:** (1) isolated exact replay gate and receipt-to-LaTeX work; (2) controller's manuscript proofs, figure labels, scope and dossier; (3) fresh-context check of the resulting changes and citations; (4) test, render and publish only if the gates pass. Concurrent code work uses disjoint files. Serialize heavier runs and isolate generated build intermediates under ignored `build/`.
- **Pass conditions:** the 22-item disposition table distinguishes fixed, valid with clarification, and outside-scope; algebra/counterexample and receipt checks pass; PDF has no unresolved references or errors and affected pages are inspected; only intended paths are staged; remote ref is directly checked before and after an ordinary push.

| Node | Acceptance evidence | Status |
|---|---|---|
| Exact replay gate | Uniform scalar jet rows give the Hessian conditions regardless of collisions; explicit and inferred symbolic selectors, fixed rational $m=5$, and wrong-chart negative cases tested | accepted |
| Receipt binding | Offline deterministic TeX projection and selected plot-data checks against named receipts; no training or receipt edits | accepted |
| Manuscript | Explicit exact repairs, analytic proof assumptions, protocol/data boundaries and [22-item correction crosswalk](thesis_math_audit.md#correction-disposition) | accepted |
| Fresh review | Independent checks recovered the same Eulerian trace factors, scalar ranks, node coefficients, jump identity and Fourier forcing; found a default-selector scope gap and two layout issues, all addressed before publication | accepted |
| Release | Check math, data, build/logs/pages and guarded remote ref | local release gates passed |

### Correction receipts and rulings

- **Exact symbolic:** Eulerian and scalar theory entries, source reproduction at order six, annular/local-jump replay and 42 planar identities passed. The scalar built-in families use the uniform-row certificate on a matching equation/chart, not an unrestricted solver for arbitrary PDEs. Specialized $m=5$ ranks were both eight; the only jumps remain $m=3$ (all three models) and $m=1$ (printed scalar only).
- **Scope negatives:** an earlier attempt to enlarge generic elimination timed out for Eulerian replay and could not certify a scalar minor with nonconstant $g\kappa$ factors. It was not released. The accepted path uses explicit uniform proof rows and verifies eligibility, including when no exponent selector is supplied; the unsupported chart/reparameterization tests do not certify a model by its name.
- **Arithmetic:** Lean 4.33.0 checked Picard/Laurent rational bounds and the concrete Eulerian weight witness using `decide +kernel`. `#print axioms` listed only `propext`, `Classical.choice` and `Quot.sound`. The analytic theorems and symbolic jet generator are outside this formal subset.
- **Numbers/protocol:** `emit_compact_receipt_macros.py --check` verifies generated macros and the associated frozen plot data. Independent witness/receipt checker and 12 follow-up tests passed. No all-profile interval validation, measured PDE calibration or nonlinear IBVP proof was attempted.
- **Layout:** corrected a long Fourier display and an enlarged Appendix C page that caused a footer collision in interim builds. Reviewed the revised PDF and tested text/footer positions. The Madrid defense and vector archives were not rebuilt or staged.
- **Publication snapshot:** the final four-pass MiKTeX compact-only build produced 63 pages, without overfull boxes, unresolved references, or text/footer intersections. TeX SHA-256: `aaed6f03143356a1aed1d953c499e360a85912c9c32794f379cdfecb1d3f8596`; PDF SHA-256: `2900d4c4ca2bb15f116e56208330ecda1e4fd7b333eb06d5c6dc665436ee4ccb`. The pre-publication remote base was verified directly and the update uses ordinary fast-forward publication.
