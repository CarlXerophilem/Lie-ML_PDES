# Follow-up research and PDE generator

[Smooth point symmetries and the QM4ZOO inverse problem](point_audit.md) derives the common interior algebras without assuming polynomial coefficients and tests why the observed discharge cannot select a PDE.

[Section 5.3 follow-up with measured inlet forcing, Kinect surface maps, higher resonances and a wet dam break](continuation.md) | [Experimental figure](../../draft/figures/planar/measured_followup.png)

The generator emits **two named, manually parameterized (2+1)D SVE
templates**, not a learned PDE. The common affine generator kernel and a
flat-bed linear stability result are exact. The active bounded scheme and
real-data predictors have their own tests and do not inherit that theorem.

| Evidence | Result | Limit |
|---|---|---|
| [Shared affine kernel and Fourier bound](kernel.md) | Five common interior generators; exact rank 51 of 56; uniform linear $L^2$ estimate for moving, flat-bed E₂ with $f=0$. | No fixed-tuple classification, nonlinear/critical-profile stability or active-Shields stability. |
| [Track 1: critical points and jumps](critical.md) | Pinned threshold unfolding, slow and fast graph behavior, exact node resonance curves; obstructed and compatible order-two examples; local stationary weak jump. | Local anchored slice or stated continuous-bed weak extension only; no global jump selection or all-order obstruction classification. |
| [Track 2: bounded wet FV](ibvp.md) | Single-grain threshold, drag and impermeable boundaries. Stepped lake preserved to roundoff, two volume budgets closed, near first-order manufactured refinement. | No matched external FV/DG replay, no global coupled CFL/entropy certificate or drying. |
| [Track 3a: QM4ZOO outlet models](flume.md) | 24 measured runs after correcting the run 33/34 join; threshold hybrid and grain learner do not consistently improve classical out-of-group controls. | Same-flume conditional outlet observations; no local closure coefficients. |
| [Track 3b: Kinect bed-map models](dambreak.md) | Six cases, 12 next-event maps. Linear ridge improves on persistence; tested nonlinear features do not overall. | Whole configuration-family holdout, conditional on earlier measured maps; no transient depth/velocity/bed assimilation. |

[Independent review](review.md) · [Run contract and claim ledger](run_contract.json) ·
[Machine-readable receipts](../logs/future_work/)

The claim ledger freezes the original follow-up run. In particular, its
build hashes refer to the pre-revision manuscript and PDF, not the current
dissertation files.

From the repository root, with Python, NumPy, SciPy and SymPy:

```powershell
$env:OPENBLAS_NUM_THREADS='1'
$env:OMP_NUM_THREADS='1'
python delivery/future_work/critical.py
python delivery/future_work/ibvp.py
python delivery/future_work/flume.py
python delivery/future_work/verify_kernel.py
python -m unittest discover -s delivery/future_work -v
```

The optional [spatial-map replay](dambreak.md) uses version-pinned public
byte ranges and an isolated h5py install. No paid compute is needed.
To emit either model with manual, uncalibrated example parameters:

```powershell
python delivery/future_work/kernel.py e2 delivery/future_work/e2_params.json --boundary open_annulus
python delivery/future_work/kernel.py shields delivery/future_work/shields_params.json --boundary closed_rectangle
```

The annular geometry alone does not imply boundary/initial-data invariance.
The LNN–PINN in the dissertation remains a synthetic annular experiment. There is no mode that exports a field-calibrated model from
the ML reports; outlet aggregates and sequential dry-bed maps do not meet
the observation and held-out identification requirements.
