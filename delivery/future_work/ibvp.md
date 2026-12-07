# Track 2 — a bounded wet Saint–Venant–Exner candidate

A first-order finite-volume prototype preserves a nonflat lake at rest to roundoff, keeps water and solid-volume budgets closed in a moving two-dimensional basin, and refines at approximately first order on a forced wet exact solution. This is an internal verification of a **new test closure for this project**, not a new sediment formula, an external FV/DG benchmark, or a field-calibrated IBVP. It extends the setting of [the dissertation's future-work item](../../draft/dissertation_wku_compact.tex); it is not a restriction of its open throughflow annulus $\mathcal E_2$.

## Bounded model and walls

On the rectangle $\Omega=(0,L_x)\times(0,L_y)$, prescribe initially wet $h>0$, depth-averaged velocity $\mathbf w=(u,v)$, and bed elevation $B$ relative to a fixed datum. With $\mathbf m=h\mathbf w$, constant bed porosity $p$, and no Coriolis force,

$$
\begin{aligned}
h_t+\nabla\cdot\mathbf m&=0,\\
\mathbf m_t+\nabla\cdot\big(\mathbf m\otimes\mathbf w+(gh^2/2)I\big)
&=-gh\nabla B-C_D|\mathbf w|\mathbf w,\\
(1-p)B_t+\nabla\cdot\mathbf Q_s&=0.
\end{aligned}
$$

The same quadratic stress $\boldsymbol\tau_b=\rho_f C_D|\mathbf w|\mathbf w$ drives drag and incipient motion. Define the dimensionless Shields magnitude $\theta$, bedload magnitude $M$, and flux $\mathbf Q_s$ by

$$
\theta=\frac{|\boldsymbol\tau_b|}{(\rho_s-\rho_f)gd}
=\frac{C_D|\mathbf w|^2}{(s-1)gd},\qquad
M=A\sqrt{(s-1)gd^3}\,(\theta-\theta_c)_+^{3/2},\qquad
\mathbf Q_s=M\left(\frac{\mathbf w}{|\mathbf w|}-\beta\nabla B\right).
$$

Set the entire flux to zero where $\theta\leq\theta_c$, in particular at $\mathbf w=0$. Here $s=\rho_s/\rho_f>1$ and $d$ is a representative grain diameter. The Shields excess and $3/2$ exponent are Meyer–Peter–Müller-style, not an assertion that this drag, threshold, or slope correction is calibrated. The extra term directs flux downslope only where the bed is mobile; $D=\beta M/(1-p)\geq0$ is the corresponding degenerate bed diffusivity. In SI, $h,B,d$ are in m, $\mathbf w$ in m/s, $\mathbf m,\mathbf Q_s,M,D$ in m²/s, $\boldsymbol\tau_b$ in Pa, and $p,C_D,A,\beta,\theta,\theta_c,s,\nabla B$ are dimensionless. The tests use $g=9.81$ m/s², $p=0.40$, $C_D=0.008$, $s=2.65$, $d=1.5$ mm, $\theta_c=0.047$, $A=8$, and $\beta=3$. The synthetic activation speed is about $0.378$ m/s.

Use free-slip reflective banks on **all four sides**: $\mathbf w\cdot\mathbf n=0$, $\mathbf Q_s\cdot\mathbf n=0$. With zero normal flow, the bed condition reduces to $M\beta\,\partial_n B=0$; choosing even bed reflection imposes the compatible $\partial_nB=0$ where the trace is smooth, including at inactive walls where flux alone does not require that derivative. The wall can exert normal momentum pressure, so only the water-volume and solid-volume budgets are asserted, not total momentum conservation. The solid-volume budget is relative to the fixed bed datum; $B$ itself is not an active-layer thickness and the prototype does not enforce a scour limit.

This is a hydrostatic, single-grain, local equilibrium bedload hypothesis for mild smooth slopes. It omits slope-adjusted incipient motion, avalanching, suspended load/exchange, turbulence and secondary currents, finite erodible thickness, and site calibration. Neither the coupled continuous nor discrete energy inequality is established. The stationary stepped-bed test below is a discrete equilibrium check, not validation of a flowing steep-bed model or a shock path.

## Discretization and time-step limits

1. For the water update at each face, use the hydrostatic reconstruction of [Audusse et al. (2004)](https://doi.org/10.1137/S1064827503431090): let $B^\star=\max(B_L,B_R)$ and $h_{L/R}^\star=\max(0,h_{L/R}+B_{L/R}-B^\star)$. Retain each cell velocity to construct its reconstructed momentum. Use a common local Lax–Friedrichs (Rusanov) water flux with speed $a_f=\max_{i=L,R}(|\mathbf w_i\cdot\mathbf n|+\sqrt{gh_i})$ from the unreconstructed wet cells. On each cell side add the normal momentum correction $g(h_i^2-(h_i^\star)^2)\mathbf n/2$, where $\mathbf n$ is the common positive-coordinate face direction. Only the momentum corrections differ between the sides.
2. Use one shared solid flux per face: average the two $M\mathbf w/|\mathbf w|$ advective traces and add $-\beta(M_L+M_R)(B_R-B_L)/(2\Delta_n)$. There is no unconditional viscosity on the bed jump. Reflected ghost cells negate the normal momentum and sediment-advective components, copy the tangential components and bed, and give zero normal mass and sediment fluxes. Summing the discrete water/solids updates telescopes to the wall totals (and prescribed sources, only in the manufactured test).
3. Advance those fluxes and any test forcing by forward Euler, then apply the exact fixed-depth drag update $\mathbf m \leftarrow \mathbf m/(1+\Delta t\,C_D|\mathbf m|/h^2)$. This step dissipates kinetic energy at fixed depth and leaves both budgets unchanged; it does not imply coupled entropy stability.

At a lake at rest, both reconstructed depths at a face agree, all advective fluxes vanish, and $\theta=0$ makes the bed flux vanish regardless of the bed jump. The corrected pressure seen by either cell is its own $gh_i^2/2$ on both opposing faces, so the momentum tendency cancels in each direction. This algebra proves the discrete steady state in exact arithmetic for wet cells; no test alone is needed to infer the cancellation.

Let $a_x,a_y$ be the maximum face speeds in the two directions and $D_{\max}=\beta\max_i M_i/(1-p)$. Each step uses

$$
\Delta t\left[
\frac{a_x}{\Delta x}+\frac{a_y}{\Delta y}
+2D_{\max}\left(\frac1{\Delta x^2}+\frac1{\Delta y^2}\right)
+\max_i\left(-\frac{S_{h,i}}{h_i},0\right)
\right]\leq C,\qquad C=0.35
$$

where $S_h=0$ in the unforced model. To see the depth bound, the outgoing part of the water flux from cell $i$ at a face has coefficient $(a_f\pm w_{n,i})h_i^\star/2$. The two velocity signs in each direction cancel in the sum after bounding $h_i^\star\le h_i$; both coefficients are nonnegative before this bound. The total directional drain is at most $a_xh_i/\Delta x+a_yh_i/\Delta y$, since reflected faces have zero mass flux, and the negative source is bounded by the last term. For $C<1$, the exact Euler depth is therefore strictly positive from wet initial cells. For the isolated explicit diffusion update with mobility frozen, the stated diffusion term bounds the sum of off-diagonal weights per cell, giving nonnegative weights and a discrete maximum principle for that suboperator when $\Delta t$ times the bound is at most 1.

The gravity speed bounds are not eigenvalue bounds for the fully coupled morphodynamic operator. The advective bed flux is centered; neither a coupled CFL theorem nor a bound against under-resolved bed oscillations (particularly with small or zero $\beta$) follows from the two component estimates. The solver rejects dry input, aborts on loss of the wet/finite state, does not clip updated depths, and is not a wetting–drying or shock scheme.

## Run and results

From the repository root:

~~~powershell
$env:OPENBLAS_NUM_THREADS='1'; $env:OMP_NUM_THREADS='1'; $env:MKL_NUM_THREADS='1'
python -B -m unittest discover -s delivery/future_work -p test_ibvp.py -v
python -B delivery/future_work/ibvp.py --output delivery/logs/future_work/ibvp.json
~~~

The [solver](ibvp.py) uses NumPy only; [six unit tests](test_ibvp.py) and all nine local gates passed. The [JSON receipt](../logs/future_work/ibvp.json) records the configuration, source hash and stagewise checks. The grid box was $4\times3$ m; the scales and times are synthetic.

| Case | Measured result |
|---|---|
| Nonflat lake: smooth bed plus cross-basin step, $20\times15$, $T=1.20$ s | Maximum changes $5.55\times10^{-17}$ m in $h$, $2.05\times10^{-16}$ m²/s in momentum components, and exactly zero in $B$; both budgets exactly unchanged. For contrast, adding a naive sole-direction LLF viscosity on $B$ at the initial state produces a spurious maximum bed tendency of $0.188$ m/s. |
| Unforced, $32\times24$, $T=0.50$ s | Minimum $h=0.21105$ m, maximum Froude number $0.4554$, both active and inactive sediment cells, maximum bed change $1.267\times10^{-4}$ m. Absolute water/solids budget defects at most $8.9\times10^{-16}$/0 m³, with both wall fluxes exactly zero. |
| Same unforced test at half CFL, $C=0.175$ | Still wet, with identical budget tolerance. Final maximum differences from the $C=0.35$ run: $2.46\times10^{-3}$ m in depth and $1.80\times10^{-6}$ m in bed elevation. This is a finite-horizon sensitivity check, not a proof of stability. |
| Forced manufactured test, $T=0.50$ s | Strictly wet on all four grids (minimum over runs $0.3114$ m); maximum integrated water and solids budget defects across all grids and steps $1.79\times10^{-15}$ and $2.23\times10^{-16}$ m³. |
| Independent frozen-mobility diffusion check | For $M=0.006$ m²/s, suppress the advective part and evolve a Neumann cosine eigenmode of the constant $D=\beta M/(1-p)=0.03$ m²/s diffusion equation. RMS errors $1.492\times10^{-3},3.811\times10^{-4},9.578\times10^{-5}$ m, orders $1.969,1.992$. This checks the reused stencil against the exact exponential decay, not the fully coupled system. |

The manufactured exact fields use $X=\pi x/L_x,\ Y=\pi y/L_y$:

$$
\begin{aligned}
h &= 0.35+0.025\cos(1.3t)\cos X\cos Y,\\
B &= 0.12+0.030\cos X\cos Y+0.006\sin(1.7t)\cos X\cos(2Y),\\
u &=0.84\cos(0.7t)\sin X\cos Y,\qquad
v=0.68\cos(0.5t)\cos X\sin Y.
\end{aligned}
$$

Forcing is the **continuous** PDE residual of these fields, with bed forcing entered as a $B_t$ rate (multiply by $1-p$ for the solid-volume source ledger). Both normal velocity and normal bed slope vanish at the walls. The source derivative is checked independently by continuum finite differences at active/inactive points. Grid initial/reference states and sources are cell-averaged by tensor two-point Gauss quadrature; no FV residual is used to manufacture the source. A separate test with a nonzero volume integral exercises source accounting as the trigonometric sources have zero continuum integrals.

| Cells | RMS $h$ (m) | RMS $hu$ (m²/s) | RMS $hv$ (m²/s) | RMS $B$ (m) |
|---:|---:|---:|---:|---:|
| $16\times12$ | $7.122\times10^{-3}$ | $2.729\times10^{-2}$ | $2.202\times10^{-2}$ | $2.610\times10^{-5}$ |
| $32\times24$ | $3.779\times10^{-3}$ | $1.447\times10^{-2}$ | $1.157\times10^{-2}$ | $1.436\times10^{-5}$ |
| $64\times48$ | $1.948\times10^{-3}$ | $7.448\times10^{-3}$ | $5.928\times10^{-3}$ | $7.500\times10^{-6}$ |
| $128\times96$ | $9.892\times10^{-4}$ | $3.778\times10^{-3}$ | $3.000\times10^{-3}$ | $3.823\times10^{-6}$ |
| Last refinement order | 0.978 | 0.979 | 0.983 | 0.972 |

## Named reference checks, not benchmark runs

| Verified primary source | Source scope and comparison status |
|---|---|
| [Bürger, Fernández-Nieto, Garres-Díaz & Moya (2025), *Advances in Water Resources* 206, 105178](https://doi.org/10.1016/j.advwatres.2025.105178); [author preprint §§2–4](https://www.ci2ma.udec.cl/pdf/pre-publicaciones2/2025/pp25-18.pdf) | Governing balance laws are written in one horizontal dimension. Their model includes an effective-shear treatment of gravitational effects and options for suspended sediment, exchange, and nonhydrostatic pressure. Their well-balanced methods correct sediment viscosity in Rusanov/HLL or use the PVM-2I solver. The preprint includes dune transport and the overtopping experiment with inflow and initially dry cells; these are outside the present bounded wet fixture. No PVM-2I/Rusanov-WB/HLL-WB series or experimental curve was reproduced. |
| [Ersing & Winters (2026), *Journal of Computational Physics*, 115456](https://doi.org/10.1016/j.jcp.2026.115456); [author preprint §§4–5](https://arxiv.org/html/2601.09450v1) | The model is a 1D nonconservative SVE system with an active sediment contribution in momentum; §4 discusses both Grass and MPM, but §5 uses Grass for the DGSEM tests. Numerical tests include a manufactured solution, a periodic channel dune, and a discontinuous lake at rest. The last is conceptually analogous, but the test setup and numerical operator here differ. Their paper links a reproducibility repository; we did not run their DG code or measure comparative error, entropy, or cost. |

A comparative benchmark needs a common PDE, dimensional coefficients, geometry and wall data, aligned reference outputs, and both numerical operators evaluated at matched resolutions and times. None is claimed by these internal checks.
