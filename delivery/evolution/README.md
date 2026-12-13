<!-- Math rendering: GitHub MathJax / KaTeX compatible LaTeX. Use $...$ or standalone $$ blocks; no custom macros or injected scripts. -->

# Independent evolution and inverse tests

Run from the repository root in a fresh Python 3.12 environment. The viewer needs no JavaScript build, GPU or trained weights.

~~~sh
python -m pip install -r delivery/requirements-live.txt
python delivery/reproduce.py demo
~~~

The server checks both reductions before opening the browser. Use `--port 0` for a free port or `--no-browser` to open the printed loopback URL yourself. Close the page to discard its arrays and stop the stream. Press Ctrl+C in the terminal to stop the server. Only the point operators and the measured inputs can be reused. Browser responses specify `no-store`. Seeking recomputes the same substeps from the beginning without saving frames.

| View | Try this | What it tests |
|---|---|---|
| 时间演化 | Play or seek, change the point count, switch between $h,V,W,B$ and drag either view | The unstructured cloud and the quotient ODE share initial data and independently advance in physical time. The two panels use one scale. |
| 横向通量 | Enable it once with symmetric data, then enable 床面扰动 | The lower map compares the two **PDE** bed fields at equal times. The continuous cancellation can leave a small discretization residual. Its signed scale is separate from the two main panels. The unperturbed ODE still describes the symmetric orbit. |
| 径向延拓 | Inspect the four traces and the principal matrix check | Radius is the independent coordinate here. Both integrators retain the slope as a fifth state. |
| 实测检验 | Choose a run, bed transition or fishway channel | Only measured quantities are scored. The application never fills missing velocity or bed fields with a simulated state. |

## Reproduce Section 4.4

~~~sh
python delivery/reproduce.py tests
python delivery/reproduce.py coverage --output-dir build/live
python delivery/reproduce.py evolution --samples 512 --workers 4 --output-dir build/live
python delivery/reproduce.py inverse --samples 64 --workers 2 --output-dir build/live
python delivery/check_evolution_report.py --source build/live
python delivery/reproduce.py demo --offline
~~~

`inverse` downloads missing measurements once. The viewer also fetches them on first use of each data tab unless `--offline` is set. The time and radial views work without downloads. Keep the raw caches for disconnected use. If a download is interrupted, repeat the command. The reader checks digests and the ordered case inventory. Never disable TLS validation to complete a download.

The default experiment sizes are 64 forward and 16 inverse draws. The publication uses the counts above, seed 1308225, one BLAS thread per process and the [recorded packages](../logs/evolution/inverse-run.json). Omit `--workers` for a serial run. The parent draws the Latin hypercube once and collects diagnostics in index order. Workers compile their own verified operators and return no states. Change `--seed` for a new Latin hypercube. A seed in the viewer requests a single draw, not a row in a larger hypercube. Complete reports contain errors, counts, symmetry checks and failure reasons. They contain no solution arrays, fitted weights or predicted maps. The checker compares the displayed figures and tables with the [frozen diagnostics](../logs/evolution/). Last digits near roundoff can differ across environments. Use `python delivery/reproduce.py audit` to check the committed inputs without rerunning the experiments.

## Equation and search scope

1. [scope.py](scope.py) checks the generic affine point class of all six registered systems. It calls the independent [smooth determining-row checks](../future_work/point_audit.py) and the [arbitrary-bed calculation](../lie_reduce/bed.py). Point generators and graph sections exclude jets and unevaluated derivatives. Differentiation in prolongation, the given flux law and the numerical balance is essential. A failed search is not evidence of absence outside its class.
2. In Cartesian coordinates, autonomous, bed-datum independent, rotation-covariant $C^2$ fluxes of depth, velocity and bed gradient share five parameter-independent affine generators. The weight-three subclass also admits dilation. [transverse.py](transverse.py) checks a distinct transverse flux whose divergence vanishes for radial data. Even observing the whole symmetric state cannot resolve that ambiguity.
3. [quotient.py](quotient.py) selects the cubic rotation and dilation by base action from the determining kernel. It checks rank two, transversality, closure, tangency and the complete pullback. Numerical linear solves evaluate the leading derivatives of the implicit system. The independent radial chart uses rotation with time and bed translation.
4. [cloud.py](cloud.py) advances all four balances on scattered sites in a log-radius tile with angular periodicity and the dilation action across adjacent tiles. No inlet, wall or outlet trace is prescribed. [cartesian.py](cartesian.py) checks all four parent residuals at independent locations. [regularity.py](regularity.py) verifies the differential blocks in Appendix A.4. The local proof assumes $m=3$, regular scale-periodic data, positive depth, nonzero speed and positive bed diffusivity. Sample checks do not extend the proof through a critical point or shock.
5. [experiments.py](experiments.py) declares the sampling bounds and refinement tests. [known.py](known.py) queries a withheld gauge at unit radius from a separate cloud of 1,024 points, fits three coefficients at six times given gravity and the initial state, then scores the following two times. A successful fit and full local sensitivity rank do not imply a unique physical law.

