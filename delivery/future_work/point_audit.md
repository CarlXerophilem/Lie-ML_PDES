# Can the flume data select a Saint–Venant–Exner equation?

**No unique PDE, point generator or velocity exponent was recovered from QM4ZOO.** The measured discharge leaves a depth–velocity ambiguity that fails the water equation. Even a known five-dimensional planar symmetry algebra would leave the sediment law undetermined. The exact calculations below separate what follows from the governing equations from what follows from the observations.

## Symbolic capability

The scope is the six registered [models](../lie_reduce/models.py), the autonomous [bed-flux extension](../lie_reduce/bed.py) and the [Shields candidate](kernel.md). The two planar coordinate systems describe one model. There is no universal classifier for arbitrary SVE closures here.

The [strict replay](point_audit.py) starts with arbitrary smooth functions of **all** independent and dependent coordinates. It uses no prescribed profile, differential constraint, derivative-dependent generator, polynomial degree or fitted derivative library. Differentiation enters through ordinary Lie prolongation of these point fields on the specified equations. The script checks algebraic identities. The integrations of the determining equations are mathematical steps given below or in the [dissertation](../../draft/dissertation_wku_compact.pdf), Appendix on unrestricted classification.

| Equation | Scope of smooth point result | Dimension |
|---|---|---|
| Eulerian $E_1$ | Fixed $g,K>0$, $h,u>0$, real $m\ge1$ | 4, rising to 5 at $m=3$ |
| Printed $P$ | Fixed $g,\kappa>0$, $\phi_t,\phi_s>0$, real $m\ge1$ | 4, rising to 5 at $m=1,3$ |
| Compatible $M$ | Same positive chart, retaining the material correction | 4, rising to 5 at $m=3$ |
| $E_1$ with arbitrary $C^2$ flux $Q(u)$ | Shared across the flux family | 4 |
| $E_2$ Cartesian and polar | Shared across independently varying $g,K,G>0,f$ at fixed $m\ge1$ | 5, rising to 6 at $m=3$ |
| Rotating exchange | Shared across the open coefficient family including suspended diffusion | 2 |
| Shields with positive threshold | Shared on smooth wet moving interiors including active transport | 5 |

**Shared** means the very same point field acts at every coefficient tuple, with coefficients held fixed under the action. This is a stronger restriction than allowing a different point field for each tuple. The last three rows leave the general fixed-tuple question open. No claim about a dry front, a field confined to a switch surface, contact symmetries or arbitrary higher symmetries follows.

### What the programs actually check

