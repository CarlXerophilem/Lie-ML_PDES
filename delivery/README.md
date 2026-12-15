<!-- Math rendering: GitHub MathJax / KaTeX compatible LaTeX. Use $...$ or standalone $$ blocks; no custom macros or injected scripts. -->

# Reproduce the SVE experiments

### Simple `delivery/` Layout & Entry Points

| Role | Files / Packages | Purpose |
|---|---|---|
| **Primary Runners** | [`reproduce.py`](reproduce.py), [`reduce_pde.py`](reduce_pde.py), [`build_pdfs.sh`](build_pdfs.sh) | Unified replay profiles (`symbolic`, `audit`, `points`, `tests`, `coverage`, `evolution`, `inverse`, `closed_loop`, `validity`), `lie-reduce` CLI, and 4-pass PDF compilation |
| **Core Libraries** | [`lie_reduce/`](lie_reduce/), [`planar/`](planar/), [`evolution/`](evolution/), [`formal/`](formal/), [`future_work/`](future_work/) | Jet-space SymPy reducer & Lagrangian Gate 0, Briot–Bouquet Chebyshev/DOP853 solvers, fixed-feature moving-frame fit & observation checks, Lean 4.33.0 proofs |
| **Symbolic & Audit Scripts** | `symbolic_*.py`, `reproduce_sve2026.py`, `verify_planar.py`, `check_thesis_*.py`, `check_global_local_validity.py`, `check_evolution_report.py`, `emit_compact_receipt_macros.py` | Reproduce exact symbolic claims, uniform $m=5$ rows, 42 planar identities, 5-tier global/local/credibility checks, and read-only receipt validation |
| **Dossiers & Frozen Receipts** | [`VERIFICATION.md`](VERIFICATION.md), [`TODO.md`](TODO.md), [`ISSUES.md`](ISSUES.md), [`lie_backbone_guide.md`](lie_backbone_guide.md), [`logs/`](logs/) | Verification contract, restricted synthetic replay, literature comparison, open questions and aggregate diagnostics |

Start at the repository root with Python 3.12. Create a fresh environment with
`python -m venv .venv`. Activate it with `.\.venv\Scripts\Activate.ps1` in
PowerShell or `source .venv/bin/activate` in Bash. If PowerShell blocks
activation, use `.\.venv\Scripts\python.exe` in place of `python` below.

~~~sh
python -m pip install -r delivery/requirements.txt
python delivery/reproduce.py
python delivery/reproduce.py tests
~~~

The first replay should print `basis=4` and `verified=1`. Open
`build/reproduction/smoke/E1.json` and inspect `reductions[0].reduced_equations`.
The tests run offline. For symbolic work alone, `python -m pip install -e .`
installs the reducer and SymPy without the numerical stack.

## Local HTML5 experiment

~~~sh
python -m pip install -r delivery/requirements-live.txt
python delivery/reproduce.py demo
~~~

The [experiment guide](evolution/README.md) covers the time and radial coordinates, three measured sources and reproducibility commands. No trained model is needed. Only the data tabs fetch public observations. Pass `--offline` to disable downloads.

## Choose one experiment

Run `python delivery/reproduce.py NAME` in either shell. Use `--help` to list
the choices. The runner works from other directories too if you give it
the path to the script. Keep Python assertions enabled.

