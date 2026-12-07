# Measured spatial bed maps: held-out configuration families

We tested next-event bed-increment prediction on six cases from the
[Segovia-Burillo et al. pinned Zenodo record](https://doi.org/10.5281/zenodo.17777387)
(CC BY 4.0; related [experimental paper](https://doi.org/10.1080/00221686.2025.2602056),
Appendix B). The C pair uses rectangular lateral configurations, the O
pair rounded lateral configurations, and the P pair central piers (see Figs. 3–5).
This is a separate measured dataset from QM4ZOO. The bed maps are spatial;
the next-map predictor is not a Saint–Venant–Exner solver.

`dambreak_fetch.py` retrieves only `offset.h5` and `sand0.h5` through
`sand3.h5` via verified byte ranges. ZIP CRCs are validated; the measured
HDF5 files stay in the ignored build cache. The receipt pins ZIP member paths,
CRCs and SHA-256. The loader verifies exact coordinate equality among the
five full grids within each case, not between cases. The article's appendix
describes `sand0` as a zero map, but the supplied valid values are not
identically zero. The cumulative-change feature subtracts the supplied
initial map; it does not substitute zero. We subsample at stride six in both
directions. Scoring is limited to jointly valid sites, with unavailable
target pixels omitted, never encoded as input.

Each outer split holds out a C/O/P configuration family: its two cases and
all their samples and labels are excluded from fitting and standardization
(the same physical coordinates and similar outlines can occur in other cases). For each case
we forecast the increment for event 2 or 3. Inputs are two coordinates,
initial offset, cumulative change from the observed initial map, last
increment, and event index. We compare no change, repeat-last, linear ridge,
and ridge with 48 fixed random tanh features in three seeds. The model shape
and penalty $10^{-3}$ are fixed, not selected on held-out data. We give each
of the 12 maps equal weight; pixels are not independent experimental replicates.

| Fit | Mean held-out map RMSE (mm) | Mean held-out map MAE (mm) |
|---|---:|---:|
| No change (persistence) | 4.548 | 3.212 |
| Repeat last increment | 6.342 | 4.756 |
| Linear ridge | 4.395 | 3.114 |
| Nonlinear random features, seed 7 | 4.568 | 3.292 |
| Nonlinear random features, seed 19 | 4.580 | 3.352 |
| Nonlinear random features, seed 31 | 4.561 | 3.397 |

Overall ridge reduces mean map RMSE by 3.4% versus persistence. No
nonlinear seed improves on persistence overall, although the ranking
differs for pillar-only tests. These are same-apparatus, conditional
one-step tests with measured previous beds; not long rollouts, external
validation, or physical identification. The source also supplies transient
water-surface files, which were not used. The input set does not provide
co-timed bed evolution and both depth-averaged velocity components during
the transient. No local closure estimate or stability conclusion follows
from the map errors.

```powershell
python -m pip install --only-binary=:all: --target build/future-deps h5py==3.16.0 --no-deps
$env:PYTHONPATH='build/future-deps'
$env:OPENBLAS_NUM_THREADS='1'
python delivery/future_work/dambreak_fetch.py
python delivery/future_work/dambreak.py
```

[Per-map scores, grid checks, and source records](../logs/future_work/dambreak.json).
