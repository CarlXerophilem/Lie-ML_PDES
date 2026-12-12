# Beyond Section 5.3

The inlet flow meter improved outlet-mass predictions over the video-clip proxy. A two-class flood label did just as well. Adding a previous water-surface map to a bed-history model improved seven of eleven forecasts but increased the mean error slightly. These are separate laboratory experiments. No discharge record from one flume has been assigned to the other.

![Prior water surface, next bed increment, outlet-mass errors and changes in map errors](../../draft/figures/planar/measured_followup.png)

Panels A and B show full-resolution measurements from O2. The first shows the supplied elevation at 1.502075 s during event 2. The second shows the bed after event 3 minus the bed after event 2. Gray marks excluded areas. Color limits saturate at 45 and 15 mm respectively. Panel C pools predictions across withheld upstream configurations. Panel D subtracts bed-only error from augmented error on each map.

## Inlet measurements and outlet mass

[Johannot, QM4ZOO v1.1](https://doi.org/10.57745/QM4ZOO), Etalab Open Licence 2.0, retrieved 12 December 2026. [Data description, section 3.1](https://doi.org/10.5194/essd-2026-197). The [manifest](inlet.sha256) pins run identifiers, datafile IDs and SHA-256 digests. We reuse the [corrected 24-run join and reported mass definition](flume.md), including run 33. The earlier audit remains unchanged.

[Inlet replay](inlet.py) averages column 4 of the one-second records over positive pump commands (column 3), yielding 335,306 active samples. Each run contributes one observation to regression. We neither fill gaps nor integrate across pauses. The feed covariate is the fraction of active records with positive column 5. The outlet sensor in column 6 is never a feature.

Each discharge model regresses natural log reported mass on an intercept and log discharge. The feed model adds a linear duty term. The class control fits separate mean log masses for large and small floods. Each run is predicted once per split, with whole groups withheld. Lower pooled log-RMSE is better.

| Holdout | Runs | Clip mean | Meter | Meter + feed | Command | Flood class |
|---|---:|---:|---:|---:|---:|---:|
| Upstream configuration | 24 | 0.6039 | 0.5126 | 0.5917 | 0.5126 | 0.5102 |
| Configuration and cycle | 24 | 0.5696 | 0.4983 | 0.5058 | 0.4981 | 0.4961 |
| Screened configuration | 21 | 0.6481 | 0.5355 | 0.5934 | 0.5352 | 0.5358 |

The sensitivity screen requires an active sample count within 5% of 14,400 and no explicitly missing mass rows. It excludes runs 03, 04 and 07. Count alone cannot prove continuous coverage. Two forcing regimes dominate the design, prior bed states carry over, and the inlet series spans the run being predicted. The results support conditional prediction within this apparatus. They give little evidence for resolving transport variation within a flood class. [Scores by fold and measured summaries](../logs/future_work/inlet.json).

## Prior water surface and next-event bed change

[Segovia-Burillo et al., Kinect dataset v2](https://doi.org/10.5281/zenodo.17777387), CC BY 4.0. Panels A and B adapt the authors' masked surveys by plotting the reported surface and differencing the two bed maps. We used all six cases and held out the entire C, O or P family in turn. All original bed file hashes and the original 12-map scores were reproduced.

The additional feature for predicting event $j+1$ is the surface from event $j$ nearest 1.5 s, within 50 ms. O4 has no event 2 water directory. Its event 3 prediction is excluded from both models. The two fits share identical finite sites on the offset mask, every sixth grid index, train-only standardization and ridge penalty 0.001. Each full coordinate array must match exactly within its case. The held-out target contributes only to the scoring mask and score.

| Mean over 11 maps | RMSE (mm) | MAE (mm) |
|---|---:|---:|
| Persist previous bed | 4.337 | 3.073 |
| Repeat previous change | 6.292 | 4.714 |
| Ridge with bed history | 4.231 | 2.990 |
| Ridge with bed history and prior surface | 4.240 | 3.006 |

The added measurement helps all four pillar maps, but two rectangular cases lose about 0.48 mm each. Retain the simpler model for this pooled comparison. The surface is a measured elevation relative to the experiment's datum. A simultaneous bed survey would be needed to infer local depth. No wet mask, depth-averaged velocity, instantaneous bed evolution or matched inlet forcing has been inferred. [Per-map errors and source members](../logs/future_work/surface.json).

## Annular and numerical checks

[Reproducible checks](extensions.py) and [exact expressions and numerical output](../logs/future_work/extensions.json) extend the [local analysis](critical.md). Their parameters are mathematical examples independent of both flumes.

**Higher resonances.** Take the anchored $f=0$, $m=3$ chart, $2\le k\le10$, $x=r-1$, $\lambda=2(k-1)/(q+1)$ and $\gamma=4(k-8)/3+2q\lambda^2/3$. Then $\lambda_f=q\lambda$ and the slow slope is $(\lambda-2)/3$. For the undivided residual $D H'-N$ the multiplier of the degree-$j$ depth coefficient is $j\lambda+D_H H'(1)-N_H=(j-q)\lambda$ at the anchor. Multiplication by $2r^3H^2(1+H^2)$ clears denominators and multiplies this coefficient by four since all lower residuals vanish. Solve through degree $q-1$ and divide the remaining degree-$q$ residual by four.

Exact rational polynomial root isolation recovers the order-two control. Order three has no compatible $k$ in the interval. Order four has one simple compatibility root between $64895/9873$ and $73992/11257$. At $k=6$ the obstructions are $160/81$, $46349/2592$ and $-96$ respectively. A nonzero obstruction rules out a slow $C^q$ graph by coefficient comparison. The root test alone establishes compatibility through that order.

**Boundary matching.** Keep the continuous-bed stationary jump extension with $m=3,k=6,\gamma=-8/3,\widehat C_3=20/3$. Prescribe depths 0.5 and 1.77 at radii 0.995 and 1.005 and zero inner bed elevation. Integrate regular branches from opposite ends. Match $1/(r^2H)+H^2/2$ by a bracketed scalar solve. The common radial flux, swirl and sediment integral are built into both branches. The free outer bed datum enforces bed continuity. The sampled match gives radius 1.001216, outer elevation 0.054249 and positive specific energy loss 0.547890. The wet supercritical and subcritical inequalities were sampled at 201 radii. Global uniqueness and dynamical selection remain open.

**Wet dam break.** Isolate the rectangular scheme's hydrostatic water flux with a flat fixed bed, zero drag and no sediment update. Resting depths 2 and 1 m meet at zero on $[-2,2]$ m with reflective walls. At 0.25 s both waves are interior. The left rarefaction and right jump give the intermediate depth by equating $2(\sqrt{2g}-\sqrt{gh})$ and $(h-1)\sqrt{g(1+1/h)/2}$. Mean absolute depth errors at cell centers decrease from 0.02419 to 0.01492 to 0.00891 m for 100, 200 and 400 cells at CFL 0.45. An external comparison with active sediment, wall data and matched closure remains open.

## Replay

From the repository root with NumPy, SciPy, SymPy, h5py and Matplotlib, use one BLAS thread for these small fits. The two fetches need network access on first use. The surface fetch uses bounded ZIP ranges. Source files stay under the ignored build directory.

~~~sh
python delivery/future_work/inlet.py
python delivery/future_work/dambreak_fetch.py --surface
python delivery/future_work/dambreak.py --surface --out build/surface.json
python delivery/future_work/extensions.py
python delivery/future_work/plot_measurements.py
python -m unittest discover -s delivery/future_work
~~~

The figure reads the archived scores and cached O2 surveys. Compare fresh outputs with the linked records before replacing any archived scores.
