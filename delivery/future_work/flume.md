# Track 3 — measured outlet prediction; spatial assimilation not admitted

On 24 correctly joined QM4ZOO flume runs, the simple classical power law beat the threshold hybrid on leave-one-upstream-configuration-out log-RMSE (0.604 versus 0.611), and the discharge-dependent sieve model did not beat the constant composition control (total variation 0.0725 versus 0.0715, 21 runs). These are outlet observations, not fits of a Saint–Venant–Exner field model.

## Actual measurements and corrected join

[Johannot’s QM4ZOO dataset](https://doi.org/10.57745/QM4ZOO) and [the accompanying data article](https://doi.org/10.5194/essd-2026-197) describe Froude-scaled braided-flume experiments. Data article §§2, 3.3 and 3.5 document the nominal 4 h runs, raw surface tracer videos, and dry outlet mass and sieving at collection stops. Stops were scheduled at 1 h, 2 h or 4 h, with one UC1 cycle sampled in quarters; the irregular labels are not all one-hour intervals.

We read publisher tables 724105 (discharge associated with LSPIV clips), 724104 (outlet collection masses and sieve subsamples), and 724108 (availability, used to check the join). The receipt records publisher SHA-256 for each. Git-normalized line endings are accepted only when restoring CRLF recovers the exact publisher hash. The bundled `flume_qm4zoo_availability.txt` reproduces the availability table from Adèle Johannot et al., [QM4ZOO v1.1](https://doi.org/10.57745/QM4ZOO) (18 November 2026), under [Etalab Open Licence 2.0](https://spdx.org/licenses/etalab-2.0.html); only the filename is changed.

- Join by the full `UC_C_FT_run` key. In LSPIV rows 44–46, the inherited tabular key says `UC3_C7_SF_34` but each of the three filenames says `UC3_C7_LF_33`. The availability table marks 33 as LSPIV present and 34 as absent; catalog file IDs 722867, 722833, 722863 explicitly belong to 33. Use 33 and exclude 34. This changes one of the 24 historical observations. The old in-sample audit is retained intact; following its join gives $\beta=1.5812, R^2_{\log}=0.3750$, while the corrected in-sample analog gives $\beta=1.6138, R^2_{\log}=0.3358$. Neither pair is an out-of-sample result.
- Reduce to 24 run units (UC1/UC2/UC3: 8/6/10; 8 LF, 16 SF) before learning. $Q_r$ is the arithmetic mean of the 1–3 reported clip-associated discharges per run (45 clip rows); it spans 1.20–2.30 L/s and is not a time-weighted 4 h mean. The mass response $Y_r=\sum_{i\in I_r}M_i$ sums the 95 observed dry collection-row masses (9.675–106.41995 kg at run level) without imputation or assumed collection durations. Four rows of run 07 have explicitly missing mass, included only as a partially observed response; dropping run 07 is a sensitivity check. Fourteen runs have a full set of hourly or quarter-hour labels. Other runs may have deliberate H2/H4 or H4 collections rather than missing intervals; no rows are split or padded and no run-average flux is imputed.
- Let $s_{ik}$ be sieve grams for class $k$, with 8 bins in the order in the receipt. The observed composition label is $p_{rk} = \sum_{i\in J_r}M_i s_{ik}/(\sum_j s_{ij})\,/\,\sum_{i\in J_r}M_i$, over the subset $J_r$ with mass and sieve data. This uses 79 sieve vectors in 21 runs; 18 cover all the *reported* mass, not necessarily every moment in the run. The 3 no-sieve runs remain in the mass experiment only. Sieve fractions and collection-row coverage never enter features.

## Experiments and uncertainty

Only $Q_r$ is given to the predictor. Run, upstream setting, cycle, and flood-family labels are used for joining and splitting only. Targets from a held-out group are not passed to fitting or inner selection. Whole configurations are the primary split; leaving out a UC/cycle block tests within-flume transfer. As the data article §2.2 notes, each new run inherits the prior run's final bed, so even whole-configuration holdouts are not independent prospective or cross-facility tests. The entire LF or SF holdout is a deliberately extrapolative stress test: all 24 predictions in that split have discharge outside the corresponding training range. LF/SF may also confound feeding with flow conditions. The split schemes overlap and do not supply independent replications.

Mass controls are an intercept-only log mean and an unconstrained log–log power regression. The learned monotone hybrid is

$$
\log \widehat Y = a + b\log(Q/Q_0)
+ c\log\!\left(1+[(Q-Q_c)_+/Q_0]^{3/2}\right),
\quad b,c\ge0,\quad Q_0=1.5\;\mathrm{L\,s^{-1}}.
$$

The hinge is a nonnegative discharge correction, not a local bedload switch or a fitted Shields threshold. Select $Q_c\in\{0.9,1.2,1.5,1.8\}$ L/s and slope ridge penalty $\lambda\in\{0.001,0.02,0.2\}$ by mean inner leave-one-training-cycle-out log MSE; outer evaluation sums each run once. Intercepts are not penalized. The grain prediction compares the smoothed training mean against a penalized eight-bin softmax with logits affine in $\log(Q/Q_0)$, tuned by inner cycle-block cross-entropy. This is a multigrain **observation** model, not a surface sorting or graded transport closure. In particular, [Wilcock and Crowe](https://doi.org/10.1061/%28ASCE%290733-9429%282003%29129%3A2%28120%29) use bed-surface GSD and size-dependent hiding in a physical closure; we do not have those inputs.

| Holdout | Blocks | Mass log-RMSE: constant / power / hybrid | GSD total variation: constant / softmax |
|---|---:|---:|---:|
| Upstream configuration | 3 | 0.70271 / 0.60389 / 0.61064 | 0.07149 / 0.07247 |
| UC/cycle | 8 | 0.67402 / 0.56955 / 0.56919 | 0.06919 / 0.06965 |
| Upstream × flood type | 6 | 0.71485 / 0.58273 / 0.60944 | 0.07045 / 0.07102 |
| Flood type (complete extrapolation) | 2 | 1.04037 / 1.70432 / 1.04037 | 0.07380 / 0.07961 |

The hybrid is worse than power on log-RMSE in **all three** primary folds; its positive-threshold correction is exactly zero in two. The UC/cycle difference favors the hybrid by only 0.00036 log-RMSE, while primary MAE in kg slightly favors the hybrid (18.43 vs. 18.68). The metric-dependent ranking is not a systematic gain. Removing the run with four explicitly missing mass rows gives 0.62274 power vs. 0.62774 hybrid. The historical misaligned join is less challenging (power log-RMSE 0.53212) and is not our evidence.

For sensitivity, keep the three primary holdouts fixed and separately draw whole training cycles with replacement (five seeds 401–405). Retune inside each resample without splitting copies of a cycle. Across these resamples, power spans 0.55340–0.68347 log-RMSE and hybrid 0.56451–0.68383; hybrid is worse in all five paired comparisons. These ranges describe train-cycle sensitivity, not confidence intervals or independent trials. For GSD, both cross-entropy and total variation favor the constant in each split; restricting primary scoring to all 18 runs whose sieves cover reported mass gives total variation 0.07691 constant vs. 0.07721 softmax.

## Field admission and exact scope of the negative

The [field receipt](flume_fields.json) records the live catalog v1.1, bounded TIFF and QuickTime retrievals, DEM/GCP metadata and one complete time-series sample. For candidate run `UC1_C1_LF_01`, the H2 DEM directory and one measured $256\times256$ float32 dry-bed elevation tile were decoded from byte ranges without downloading the full raster (65,536 valid pixels, elevations −0.05818 to −0.04730 m in the dataset datum). A bounded tracer MOV prefix in the same run is not a velocity grid. No period had a verified common DEM/LSPIV/depth grid plus wet mask, clip times, and a depth-averaging observation operator. LSPIV is a surface measurement, not the SVE velocity; [Piton et al.](https://doi.org/10.1029/2017WR021314) document the additional reconstruction problem. The bounded search did not establish a substitutable numeric multirun corpus from [Goeury and Souillé’s dam-break study](https://doi.org/10.1007/s10596-025-10400-7), which is a precedent for fitting with explicitly located observations, not for identifying a distributed law from aggregate mass.

For a physical outlet on $\Gamma_{\rm out}$, the idealized dry-mass operator for volumetric solid flux $\mathbf q_{b,k}$ is $\rho_s\sum_k\int_{I_r}\int_{\Gamma_{\rm out}}\mathbf q_{b,k}\cdot\mathbf n\,ds\,dt$ (before collection efficiency, unmeasured periods or suspended material). It observes a boundary integral, not the pointwise flux or an interior gradient. For instance, adding $J\nabla\psi$ to a freely varying flux for a smooth, compactly supported interior $\psi$ changes neither its divergence nor its boundary trace ($J$ rotates by $90^\circ$). This invariance illustrates why a local closure does not follow from the aggregate observation; it is not a non-identifiability theorem for every specified finite-dimensional model under additional data.

To reopen field fitting, register time-paired dry-bed DEMs and their errors against in-flow water observations, reconstruct calibrated LSPIV fields on a common wet mask, validate a surface-to-depth-average mapping against independent depth/velocity measurements, and match inlet/outlet periods and class-resolved feeds. Then check held-out spatial field errors and discharge/sediment budgets with an actual SVE solver. No field residual, multigrain PDE fit, local velocity exponent or critical Shields threshold is claimed here.

From the repository root:

```powershell
python delivery/future_work/flume.py
python -m unittest discover -s delivery/future_work -p test_flume.py -v
```

The [replay receipt](../logs/future_work/flume.json) includes every held-out prediction, model coefficients, metric, input hash and train-cycle draw. Python, NumPy and SciPy versions are recorded there; execution is CPU-only with one requested BLAS thread.