| NAME | What to expect | Where to read the code |
|---|---|---|
| `demo` | Open the local viewer. Add `--no-browser` or `--port 0` as needed | [Server](evolution/server.py) and [HTML](evolution/web/index.html) |
| `coverage` | Check all registered point models, arbitrary flux classes and exclusion of differential generators | [Scope](evolution/scope.py) |
| `evolution` | Compare a random cloud with a time quotient, then check the radial chart. Use `--samples 512 --workers 4` for the paper | [Mesh-free solver](evolution/cloud.py) and [forward tests](evolution/experiments.py) |
| `inverse` | Three real datasets and a controlled inverse test. Use `--samples 64 --workers 2` for the paper | [Observation operators](evolution/observations.py) and [controlled inverse](evolution/known.py) |
| `smoke` | One Eulerian quotient, the default | [CLI](lie_reduce/cli.py) and [equations](lie_reduce/models.py) |
| `symbolic` | Five dissertation reports, including 9 sections and 23 Taylor jets | [Source replay](reproduce_sve2026.py) and [verification guide](VERIFICATION.md) |
| `points` | Smooth point checks without assuming polynomial coefficients | [Calculations](future_work/point_audit.py) and [proof scope](future_work/point_audit.md) |
| `audit` | Check the manuscript, scalar resonances and published plot data without writing to the draft | [Source selection](manuscript.py) and [receipt checks](emit_compact_receipt_macros.py) |
| `closed_loop` | Restricted synthetic flux fit and independent cloud comparisons | [Inputs, controls and scope](VERIFICATION.md) |
| `tests` | Offline unit tests for the follow-up experiments | [Test examples](future_work/test_point_audit.py) |
| `flume` | 24 runs using bundled outlet tables, no download | [Join and holdouts](future_work/flume.py) |
| `inlet` | Meter and inverse checks. Fetches missing [pinned records](future_work/inlet.sha256) into `build/inlet` | [Loader](future_work/inlet.py) and [inverse calculation](future_work/qm4zoo_inverse.py) |
| `numerics` | Critical points, wet-flow tests, resonances and shared kernel | [Experiment index](future_work/README.md) |
| `maps` | 12 bed predictions and 11 paired surface comparisons. Requires the cache below | [Map analysis](future_work/dambreak.py) |
| `ml` | CPU training, figure tables and synthetic inverse benchmarks. Uses a separate environment | [Benchmark stages](planar_ode_experiments.py) |

Except for the memory-only viewer, results go to `build/reproduction/NAME/`. The file `NAME-run.json` records
the interpreter, package versions and output names. Use `--output-dir PATH`
to keep a second run. A failed computation leaves the previous reports in
place. Compare mathematical checks, split membership and errors within
tolerance. Timing, source hashes and floating-point rounding can change.
The published [logs](logs/) remain separate.

### Optional maps and figures

~~~sh
python -m pip install -r delivery/requirements-maps.txt
python delivery/future_work/plot_inverse.py --output build/outlet.png
python delivery/future_work/dambreak_fetch.py --surface
python delivery/reproduce.py maps
python delivery/future_work/plot_measurements.py --output build/measurements.png
~~~

The outlet figure uses the bundled tables. The fetch command downloads
selected public [Kinect files](future_work/dambreak.md). The measurements
figure uses the cached O2 fields and the published inlet and map scores.

### Optional training

In a separate virtual environment install
`python -m pip install -r delivery/requirements-ml.txt` and run
`python delivery/reproduce.py ml`. Its numerical pins follow the
[published environment](logs/planar_ml/planar_ode_results.json).
The older `bash delivery/reproduce_ml.sh` command writes directly into the
published logs and manuscript figure directories.

### Read the symbolic code

Start with [models.py](lie_reduce/models.py) for the equations, then
[jets.py](lie_reduce/jets.py) for total derivatives and prolongation.
[determining.py](lie_reduce/determining.py) builds the symmetry checks.
[reduce.py](lie_reduce/reduce.py) and [multid.py](lie_reduce/multid.py)
construct the quotients. The [dissertation](../draft/dissertation_wku_compact.pdf)
states the hypotheses for using them.

---

## 1. How It Works

On a verified transverse invariant chart the pipeline maps a system of nonlinear PDEs to reduced ODEs and numerical/learned profiles in five strictly symbolic-to-AST stages, without parsing PDE formula strings, preset ODE profiles, or hardcoded similarity coordinates in the symbolic core:

1. **Complete Jet-Space Specification (`lie_reduce/jets.py`, `lie_reduce/spec.py`)**:
   A PDE system $\Delta(x, u^{(k)}; \mu) = 0$ is compiled directly in SymPy on a complete jet space $J^k(\mathbb{R}^d, \mathbb{R}^m)$ via `JetSpace` and `PDESpec`. `PDESpec.shell_certificate()` verifies a square, explicitly solvable principal derivative block, nonvanishing principal Jacobian on shell, and nonvanishing denominators on the declared positive cone.
