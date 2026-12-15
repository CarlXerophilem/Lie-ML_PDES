# Flow & Symmetry

An offline HTML5 companion to Yihong Xiao’s *Parameter-Dependent Lie Symmetries and Semi-Analytical Solutions of Nonlinear PDEs: Saint–Venant–Exner Case Studies*.

## Run

Open [index.html](index.html) in a browser. The demo uses local HTML, CSS, JavaScript and SVG, with no build step, external assets or runtime dependencies. Keep `web-demo/` next to `draft/` for the PDF and LaTeX links.

To serve it locally, run from the repository root:

```powershell
python -m http.server 8767 --bind 127.0.0.1
```

Open <http://127.0.0.1:8767/web-demo/>. Stop the server with Ctrl+C.

## What the experiments show

| Experiment | Manuscript source | Boundary |
| --- | --- | --- |
| Hydraulic crossing | [Radial model and saddle theorem](../draft/dissertation_wku_compact.pdf#page=29), TeX labels `eq:DN`, `thm:critical`, `eq:bend-det` | Anchored, dimensionless `f=0` slice. Both saddle branches are seeded from a quadratic Taylor germ. Local RK4 continues away from the anchor with chart/sign, stability and step-budget checks. A stopped curve is truncated at its last sampled point; the guard itself is not a physical event certificate. No automatic crossing claim for `δ ≤ 0`. |
| Bed drift | [General flux theorem](../draft/dissertation_wku_compact.pdf#page=21), `thm:general-flux`, `eq:global-drift` | Exact Grass-flux solution for the displayed normalization and positive radicand. No general time-dependent solver. |
| Symmetry jumps | [Classification table](../draft/dissertation_wku_compact.pdf#page=18), `tab:algebras` | The plot illustrates the cubic or common-scaling orbits. Dimensions are exact classifications, not estimates from a plotted curve. The printed scalar model and the compatible model are not interchangeable. |
| Forward comparison | [Table E.1](../draft/dissertation_wku_compact.pdf#page=69), `tab:param-results`; [numeric macros](../draft/figures/planar/numbers.tex) | Static transcription of the eight held-out results relative to DOP853. Not a rerun in JavaScript or a field validation. |

The local browser interval is `[0.97, 1.03]`, not the dissertation’s benchmark interval `[0.85, 2.0]`. `H₊` and `H₋` refer to the positive and negative eigenvalues, not the signs of the depth slopes. For the anchored slice, `(Frᵣ²)′(1) = −λ` gives the crossing direction.

## Data-to-PDE workflow

Open [data-to-pde.html](data-to-pde.html), also linked from the lab. No server or upload service is required.

- **Forward:** evaluate the frozen dissertation LNN-PINN checkpoint on the anchored `f=0`, `H₊` family over `[0.85, 2.0]`. The neural remainder gives depth; Simpson quadrature gives the bed. The page compares both against two-sided RK4 and reports a sampled radial momentum defect and a divided defect away from the anchor. The browser uses RK4 instead of the paper’s Chebyshev refinement.
- **Backward:** use the built-in seeded synthetic test or paste/import 10–200 rows with header `r,H,Z`. Use dimensionless gauges with positive depths, at least two radii on either side of 1, the same radial scale and the bed datum `Z(1)=0`; input magnitude is capped at `10^6`. Set the assumed relative noise. The page fits `(m,k,δ)` in `[1.5,3.5] × [2,10] × [1,3]` using the frozen LNN as a warm start, refines against RK4, and compares against a refinement started at the parameter-box center. It never differentiates the observations. Sorted zero-based indices `i % 5 = 1` are held out.
- **Decision:** emit a candidate only if the full-domain classical continuation, coarse/fine step comparison, and per-field normalized RMSE screens pass. The RMSE limit is `max(5e-7, 2.5 × noise fraction)`. A local sensitivity screen and a parameter-box boundary check may mark a candidate weakly constrained even if it fits. The JSON includes the parent PDE and lift, fit and held-out diagnostics, and the checkpoint fingerprint. A rejected fit cannot export a PDE candidate. A passing candidate can be sent back to the forward view.

This identifies coefficients **within the fixed known annular family**, not arbitrary terms, units, boundary conditions, or a unique PDE from the observations. The noise and sensitivity thresholds are demo screening rules, not statistical guarantees. The full annulus is checked for each query; some inputs in the parameter box still trip the numerical chart guard. Such a stop is not a proof of nonexistence. Synthetic examples do not validate the model against physical data.

The implementation follows [Appendix E, bidirectional workflow](../draft/dissertation_wku_compact.pdf#page=70). The source checkpoint is [weights_lnn_pinn.npz](../delivery/logs/planar_ml/weights_lnn_pinn.npz); `python web-demo/export_weights.py` regenerates the local asset after verifying the pinned SHA-256. No weights are trained in the browser and no repository benchmark output is overwritten.

## Verify

```powershell
node --test web-demo/math.test.cjs web-demo/workflow.test.cjs
python -B web-demo/check_reference.py
python -B web-demo/check_workflow.py
```

The local Python check requires NumPy, SciPy, SymPy and Node.js. It differentiates the undivided equations in SymPy, builds the saddle eigensystem independently of JavaScript, and compares against SciPy Radau on both sides. In the checked run, six profiles across three parameter tuples agreed at 720 off-anchor points to maximum differences of `5.480e-10` in depth and `1.075e-12` in bed elevation.

The workflow parity check also requires PyTorch. Across three full-annulus profiles, the maximum JS–PyTorch differences were `1.066e-14` in depth and `2.487e-14` in its derivative; RK4–Radau differences were `3.465e-8` in depth and `5.955e-8` in bed elevation. These are sampled numerical differences, not error bounds. The built-in noiseless gauge fixture recovered `(2.35,5.3,2.25)` within `1.1e-6` per parameter, while its 1% noisy version was flagged as weakly constrained and incompatible gauges were rejected.

Chrome smoke tests covered direct file load with no network assets, desktop controls and keyboard tabs, CSV import, inverse scoring, and JSON export. The mathematical source of record is [the dissertation TeX](../draft/dissertation_wku_compact.tex); no manuscript source or benchmark outputs are overwritten by the demo.
