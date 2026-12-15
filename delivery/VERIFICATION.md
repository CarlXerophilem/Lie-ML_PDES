<!-- Math rendering: GitHub MathJax / KaTeX compatible LaTeX. Use $...$ or standalone $$ blocks; no custom macros or injected scripts. -->

# Verification and reproducibility

## Restricted flux replay and thesis table

From the repository root, use Python 3.12 with `delivery/requirements.txt`.

~~~sh
python -B delivery/reproduce.py closed_loop
python -B delivery/reproduce.py tests
python -B delivery/reproduce.py audit
~~~

The [runner](evolution/closed_loop.py) writes `summary.json` and `numbers_closed_loop.tex` under `build/reproduction/closed_loop/`. It leaves the [published summary](logs/evolution/summary.json) and thesis inputs unchanged. Compare the generated macros with [the table inputs](../draft/figures/planar/numbers_closed_loop.tex). The audit checks the archived summary against the macros and three original observation records. CI also regenerates the summary and compares seven diagnostic errors with relative tolerance 0.005 and absolute tolerance $10^{-9}$. The review of [prior work](lie_backbone_guide.md) is separate.

### Which information reaches each fit?

The conditional fit uses two section histories from the same synthetic law. Each contains five samples from $0$ to $0.16$, with independent Gaussian perturbations of standard deviation $0.0002$ and two overlapping shooting intervals. The flux fit also receives two 1,024-site perturbed cloud histories sampled on a $23\times25\times13$ log-radius, angle and time grid. Slopes and depth gradients come from the sampled fields at each time. Neither the truth coefficients nor test targets enter the optimizer. The entire pipeline runs in one process. This is a controlled prediction check with a correctly specified family.

The [seven-feature model](evolution/moving_frame_nn.py) uses fixed tanh units with linear skip terms. With $s=|\mathbf w|^2/h$ the flux is $h(A\mathbf w-Dp+CJp)$, where $p=\nabla B$. The feature groups for $A,D,C$ are respectively $(1,s,\tanh(4s))$, $(1,s)$ and $(1,\tanh(4s))$. The reference law lies inside this span. The fit constrains the diffusion coefficients to be nonnegative. An independent scalar comparator uses affine and tanh features of the four section variables and receives no spatial windows. Different inputs and model classes preclude interpreting the score ratio as the effect of symmetry alone.

Each training window contributes 24 weak bed moments. The reported rank uses the actual unregularized design at fixed measured fields. It gives no noise-calibrated confidence interval. The code rejects missing windows, vanishing cross-gradients, deficient rank, failed termination, excessive unpenalized residual, nonstationarity and nonpositive sampled diffusion. Rejected fits return no model. Passing fits permit in-memory evaluation only. The synthetic scalar controls in `scalar_unit_controls` check the logic of a separately specified contrast. They supply no observations to this fit.

### What is scored?

| Test | Protocol |
|---|---|
| Section | DOP853 from a new initial section. Score four variables at four positive times. The fitted flux and scalar network each use their own section readout. |
| Weak ablation | Refit by least squares on the training windows alone with seven columns or only the three velocity columns. Compare normalized moments on a third window. The joint shooting fit is recorded separately. |
| Symmetric cloud | The fitted law supplies a free 1,024-site Cartesian cloud and an independent adaptive section solve. Compare lifted physical fields at 64 held-out points at time $0.08$. |
| Off-orbit cloud | Perturb depth and bed independently. Compare the fitted 8,192-site cloud and a fixed alternative with $C$ shifted by $0.1$ to a 16,384-site reference, using the same continuous initial state and probes. Score physical bed elevation. The ODE supplies no off-orbit targets. |
| Resolution | Repeat at 4,096 fitted sites and 8,192 reference sites. Halve the fitted Courant factor from 0.24 to 0.12 on the same fine sites. Differences estimate resolution sensitivity. No certified bound or statistical significance is inferred. |