2. **Infinitesimal Prolongation & Parameter Strata (`lie_reduce/determining.py`, `lie_reduce/hidden.py`)**:
   Point generators $X = \xi^i(x,u)\partial_{x_i} + \eta^a(x,u)\partial_{u^a}$ are prolonged to order $k$ via total derivatives $D_i$ and constrained by $\mathrm{pr}^{(k)}X(\Delta)\big|_{\Delta=0}=0$. Symbolic affine powers such as $u^m$ and $(u^2+v^2)^{(m-1)/2}$ are normalized into independent positive base symbols before polynomial jet splitting.
   - `--smooth-check` replays uniform determining rows on the registered $P,M$ charts. For $E_1$ it eliminates forced dependencies before splitting affine coefficients. See the [point audit](future_work/point_audit.md) for the independent proof checks and shared planar families.
   - `--strata` extracts exact pivot-minor factors of $\mathsf{A}(\mu)a = 0$ and power resonances, deciding every candidate jump stratum by exact specialization (`{E1: [0,3], P: [0,1,3], M: [0,3]}`).
3. **Canonical Basis & Subalgebra Enumeration (`lie_reduce/algebra.py`)**:
   Discovered generators are RREF-normalized into a deterministic basis (`X1..Xn` or `Y1..Yn`). Closed, projectable rank $d-1$ subalgebras $[\mathfrak{h}, \mathfrak{h}] \subset \mathfrak{h}$ are enumerated from basis singletons and symbolic linear combinations $X_i + \alpha_1 X_j$.