## What the two solvers share

The verified action supplies the initial data and the location of each query. The only common inputs after initialization are the physical coefficients and requested times. The full solver receives no section values or ODE derivatives during the evolution.

| Step | PDE path | ODE path |
|---|---|---|
| State | Four normalized Cartesian conserved quantities at every site | Four variables on a transverse section |
| Space | Random proposals on the periodic log-radius and angle chart. Minimum separation is 0.6 times the nominal spacing. | Reconstruct by the group action only when a comparison is requested. |
| Update | Cubic generalized moving least squares on 24 neighbours, then SSPRK3 with an advective and diffusive step limit | DOP853 on the implicit system, independently checked with Radau |
| Readout | Interpolate at 64 withheld locations shared across three resolutions | Evaluate at those exact locations |

The [GMLS approximation](https://doi.org/10.1093/imanum/drr030) uses local Cartesian offsets in units of the query radius. A periodic image carries the corresponding dilation weight. SVD checks both rank and polynomial reproduction. Damping acts on the residual of the local value fit. The mass and bed diagnostic is a sampled mean-balance error. Local flux differentiation does not impose exact integral conservation.

The refinement run uses 256, 1,024 and 4,096 independently generated sites per draw. The first eight draws also test smooth perturbations in both spatial coordinates. Reordering all sites, rotating and dilating the cloud and transforming the data must commute with a time step. A deliberate omission of velocity rotation on **both** paths checks that this test can fail. Scale-periodic identification selects a Cauchy class without prescribed boundary values. Only the rotation and dilation subgroup and point relabelling are tested for the discrete scheme.

[Offline tests](../future_work/test_evolution.py) disable `Mesh.advance` while driving the live, forward and inverse pathways. A separate experiment compares a perturbed cloud against the [earlier polar finite volumes](balance.py) at matching physical locations. Run that control by itself from the repository root with `python -m unittest delivery.future_work.test_evolution.Dynamics.test_off_orbit_against_legacy_balance`.

## Comparing sensor readings

Before fitting, [instruments.py](instruments.py) applies the same five operators to both independent time integrations. Depth, both horizontal velocity components and bed increments use 64 withheld sites. Another 64 uniformly sampled angles give water and sediment fluxes across the unit circle. Nine equally spaced times define four Simpson intervals for sediment transport. The cloud supplies local cubic bed slopes. The other path differences the lifted bed at relative radial offsets of $10^{-5}$. Common quadrature errors are invisible to this comparison.

The results under `known_family.readout` are dimensionless RMS discrepancies. The site at unit radius and zero angle is reserved for the inverse fit. Its withheld times, the spatial probes and the circle readings never enter the fit. No simulated initial state is assigned to a field experiment.

## Measurements and holdouts

[measurements.py](measurements.py) reads the pinned releases. [observations.py](observations.py) learns an observable relation only after choosing the holdout groups. Gaussian features use at most 64 training centres sampled without replacement with seed 401. The ridge on the centred Gram matrix is $10^{-4}$ times the training size. Ordinary features use training standard deviations and width equal to the square root of the feature count. Spatial coordinates share one scale with width 0.32, so changing the horizontal frame preserves distances.

| Source and raw cache | Input and validation |
|---|---|
| [QM4ZOO](https://doi.org/10.57745/QM4ZOO) · `build/inlet` | [24 meter files](../future_work/inlet.sha256), 45 clips, 95 reported mass rows. Split by upstream configuration. Use the logarithm of active metered discharge and the feed-active fraction. Compare log mass with a linear log-meter control. |
| [Segovia-Burillo et al., Kinect v2](https://zenodo.org/records/17777387) · `build/future-dambreak` | Six cases, 41 selected HDF5 files. [Bounded ZIP reads](../future_work/dambreak_fetch.py) require exact HTTP ranges. Hold out each geometry family. Use previous increments, cumulative change, event and prior-centred survey levels. The surface frame is nearest 1.5 s in the previous event. O4 lacks the second frame. Average the 11 map RMSEs equally. |
| [Soage Quintáns, A Coruña v1](https://zenodo.org/records/16787119) · `build/fishway` | Read the two experimental fishway arrays in the Fe et al. validation archive. Hold out each of five contiguous strips per channel. Score depth and horizontal velocity components separately in native units against nearest neighbours. No sites coincide within $10^{-6}$ horizontal units. Point velocities are not assumed to be depth averages. |

For the separate QM4ZOO integral test, 13 runs have complete mass labels and active duration within 5% of four nominal hours. Sum reported masses by hour. Integrate eight Gaussian basis functions over active inlet readings separately for feed on and off, plus an intercept. Use the 5th to 95th training percentiles for centres, half the training standard deviation for width and bounded least squares augmented by $0.1 I$. Repeat with the three internal cuts shifted by ±2% of the active duration. This checks a timing assumption without claiming synchronized clocks.

The discharge map misses a point direction that fails the continuity equation. The held-out scores support comparisons of observable predictors. Resolving the parent PDE requires further synchronized local measurements and suitable excitation. The ideal experiment and the three data sources stay separate.