The seed is 1308225. Each cloud comparison reports the median of three draws with seed offsets 0, 100 and 200. All share one fitted model. The spatial solver uses a local first-order Jacobian row estimate and the slope Jacobian norm for stepping. The minimum symmetric diffusion eigenvalue is sampled in normalized coordinates. The local existence theorem in Appendix A.4 remains restricted to its original law and regularity conditions.

The previous [prototype and its records](https://github.com/CarlXerophilem/Lie-ML_PDES/tree/eba64648ec9538c1680a3000a7616dcefee323cf/delivery/evolution) are pinned for historical comparisons. Its dense Torch models and demonstration export flags do not drive the current fit.

## Time evolution, observation checks and failure handling

See the [Section 4.4 protocol](evolution/README.md) and [diagnostic records](logs/evolution/). Run `python delivery/reproduce.py coverage` for the symbolic search and `python delivery/reproduce.py tests` for offline regression checks. The new experiment uses local Cauchy problems. The original bounded-domain prototype remains a separate historical control.

| Claim | Check | Limit |
|---|---|---|
| Point action and reduction | [Registered equations and arbitrary fluxes](evolution/scope.py), [implicit charts](evolution/quotient.py) | The common affine kernel is conditional on the flux class. The algorithms reject differential generators and sections. |
| Noncritical local dynamics | [Transformed blocks](evolution/regularity.py), [unstructured PDE solver](evolution/cloud.py), [Cartesian residuals](evolution/cartesian.py) | The local energy argument in Appendix A.4 requires positive wetness and diffusivity. Numerical screens apply at evaluations only. |
| Mesh-free evolution | [Independent draws and rotation, scaling and permutation checks](evolution/experiments.py), [regression tests](future_work/test_evolution.py) | Equivariance moves the sites and data together on the regular cubic chart. The old [finite volumes](evolution/balance.py) provide a separate numerical control on nonsymmetric inputs. |
| Comparable readouts | [Five instrument types](evolution/instruments.py) | The ideal cloud and ODE share quadrature. A unit circle does not model a particular laboratory setup. |
| Identifiability | [Transverse flux control](evolution/transverse.py), [held-out times](evolution/known.py), [grouped observations](evolution/observations.py) | Agreement on the orbit alone cannot distinguish the two parent fluxes. Real-data scores apply to measured channels. |
| Publication numbers | [Receipt checker](check_evolution_report.py) | Validates the published protocol and plot labels. No field trajectories or fitted weights enter the new receipts. |

The [acceptance rules](lie_reduce/validation.py) require successful termination, finite diagnostics, admissible coefficients and a fresh residual evaluation without penalties. Failed candidates cannot supply warm starts or enter reported medians. The [regression suite](future_work/test_acceptance.py) exercises budget exhaustion, invalid trials, failed integration and the corrected run keys. The original [merged-cell parser at 7e45348](https://github.com/CarlXerophilem/Lie-ML_PDES/blob/7e4534846182574edd3524cba98d59b92a08ce28/delivery/verify_hardening_and_realdata.py#L84-L119) is archived. Active code calls [load_runs](future_work/flume.py) and assigns the three conflicting clips to `UC3_C7_LF_33`. The published historical negative control remains unchanged.

## Earlier verification records

The [mathematical repair note](mathematics_quality_repairs.md) gives the
revised proof boundaries and links the new observation-only inverse replay.
The earlier inverse receipt remains a historical, clean-reference-normalized
comparison at the fitted gauges.

The [compact audit disposition](thesis_math_audit.md#correction-disposition)
identifies the current proof and reporting corrections. The scalar unrestricted
certificate groups the actual $P$ and $M$ jet rows (including $m=5$ before
affine restriction); its applicability is checked against the exact built-in
equations and positive chart. A model name alone does not authorize it.
The printed and compatible bed reconstructions remain distinct.

The [follow-up research package](future_work/README.md) separately verifies
the shared planar generator kernel and parts of the anchored non-saddle and
local jump analysis. It also reports tests of a wet rectangular FV candidate
and held-out predictions on measured outlet and bed-map data. Its [claim ledger](future_work/run_contract.json) preserves
the open external solver, spatial calibration, and nonlinear stability gates.

The source papers are Paliathanasis (2022, DOI [10.3390/sym14081679](https://doi.org/10.3390/sym14081679)) and Paliathanasis, Leon and Leach (2026, publisher PDF v3, DOI [10.3390/math14030433](https://doi.org/10.3390/math14030433)). The [artifact audit](artifact_audit.md) locates archived Fehlberg and DOP853 campaigns. See the [literature verification](../ref/Literature%20Verification%20and%20Source%20Boundaries.md) for the external source checks. This delivery adds a Python entry that regenerates exact certificates from the transcribed equations, without cached outputs. Equations (24)–(34) have individual audit entries, including the qualified status of (32).

## Commands

From a fresh clone, with Python 3.10 or later and without the optimization flag
(which would disable exact assertions):

```sh
python -m pip install -e .
python delivery/reproduce.py smoke
python delivery/reproduce.py symbolic
python delivery/reproduce.py points
python -B delivery/check_thesis_math_audit.py
python -B delivery/check_thesis_scalar_resonances.py --repo-m5
python -B delivery/emit_compact_receipt_macros.py --check
```

The [Python runner](README.md) writes symbolic reports in `build/reproduction/symbolic/`.
The Bash compatibility command `bash delivery/reproduce_all.sh` preserves the
older `build/reproduction/` destination. Both commands run the same checks,
three symbolic model checks, 42 planar identities, and the 2026 scalar
reproduction (9 sections, 11 displayed-equation audits and 23 regular Taylor
jets). The machine-learning comparison is a separate optional experiment;
install `delivery/requirements-ml.txt` separately before running `python delivery/reproduce.py ml`.
It places fresh planar receipts and figure data in `build/reproduction/ml/`.
The earlier experiments and original
Klausen replay are in [bin](../bin/README.md). Their existing logs are retained,
not used to silently substitute for current symbolic verification.

```sh
# Build the published manuscripts
bash delivery/build_pdfs.sh
# Rebuild only the dissertation without updating archived outputs:
bash delivery/build_pdfs.sh --compact-only
```

The symbolic entries use the standard library and SymPy. The numerical entries
use NumPy and SciPy. Wall times depend on the host. The PDF build checks the
receipt-derived tables and the associated frozen plot data before running LaTeX.
If updating the JSON receipts deliberately, regenerate the associated plots
and run `python delivery/emit_compact_receipt_macros.py` before building; do not
silently overwrite the publication values. The full build handles the vector
figures, compact dissertation and Madrid defense; `--compact-only` leaves the
other snapshots in place. The sources require pdfLaTeX, PGF/TikZ and Latin
Modern (plus Standalone and Beamer for the full build).

### Lean arithmetic subset & CI workflow

With the installed Lean 4.33.0 toolchain (pinned in [`formal/lean-toolchain`](formal/lean-toolchain) and gated continuously in [`.github/workflows/verify.yml`](../.github/workflows/verify.yml)):

```sh
elan run leanprover/lean4:v4.33.0 lean delivery/formal/CompactArithmetic.lean
```

The file kernel-checks six rational statements using `decide +kernel` with zero `sorryAx` and zero custom axioms:
- `laurentRationals`: Laurent self-map and Lipschitz contraction bounds (`8611/54000 < 1/4`, `33547/236250 < 1`).
- `picardRationals`: regular Picard example inequalities and certified radius `1/64`.
- `eulerWeightWitness`: Eulerian row-weight commutator counterexample (`(2, 1)` vs `(0, 0)`).
- `quotientWeightAndDivergenceWitness`: polar weight-3 divergence factor and pullback `det M_G = r^6`.
- `transverseAmbiguityWitness`: collinear-orbit zero determinant vs off-orbit non-parallel separation of `chi h J p`.
- `observationKernelRejectionWitness`: sensor kernel `Y = h d_h - u d_u - v d_v` preserving `h w` while violating `pr^(1) Y(F_h) = 0`.

This does not check the prolonged residual generator, analytic PDE existence theorems, or floating-point continuations.

The [annular proof and native replay package](annular-transcritical-theorem-20261101/README.md) carries the full derivation of the annular reduction used in the dissertation. The [research path](research_path.md) records older runs and methods.

## Mathematical checks

| Model or check | Result and hypotheses |
|---|---|
| 2022 Eulerian $E_1$ | Unrestricted local smooth point generators for all real $m\ge1$ on $h,u,g,\kappa>0$. Dimension $4$ at $m=1,2$ and all other $m\ne3$; dimension $5$ at $m=3$. One-dimensional classes use the connected inner group and arbitrary nonzero line scaling. |
| 2026 printed $P$ and compatible $M$ | Unrestricted local smooth point generators on $\phi_t,\phi_s,g,\kappa>0$. At $m=1$ the dimensions are $5$ and $4$, respectively. At $m=3$ both have dimension $5$; all remaining $m\ge1$ cases have dimension $4$. Connected adjoint orbit representatives use each actual algebra. |
| 2026 §3 reproduction | Nine entries, eleven displayed equation audits and 23 regular Taylor jets, including two mixed-scaling representatives. The stationary identity, undefined gradient chart, impossible vertical graph and arbitrary-profile identity have separate statuses. |
| Singular profiles | The material first integral, cubic critical profiles and the convergent material Laurent branch are checked in their individual models. Exhaustive classification of degenerate jets and singular solution germs remains open. |
| Rotating $E_2$ | Both rotation-only and rotation plus bed drift quotients checked. The undivided rank-two profile equation is $DH'=N$. The compact dissertation gives the saddle crossing theorem on its separate hypotheses. |
| Rotating exchange $E_{\rm exch}$ | Exact rotation quotient in $(t,r)$ and swirl fixture with $D_a=0$. Unrestricted planar classification and general radial solutions remain open. |

### Derivation and range

For $E_1$, the smooth determining proof (`lie_reduce.determining.smooth_symmetries`) starts with unrestricted smooth coefficient functions on the complete jet space, proves vanishing Hessians by prolongation, and splits the free-jet terms. The $m>1$ argument uses $q_u=(m-1)q/u>0$, $q=m\kappa u^{m-1}$, and exact stratum specialization handles $m=1$ on the open velocity interval. The remaining exceptional factor is $m-3$. The argument requires no upper bound on $m$.

Write $T,X,Z$ for translations and $D,S$ for the common and cubic relative scaling. The weights of the cubic scaling $aD+bS$ are $(-a-b,-a,2b)$. Translation conjugations remove components with nonzero weight. A zero weight leaves one coefficient with connected normal forms $0,1,-1$ after fixing the scaled direction. In the translation-only cubic case the two scaling actions and overall line scaling have rank three on the logarithms of magnitudes. Their orbits are therefore determined by supports and relative signs. In the generic algebra $Z$ is central, so $D+cZ$ retains $c\in\mathbb R$. With $Z$ normalized to one, the other two coefficients are either zero or an oriented unit vector. When the $Z$ component vanishes, the lines form $\mathbb{RP}^1$.

For the 2026 scalar equations, `symbolic_sve2026.py` and `lie_reduce.determining.smooth_symmetries` verify smooth-to-affine reduction, exact pivot-minor and power-resonance strata, affine kernels, full-equation prolongation sufficiency, and constructive invariant graphs without preset coordinate slices.

The exact regular Taylor campaign uses rational input values and orders 3 to 8. A nonzero leading coefficient permits the analytic IVP theorem for real $m$ on the positive chart. The Laurent example separately has a convergence disk proved by contraction. Rotation alone leaves two independent variables, while rotation plus time and bed drift leaves only radius. Fixed boundary geometry can exclude translations admitted by interior equations.

## Annular quotient and learned profile

On the selected rank-2 annular action, the invariant chart leaves one radial profile. $V$, $W$, and $Z$ are then recovered exactly, and a learner on this chart approximates only that profile, or its coefficient map in the drift $c$.

The selected generators are the commuting rotation $R=-y\partial_x+x\partial_y-v\partial_u+u\partial_v$ and the drift $T_c=\partial_t+c\partial_B$. For $r>0$ both the point orbits and the base orbits have rank 2, so the invariant graph is $h=H(r)$, $\mathbf w=V(r)\mathbf e_r+W(r)\mathbf e_\theta$, and $B=Z(r)+ct$. On the wet throughflow chart ($C_1\ne0$), the undivided profile equation is $\Delta_c H'=N$, with $V=C_1/(rH)$, $W=C_2/r-fr/2$, $Q=C_3/r-cr/2$, and $Z'=P_Z$. When $V=0$, azimuthal momentum no longer fixes $W$; prescribing $W=-fr/2$ and $C_3=0$ recovers the explicit bowl by specialization. Rotation alone leaves a PDE system in $(t,r)$. At fixed $m=3$ the six generators span the parameter-independent affine kernel (rank 50 of 56); [the follow-up kernel](future_work/kernel.md) proves that only five persist across the exponent box. Neither result classifies unrestricted planar point symmetries.

The four sampled tasks in the data table are separate scalar equations. Bed drift, printed $P$, and the material travelling wave each use their own reduced operator and traces. The exchange task learns the offset $b(t)$ after the swirl fixture $V=0$, $W=\omega r$, $D_a=0$ on a quotient that still has coordinates $(t,r)$.

The annular generators are the kernel of that declared affine determining system. The profile ODE is the governing system pulled back to the selected invariant graph. The crossing statement adds the saddle hypothesis, the frozen parameter slice, and an external existence argument. The slice $g=K=G=f=C_1=C_2=1$, $C_3=c/2-15/16$ makes $(r,H)=(1,1)$ critical. Saddles in this slice require $c<-77/12$. At $c=0$ the same critical point has a negative slope discriminant. In the compact dissertation the displayed proof is the disk-algebra contraction of the desingularized equation, identified there as a Briot–Bouquet equation. The annular note applies Teschl's stable-manifold theorems, Theorems 9.4–9.6, to the reduced planar field $(D,N)$. Printed $P$ remains a transcribed scalar equation under a separate audit. The ball-contraction bound used for a profile defect is a general fixed-point fact about the chosen operator.

## Where ansätze enter

| Layer | Form used | What justifies or removes the restriction |
|---|---|---|
| Point generator | Affine trial fields in the planar $E_2$ search | Unrestricted determining coefficients and free jets remove the affine assumption in all three $1+1$ equations. The planar kernel retains its searched-class scope. |
| Invariant graph | $Q_X=0$, for example $\phi=tF(s/t)$ and axisymmetric fields | This graph follows from the chosen subgroup's characteristic equations on a transverse chart. The choice to study its invariant family is a restriction on solutions. |
| Singular prefix | $F\sim-w_0/\sigma$ at the material cubic pole | Leading-order balance selects the parameter relation on this branch. The disk-algebra contraction proves the analytic remainder after the prefix is factored. At an annular saddle, the desingularized vector field supplies the slopes directly. |
| Physical benchmark | $V=0$, $W=\omega r$, $D_a=0$ for exchange | Exact substitution verifies this prescribed swirl family. Solving the time-radius quotient with general traces would remove this benchmark restriction. |
| Approximation | Trace lift plus a Taylor, Chebyshev or smooth neural remainder | The trace factor enforces the initial derivatives independently of architecture. Replacing the basis changes the approximation errors and cost, so all methods are checked against the same original residual and held-out traces. |

The iterations are finite Taylor and Laurent coefficient recurrences and contractive maps for the local analytic branches.

## Data and benchmark meaning

| Case | Input | Computed | Independent check |
|---|---|---|---|
| $E_1$ bed drift | $m=2,g=1,K=1/2,p=u(0)^2$ | $Y=u^2$ and $h,u,B$ | Closed-form affine $Y$ and original Exner balance |
| $P$ shear graph | $m=1,F(1)=0,F'(1)=1/2,tF''=p$ | Profile position at $s=1.25$ | Exact logarithmic profile and third-order residual $(tF'')'$ |
| $M\to E_1$ travelling wave | $m=2,c=-1,\beta=1/10,k=1/5,p=F'(0)$ | Material velocity/depth and bed at fixed time | The original Exner defect on this lift is $\beta((F')'-k)$ |
| Exchange swirl | Fixed swirl and radial bed; $p=b(0)$ | Time-dependent bed and mobile-load offset | Exact exponential, five balances, throughput $rQ_r=1/20$ |

These dimensionless tests use constructed data. Fit inputs are five prescribed traces and 24 interior midpoints per trace. Exact values enter evaluation only. The liquid cell $v_1=v_0+\tanh(\gamma)\odot\tanh(A_1v_0)$ is a small adaptation of [Tao, Wang and Liu](https://doi.org/10.1016/j.cpc.2026.110237). SciPy optimizes both the feature parameters and readout. Chebyshev solves each requested trace from the reduced operator. Taylor uses two linked regular expansion charts. Both controls and the neural model impose the same traces. The logs report sampled errors, original residuals and elapsed time. The older fixed-tanh experiment remains an explicitly identified archive.

The material ML entry also exposes a series evaluator for the proven cubic pole, with separate position and gradient tail estimates.

## Historical original Klausen comparison

Replay the original algorithm at [upstream commit 178c414](https://github.com/oduwancheekee/liesolver/tree/178c4142598ea9cd6398a6180773becea48a17a2). In a checkout of that revision, install the upstream dependencies and run:

~~~sh
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MPLBACKEND=Agg python main.py configs/heat_1d.yaml
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MPLBACKEND=Agg python main.py configs/wave_1d.yaml
~~~

The same two steps are bundled in `bash bin/run_klausen_original.sh /path/to/pinned/checkout`. The runner checks the exact upstream revision and then runs the original commands and the independent comparator.
From this repository run `python bin/verify_klausen.py heat /path/to/local/heat/model.npz` and its `wave` counterpart. The checker reimplements the trained brick maps, using an integrated heat Fourier reference and the odd-periodic d’Alembert wave reference. Generate the checkpoints locally before passing them to the checker. The table records the first replay. Repeating the original workflow gave slightly different numerical values with the same threshold outcomes. The wave data have a corner mismatch of $e^{-12.5}$, so the comparison samples positive time and interior positions.

| Configuration | Bricks | Original MSE | Independent relative $L^2$ | Original $9\times10^{-7}$ threshold |
|---|---:|---:|---:|---|
| Heat | 40 | $1.951\times10^{-6}$ | $7.012\times10^{-4}$ | Above threshold at budget |
| Wave | 9 | $8.611\times10^{-7}$ | $4.342\times10^{-3}$ | Met |

## Planar symbolic checks and river-bend benchmark

`python3 delivery/verify_planar.py` (stage of `reproduce_all.sh`, about 4 s) checks 42 exact SymPy identities and writes JSON to stdout; the maintained replay saves it in `build/reproduction/verify_planar.json`: the potential lift and reverse recovery of the three Eulerian balances, admission of $R$ and $T_c$ for every $(m,K,G,f,g,c)$, the radial integrals and $\Delta_cH'=N$, the anchored crossing for symbolic $f$ (determinant, $c_*$ at $f=0$, the $f=1$ review formula), the convex bowl ($f>0$) and the drift family with its lower bound $U\ge1/2$.

`bash delivery/reproduce_ml.sh` (pinned [requirements-ml.txt](requirements-ml.txt), single-threaded CPU execution, under 1 min) runs the live SymPy-AST transcritical Briot–Bouquet benchmark on the $f=0$ bend saddle branch and writes receipts to [logs/planar_ml/](logs/planar_ml/):

| Script | Receipt | Content |
|---|---|---|
| [planar_ode_experiments.py](planar_ode_experiments.py) | `planar_ode_results.json`, `discovery_results.json`, `weights_lnn_pinn.npz`, `draft/figures/planar/*.dat`, `numbers*.tex` | Unified CPU runner (`--mode {all,forward,figures,discovery}`): compiles `discover_planar_e2()` `ReducedODE` AST directly in memory ([planar/model.py](planar/model.py), [planar/classical.py](planar/classical.py), [planar/bench.py](planar/bench.py)); checks solvability gates; runs parameter box $m\in[1.5,3.5]$, $k=K/G\in[2,10]$, $\delta=\gamma_*-\gamma\in[1,3]$ (48 train seed 27, 8 held-out test seed 29); evaluates $K=16$ Taylor germs, `Taylor + DOP853` references, 1D Chebyshev vs. `LNN-PINN`, Cauchy majorant & $f>0$ bowl controls, exports LaTeX macros (`numbers.tex`, `numbers_discovery.tex`) and PGFPlots `.dat` tables (Ch. 2–4), and executes the Chapter 4 noisy synthetic backward discovery ($\sigma\in\{0..5\}\%$) and forward Lie-equivariance (`RK45` scaling & $SO(2)$ rotation) benchmarks |

The current forward table uses `numbers.tex`; the historical inverse table uses `numbers_discovery.tex`, and the separate observation-only table uses [its own receipt](logs/data_discovery/observation_only.json). The Madrid defense retains an earlier snapshot. Local analytic existence and defect or tail inequalities use Cauchy majorants and contraction arguments under the stated hypotheses. `DOP853` reference continuation and sampled parent-PDE residuals on $r\in[0.85,2.0]$ are separate numerical checks, not enclosures on that interval. Earlier outward-rounded `float64` interval-barrier and 5-route continuation scripts (`parameter_experiments.py`, `parameter_bounds.py`, `verify_parameter_neighborhoods.py`, `compare_continuation.py`, `planar/certify.py`) are preserved intact in [`../.old/2026-11-27-interval-and-multiroute-archive/`](https://github.com/CarlXerophilem/Lie-ML_PDES/tree/dc9a44517a85312fe09945d94b9a7a5e0aba4ef7/.old/2026-11-27-interval-and-multiroute-archive).

## Remaining validation

The $P$–$M$ comparison and continuation are deferred. The [audit archive](https://github.com/CarlXerophilem/Lie-ML_PDES/tree/dc9a44517a85312fe09945d94b9a7a5e0aba4ef7/.old/2026-11-23-repository-audit) retains the prototype without making it part of the manuscript’s verification. Exhaustive singular classification and unrestricted planar classification remain open. On the eight forward-test tuples, the median of the maximum sampled depth discrepancy against the numerical reference is $2.11\times10^{-3}$ for the LNN–PINN and $3.70\times10^{-11}$ for Chebyshev collocation. This is a comparison on the specified synthetic test set. The follow-up proves local results in one anchored slice at and above the saddle threshold; global fold continuation and jump selection remain open. The bounded wet FV and measured-data studies do not establish a general coupled IBVP, turbulent friction closure, or field-calibrated PDE.

## Deterministic symbolic Lie reducer and unparsed ML handoff

The [symbolic Lie reducer](lie_reduce/README.md) discovers point symmetries directly on complete jet spaces (`JetSpace`), enumerates rank $d-1$ subalgebras from combinations of basis generators, constructs matrix-exponential orbit charts, eliminates variational first integrals while preserving all symbolic parameters, and hands live SymPy `ReducedODE` ASTs directly in-memory to [`_profile_learning.py`](_profile_learning.py) and [`planar/bench.py`](planar/bench.py) without string parsing or hardcoded ODE profiles.

Legacy scripts previously in `bin/legacy/` (including `check_multid.py` and per-model verifiers) remain preserved in the pinned Git snapshot at commit `dc9a445` and indexed in [`.old/CoT.json`](../.old/CoT.json).