4. **Matrix-Exponential Orbit Quotient & First-Integral Elimination (`lie_reduce/multid.py`, `lie_reduce/reduce.py`)**:
   A transverse coordinate slice and matrix-exponential flows construct the orbit chart and invariant surface. Check the reduction identity:

   $$
   \Delta(z,\mathbf{v})=\mathsf{M}(z,\mathbf{v})\,\mathcal{E}[F](z).
   $$

   The matrix must be independent of the profile, with determinant nonzero on the local chart. Search the integrating factors from $\{1,z,z^{-1},z^2\}$ using the Euler operator:

   $$
   \mathsf{E}_a(\mu_{\ell}\mathcal{E})=0
   \quad\Longrightarrow\quad
   \mathcal{I}_{\ell}(z,F,F')=C_{\ell}.
   $$

   First integrals eliminate algebraic and cyclic profiles when possible while retaining the symbolic physical and integration parameters.
5. **Unparsed In-Memory AST-to-Solver Handoff (`_profile_learning.py`, `planar/model.py`, `planar/classical.py`, `planar/bench.py`)**:
   - **Regular branches ($\Delta_c \neq 0$)**: `Case.from_reduction` compiles the live SymPy `ReducedODE` AST directly in-memory (`sp.lambdify` + AST power-series traversal) to run linked two-chart Taylor recurrence, linear/nonlinear Chebyshev collocation, and a trace-exact gated residual cell (`LNN-PINN`), selecting admissible solvers solely via trace error ($\le 10^{-8}$) and governing-balance residual ($\le 10^{-6}$).
   - **Transcritical saddle branches ($\Delta_c = N = 0$ in $E_2$)**: `planar/model.py`, `planar/classical.py`, and `planar/bench.py` ingest the live SymPy `ReducedODE` AST from `discover_planar_e2()`, verify the three solvability gates automatically, compute exact Briot–Bouquet slopes $\ell_\pm$ and $K=16$ Taylor germs, continue inward/outward with `DOP853` (equipped with sonic/dry-bed terminal events), and compare classical 1D Chebyshev collocation against a crossing-exact joint-parameter `LNN-PINN` remainder network on $r\in[0.85,2.0]$. (Earlier outward-rounded interval-barrier and 5-route continuation scripts are preserved under [`../.old/2026-11-27-interval-and-multiroute-archive/`](https://github.com/CarlXerophilem/Lie-ML_PDES/tree/dc9a44517a85312fe09945d94b9a7a5e0aba4ef7/.old/2026-11-27-interval-and-multiroute-archive).)

---

## 2. How to Run

Install dependencies from the repository root (`Python 3.10+`, `SymPy 1.14`):

```sh
python -m pip install -e .
# Optional regular profile comparison: python -m pip install -e ".[regular]"
```

### General Single-Entry Symbolic PDE-to-ODE Reducer (`delivery/reduce_pde.py`)

Template:

```sh
lie-reduce --model my_model.py --output build/my_model.json
```

(`--pde` is accepted as an alias for `--model`, `--log` as an alias for `--output`, and positional `<model> [<output>]` is also supported.)

#### Examples with repository PDE specifications

```sh
# Verify one time-translation quotient of the Eulerian system
lie-reduce --model E1 --subalgebra X1 --output build/E1.json
# Optional full symbolic stratum check
lie-reduce --model E1 --strata --smooth-check --output build/E1_strata.json

# 2+1D Cartesian planar SVE (E2): 4 balances -> 3 first integrals -> 1 scalar ODE with all 9 parameters preserved
lie-reduce --model E2_planar \
  --subalgebra "X5 ; X1 + alpha_1*X4" \
  --output build/E2.json

# Built-in shorthand names (E1, P, M, E2_planar, E2_polar, E_exch)
lie-reduce --model M --strata --smooth-check --output build/M.json
```

#### Defining a custom SymPy-compiled PDE file (`my_model.py`)

Create a trusted local Python module exposing `SPEC = PDESpec(...)` (or `build_spec() -> PDESpec`) on a `JetSpace`:

```python
import sympy as sp
from lie_reduce import JetSpace, PDESpec

t, x = sp.symbols('t x', real=True)
u = sp.Symbol('u', positive=True)
nu, mu = sp.symbols('nu mu', positive=True)

jets = JetSpace((t, x), (u,), 2)
eq = jets.D(u, 0) - nu * jets.D(jets.D(u, 1), 1) + u * jets.D(u, 1) + mu * u

SPEC = PDESpec(
    name='damped_burgers_1p1D',
    jets=jets,
    equations=(sp.expand(eq),),
    principal=(jets.jet(0, 1, 0),),
    parameters=(nu, mu),
    conditions=('u>0', 'nu,mu>0'),
    positive=(u, nu, mu),
)
```

Then run:

```sh
lie-reduce --model my_model.py --output build/my_model.json
```

### Full Verification, Planar ML Certification & Manuscript Builds

```sh
# Current exact symbolic and source-paper verification (no training)
bash delivery/reproduce_all.sh

# Run the optional training and synthetic inverse suite in build/
python delivery/reproduce.py ml

# Build vector workflow figures, compact dissertation PDF, and Madrid defense slides PDF
bash delivery/build_pdfs.sh
```

---

## 3. Published experiment logs (`delivery/logs/`)

These are recorded research receipts. Earlier per-model ML and multi-dimensional results are historical; their replay scripts are in [bin](../bin/README.md). Example commands for reading existing receipts must not overwrite them during routine verification.

| Experiment log path | Generating script / command | Contents and verification scope |
|---|---|---|
| [`logs/reduce_E1.json`](https://github.com/CarlXerophilem/Lie-ML_PDES/blob/703afff786b9ef0eab562cc4f99052324f3c585f/delivery/logs/reduce_E1.json) | `python delivery/reduce_pde.py --model delivery/lie_reduce/models.py:euler_spec --strata --smooth-check --ml --output build/reduce_E1.json` | Historical $E_1$ CLI run with 9 subalgebra evaluations, 3 scalar ODEs and ML comparison. The old smooth dimension of zero was a reporting error. See the [point audit](future_work/point_audit.md). |
| [`logs/reduce_E2.json`](https://github.com/CarlXerophilem/Lie-ML_PDES/blob/703afff786b9ef0eab562cc4f99052324f3c585f/delivery/logs/reduce_E2.json) | `python delivery/reduce_pde.py --model delivery/lie_reduce/models.py:planar_e2_spec --subalgebra "X5 ; X1 + alpha_1*X4" --output delivery/logs/reduce_E2.json` | Cartesian $E_2$ rank-2 reduction preserving all 9 symbolic parameters $(C_1,C_2,C_3,G,K,c,f,g,m)$ |
| [`logs/check_multid.json`](https://github.com/CarlXerophilem/Lie-ML_PDES/blob/703afff786b9ef0eab562cc4f99052324f3c585f/delivery/logs/check_multid.json) | Historical receipt (pinned at commit `dc9a445` / `badd273`) | Symbolic $m$-strata on $(E_1,P,M)$, polar vs. Cartesian $E_2$ quotient equality (`0` difference), non-diagonal rotational quotient, and `8/8` seeded $(1\text{--}3)+1\text{D}$ random PDEs passed in-memory to ML |
| [`logs/experiment_lie_E1.json`](https://github.com/CarlXerophilem/Lie-ML_PDES/blob/703afff786b9ef0eab562cc4f99052324f3c585f/delivery/logs/experiment_lie_E1.json), [`P`](https://github.com/CarlXerophilem/Lie-ML_PDES/blob/703afff786b9ef0eab562cc4f99052324f3c585f/delivery/logs/experiment_lie_P.json), [`M`](https://github.com/CarlXerophilem/Lie-ML_PDES/blob/703afff786b9ef0eab562cc4f99052324f3c585f/delivery/logs/experiment_lie_M.json), [`E2`](https://github.com/CarlXerophilem/Lie-ML_PDES/blob/703afff786b9ef0eab562cc4f99052324f3c585f/delivery/logs/experiment_lie_E2.json) | Historical receipts (superseded by `delivery/reproduce_all.sh`) | Written symbolic verifiers for each manuscript PDE family on `JetSpace` |
| [`logs/experiment_ml_E1.json`](https://github.com/CarlXerophilem/Lie-ML_PDES/blob/703afff786b9ef0eab562cc4f99052324f3c585f/delivery/logs/experiment_ml_E1.json), [`P`](https://github.com/CarlXerophilem/Lie-ML_PDES/blob/703afff786b9ef0eab562cc4f99052324f3c585f/delivery/logs/experiment_ml_P.json), [`M`](https://github.com/CarlXerophilem/Lie-ML_PDES/blob/703afff786b9ef0eab562cc4f99052324f3c585f/delivery/logs/experiment_ml_M.json), [`Eexch`](https://github.com/CarlXerophilem/Lie-ML_PDES/blob/703afff786b9ef0eab562cc4f99052324f3c585f/delivery/logs/experiment_ml_Eexch.json) | Historical receipts (pinned at commit `dc9a445`) | Held-out field errors, parent-balance residuals, trace errors, and solver selection across `Taylor`, `Chebyshev`, and `LNN-PINN` |
| [`logs/bed_kappa_u__3_.json`](https://github.com/CarlXerophilem/Lie-ML_PDES/blob/703afff786b9ef0eab562cc4f99052324f3c585f/delivery/logs/bed_kappa_u__3_.json), [`logs/bed_Q_u__.json`](https://github.com/CarlXerophilem/Lie-ML_PDES/blob/703afff786b9ef0eab562cc4f99052324f3c585f/delivery/logs/bed_Q_u__.json) | `python -m lie_reduce.bed --flux '<law>'` | Bed-drift reduction of $E_1[Q]$ for power-law and arbitrary symbolic $C^2$ bedload flux $Q(u)$ |
| [`logs/verify_planar.json`](logs/verify_planar.json) | `python delivery/verify_planar.py` | 42 exact SymPy identities for potential lift, general-$f$ saddle determinant, critical drift $c_*$, convex bowl, and drift lower bound |
| [`logs/planar_ml/planar_ode_results.json`](logs/planar_ml/planar_ode_results.json), [`discovery_results.json`](logs/data_discovery/discovery_results.json) | `bash delivery/reproduce_ml.sh` (`planar_ode_experiments.py --mode all`) | Live SymPy-AST `ReducedODE` solvability gates, Briot–Bouquet $K=16$ Taylor germs, `DOP853` references, 1D Chebyshev vs. `LNN-PINN`, Chapter 2–4 `.dat` & macro export (`numbers.tex`, `numbers_discovery.tex`), noisy backward discovery, and forward Lie-equivariance benchmarks |

---

## 4. Mathematical & Computational Boundaries and Limits

1. **Symmetry search class**:
   - By default, `discover_and_enumerate` searches projectable polynomial point symmetries of declared `--degree` (default `1`, affine in $(x, u)$).
   - The CLI searches polynomial point fields even with `--smooth-check`. Its enumeration excludes contact, generalized, nonlocal and conditional symmetries such as the swirl offset in the exchange model. Run `python delivery/future_work/point_audit.py` for the independent smooth point calculations. Their family-wide results do not classify individual planar parameter tuples.
2. **Exact PDE presentation & principal shell**:
   - `PDESpec` requires exact SymPy rational/symbolic expressions (`sp.Float` coefficients are rejected) and a square principal derivative block of full rank on shell ($\det \partial\Delta/\partial u_{\mathrm{prin}} \neq 0$). Overdetermined or differential-algebraic systems without an explicit square principal block must be completed to involution before calling `reduce_pde.py`.
3. **Subalgebra combinations & orbit-chart quotients**:
   - `enumerate_subalgebras` deterministically tests basis singletons and combinations up to `--max-combo-terms` (default `2`, i.e., $X_i + \alpha_1 X_j$). Exhaustive classification of connected-adjoint optimal systems in dimension $\ge 2$ is not claimed.
   - `orbit_graph` constructs matrix-exponential coordinate charts for affine generators on $(x, u)$ with equal base and point orbit rank $d-1$ on a transverse slice, requiring $\Delta(z,\mathbf{v}) = \mathsf{M}(z,\mathbf{v})\,\mathcal{E}[F](z)$ with profile-free $\mathsf{M}$ and $\det\mathsf{M} \not\equiv 0$. Non-affine generators (e.g., degree at least 2 base fields) are discovered in `discovery.basis` but rejected at the matrix-exponential chart stage unless a section is supplied.
   - On POSIX the CLI defaults to a 20-second timer per quotient. Windows has no POSIX alarm, so the timer defaults to zero there. Discovery itself has no timer.
4. **Variational quadrature & multi-profile elimination**:
   - `integrate_and_eliminate` integrates exact total-derivative balances detected via the Euler operator $\mathsf{E}_a(\mu_\ell \mathcal{E}) = 0$ for multipliers $\mu_\ell \in \{1, z, z^{-1}, z^2\}$ and eliminates algebraically solvable or cyclic profiles. Coupled reduced ODE systems without enough elementary variational integrals remain verified multi-component ODEs (`len(reduced_equations) > 1`) rather than scalar ODEs.
5. **Numerical/ML solver & certification scope**:
   - `_profile_learning.Case.from_reduction` (`--ml`) accepts verified **regular** scalar ODEs of order $1 \le r \le 3$ on bounded intervals where the leading derivative coefficient $\Delta_c$ does not vanish. Its residual gate ($\le 10^{-6}$ on held-out grids) is a **sampled diagnostic**, not a continuous error proof.
   - Transcritical singularities ($\Delta_c(r_*, H_*) = N(r_*, H_*) = 0$) cannot be integrated by generic IVP/PINN routines directly through $r_*$; they require nondegenerate saddle hypotheses ($\det DF(r_*, H_*) < 0$), desingularized Briot–Bouquet germs (`planar/classical.py`), adaptive `DOP853` continuation up to maximal Picard–Lindelöf / second-sonic chart boundaries, and classical Chebyshev collocation (`planar/bench.py`).
   - Direct $P$–$M$ continuation, turbulent bed friction closures, supercritical/fold regimes $c \ge c_*$, and symbolic-ML search for general closures remain open problems.