- The standard CLI calls polynomial discovery before its optional smooth check. The [earlier replay](https://github.com/CarlXerophilem/Lie-ML_PDES/tree/675b67ac662c0e2a664090db3713ae6cbd91c21a) verified the $E_1$ time quotient but its smooth check was inconclusive. Applying all forced argument removals together now gives four generic generators and a successful smooth check on the tested chart. The independent proof uses six projectability coefficients, three trace contractions and the remaining jet equations. The strict replay verifies those six coefficients and replays the [trace witnesses](../check_thesis_math_audit.py). The ordinary CLI result is excluded from the smooth proof.
- For $P$ and $M$ the script matches each live operator to its own [uniform certificate](../lie_reduce/scalar_certificate.py) before checking 47 and 52 grouped rows respectively. The principal coefficient is $\phi_s>0$. The argument keeps powers of $\phi_t$ together through the $m=5$ collision. Only $P$ admits the linear boost at $m=1$. No continuation or identification of reconstructed beds is used.
- For arbitrary $Q$, the time, position and bed translations and $t\partial_t+x\partial_x$ preserve every member by direct substitution. The $m=2$ member gives the matching upper bound. No inversion of $Q$ is needed. The separate nonconstant bed-drift reconstruction requires $Q'(u_0)\ne0$.
- For the higher-dimensional systems the strict calculation solves linear equations for the values and first derivatives of arbitrary point coefficients **at a point**. The 56 or 72 entries are independent first-jet slots before integration. They impose no affine form on the functions. The [receipt](../logs/future_work/point_audit.json) counts 222, 487 and 222 rows respectively, including dependent rows. These counts are not ranks.

**CLI controls.** For $P$ and $M$, the optional smooth check reported generic dimension four. Both $Y_4=t\partial_t+s\partial_s+\phi\partial_\phi$ quotients verified. At $t>0$ the base and point ranks are one, transverse to $t=1$. The graph $\phi=tF(s/t)$ needs $F'>0$ and $F-zF'>0$ at $z=s/t$. The $M$ time-translation control $Y_1$ was correctly rejected because it forces $\phi_t=0$. For the Eulerian time translation $X_1$, both ranks are one and $t=0$ is transverse. No quotient was used to derive the determining rows.

## Derivation for the shared families

Work on open interior charts, $h>0$, $r>0$ in polar coordinates and nonzero speed wherever a power or direction requires it. Use $0\le p<1$ for Shields porosity. Use formal solution jets with free spatial derivatives and time derivatives eliminated by the evolution laws and their spatial derivatives. This is a local Lie calculation, with no boundary or convergence assertion.

For $E_2$ take the constant coefficient in $K,G$ of the on-equation determining identities. For exchange use $K,G,D_a$. For Shields use transport amplitude on an open active branch after dividing the bed equation by $1-p$. These coefficients are necessary because the identities hold on open parameter sets. The spatial prolongations of the solved evolution laws are polynomial in the extracted parameters, so constant extraction commutes with substitution, including mixed time jets. At constant order the second-order terms disappear. This argument does not require zero transport coefficients in the physical chart.

### Cartesian water equations

Write the components on $(t,x,y,h,u,v,B)$ as $(T,X,Y,H,U,L,Z)$. Split in the free spatial jets and in $g,f$ for $E_2$, or $g,C_d$ for Shields. In the latter case the remaining momentum drag is $C_d|\mathbf w|\mathbf w/h$. The linear system implies

$$
T=T(t),\quad X=X(x,y),\quad Y=Y(x,y),\quad Z=Z(x,y,B),
\qquad X_x=Y_y=b,\quad Y_x=-X_y=d.
$$

With $a=T_t$ and $c=b-a$, the other checked consequences are

$$
H=2hc,\quad U=cu-dv,\quad L=cv+du,\quad
H_x=-Z_x,\quad H_y=-Z_y,\quad
H_h=Z_B=
\begin{cases}
2b-a & (E_2),\\
b & (\mathrm{Shields}).
\end{cases}
$$

Here the subscripts are partial derivatives on the point space. The equality $H_h=2(b-a)$ gives $a=0$ for $E_2$ and $b=2a$ for Shields. Varying $h$ in the two spatial identities forces $b$ constant and $Z_x=Z_y=0$. Equality of mixed partials of $X,Y$ now makes $d$ constant. Rational elimination holds on the dense open set of nonzero pivots and the stated identities extend by continuity. No denominator in the final identities vanishes on the chart.

Integration leaves the time, space and bed translations, simultaneous rotation $-y\partial_x+x\partial_y-v\partial_u+u\partial_v$, and one possible dilation. Translation and rotation preserve the full equations by autonomy, isotropy and dependence on bed derivatives alone.

- In $E_2$, space and velocity have weight 1, $h,B$ weight 2 and time weight 0. The full bed residual after subtracting twice the original residual is $(m-3)\operatorname{div}\mathbf q_b$. Since the bed Laplacian coefficient is nonzero, only $m=3$ retains dilation. The polar chart is a local point diffeomorphism for $r>0$, with velocity components rotated into the polar frame. The script verifies the full dilation identity on both charts. Cartesian translations need not be affine in polar coordinates.
- For Shields the respective time, space, velocity and depth/bed weights are $1,2,1,2$. On a flat bed at $v=0$, $u>0$, put $d_0=C_d/[(s_r-1)gD]>0$, $e=d_0u^2-\theta_c>0$ and $F=e^{3/2}$. For the streamwise flux, omitting its positive prefactor, the dilation requires $(uF'-3F)'=0$. Its value is $3\theta_c d_0 u/\sqrt e>0$. This rejects dilation wherever the family includes active transport. An exclusively inactive patch is a different classification problem.

### Rotating exchange

Write $(T,X,Y,H,U,L,Z,A)$ on $(t,r,\theta,h,V,W,B,a_s)$ with $a_s$ the suspended field. Split also in $g,\Omega,k_d,k_e$. Now $T=T(t)$, $X=X(r)$ and $Y=Y(\theta)$. Put $a=T_t$, $b=X_r$, $c=b-a$. The rows imply

$$
X=rc,\quad Y_\theta=a,\quad (H,U,L,Z,A)=c(2h,V,W,2B,2a_s),\qquad H_h=2b-a.
$$

Thus $a=0$ and $X=rX_r$ gives constant $c$. The full suspended residual under this scaling, after subtracting twice the residual, leaves $-2$ times its diffusion term. Its coefficient of $(a_s)_{rr}$ is nonzero when $D_a>0$. Only $\partial_t,\partial_\theta$ remain common. The rational elimination on $a_s\ne0$ extends to interior zeros by smoothness. The conditional swirl construction plays no role.

For the annular $E_2$ quotient, rotation and $\partial_t+c_0\partial_B$ have base and point rank two, transverse to $t=\theta=0$ on a local polar chart. The same ranks hold for the exchange translation pair. These interior statements do not imply invariance of measured initial or boundary data. No such reduction is imposed on the flume.

## Backward calculation on QM4ZOO

[Johannot’s dataset](https://doi.org/10.57745/QM4ZOO) and the [data description](https://doi.org/10.5194/essd-2026-197) distinguish the flow measurements, dry outlet collections, topography and tracer videos. The [replay](qm4zoo_inverse.py) checked the [corrected join](flume.md), including run 33 in place of 34, and the SHA-256 digests of all 24 inlet series. It counted 335,306 positive-command meter records, 45 clip rows and 95 observed dry-mass rows. There are 24 run-level responses. The clip-associated discharge and the one-second flow meter are different observables.

![Mass versus mean clip discharge and the ten observations at 1.20 litres per second](../../draft/figures/planar/qm4zoo_inverse.png)

Each bar identifies upstream configuration, cycle and run. The ten small floods at 1.20 L/s range from 10.31 to 49.83 kg of reported dry mass. Even runs 02 and 03 of UC1/C1 have 10.31 and 16.40 kg. Carry-over bed state, reporting intervals, forcing histories and measurement resolution matter. The plot does not imply identical hydrographs.

**Sample result.** For any single-valued predictor of log reported mass from mean clip discharge alone, the minimum empirical squared loss at each repeated value is achieved by the group mean of log mass. Grouping the printed decimal readings without fitting any functional form gives the following lower bounds on training error.

| Selection | Runs | Distinct means | Minimum in-sample log-RMSE |
|---|---:|---:|---:|
| All joined runs | 24 | 9 | 0.40657 |
| No explicitly missing masses and active count within 5% of 14,400 | 21 | 8 | 0.42464 |
| Same screen and complete hourly or quarter-hour labels | 13 | 7 | 0.39086 |

These bounds apply only to the recorded clip proxy. They do not bound models using the meter, inherited bed or full forcing history. [Held-out outlet scores](continuation.md) answer a different question.

**Exact inverse obstruction.** Even granting the stronger observation of local water flux $\mathbf q=h\mathbf w$, its Jacobian in $(h,\mathbf w)$ has rank equal to the number of velocity components for $h>0$. The one-dimensional kernel integrates to

$$
(h,\mathbf w)\mapsto(e^\epsilon h,e^{-\epsilon}\mathbf w).
$$

This vertical action has point rank one and base rank zero. It preserves discharge, including its section integral. Its infinitesimal action on $h_t+\operatorname{div}(h\mathbf w)$ is $h_t$, which on solutions is $-\operatorname{div}(h\mathbf w)$ and need not vanish. The [receipt](../logs/future_work/qm4zoo_inverse.json) verifies both 1D and 2D residuals. Consequently the meter symmetry fails as a general PDE symmetry. No transverse base reduction follows.

A dry collection further constrains an integral of sediment flux across the outlet over the collection period. It gives no pointwise interior gradient. Even if the five shared planar generators were supplied independently, both $E_2$ with $m=2$ and $E_2$ with $m=4$ admit them while their fluxes differ. This is an ambiguity of the symmetry information, with no claim that both equations fit the measured histories.

The [field inventory](flume_fields.json) has no verified common wet grid of depth, depth-averaged velocity and evolving bed with matched forcing and observation times. A dry DEM and a surface video cannot directly fill these slots. The replay retains that inventory and rechecks the tabular records. It does not exhaustively reprocess video or prove non-identifiability of every restricted inverse problem. A fitted discharge exponent must not be substituted for $m$.

## Reproduce

Run at repository root with Python, SymPy, NumPy and SciPy. The inverse replay uses cached inlet records or downloads the [pinned files](inlet.sha256). Plotting alone adds Matplotlib.

~~~bash
python delivery/future_work/point_audit.py
python delivery/future_work/qm4zoo_inverse.py
python delivery/future_work/plot_inverse.py
python -m unittest discover -s delivery/future_work -v
~~~
