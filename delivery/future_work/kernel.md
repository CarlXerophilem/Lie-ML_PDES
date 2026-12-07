# A restricted, verifiable (2+1)D PDE generator

`kernel.py` emits two explicit equation templates as SymPy expressions (Python API)
or JSON with printable equations (CLI). It does not fit coefficients or accept a
regression report as a configuration. Both templates evolve depth $h$, horizontal
velocity $\mathbf w=(u,v)$, and bed $B$. They use water mass and conservative
water momentum, and keep the sediment equation in divergence form. On smooth wet
states, the emitted E₂ momentum divided by $h$, after subtracting $\mathbf w$
times the mass residual, is precisely the dissertation's primitive momentum.
The thresholded Shields candidate is the separate SI, single-grain model in
`ibvp.py`, not a rewrite of E₂. At zero speed the inactive branch returns zero
without dividing by speed. The user supplies coefficients; every emitted instance
is marked **not field-calibrated**.

## Exact common affine algebra

Write $J(u,v)=(-v,u)$. At fixed scalar coefficients, an arbitrary constant
rotation $O\in SO(2)$ sends $\mathbf x\mapsto O\mathbf x$, $\mathbf w\mapsto
O\mathbf w$, and transforms both gradient and flux as vectors; $JO=OJ$.
Translation in time and either spatial coordinate does not change any coefficient
or derivative, and adding a constant to $B$ does not change $\nabla B$ or $B_t$.
These finite actions preserve both interiors, even across the mobility switch when
conservation is phrased with the flux. Thus both have the five generators
$\partial_t,\partial_x,\partial_y,\partial_B$ and
$R=-y\partial_x+x\partial_y-v\partial_u+u\partial_v$.

For the upper bound, let all seven affine point coefficients in
$(t,x,y,h,u,v,B)$ have arbitrary parameter-independent constants, giving 56
unknowns. The E₂ evolution equations give $U_t=F$ for $U=(h,u,v,B)$.
At 20 rational choices of positive-depth, nonzero-speed spatial jets and positive
coefficients, `verify_kernel.py` evaluates the exact point prolongation of
$U_t-F$ at $m=3$. It obtains **exact rank 50**, so every shared affine generator
lies in at most a six-dimensional space. This is not a sampling assumption:
each rational witness imposes a necessary condition on any identity, and the
explicit six finite symmetries provide the matching lower bound for a shared
fixed-cubic class. For the second derivative of $B$, the mixed jet is computed
from $B_{ti}=D_i F_B$; it is not set to zero or sampled independently.

The sixth cubic direction scales $(\mathbf x,\mathbf w)\mapsto
\lambda(\mathbf x,\mathbf w)$ and $(h,B)\mapsto\lambda^2(h,B)$, with $t$ fixed
and $\lambda>0$. The two terms in Exner scale with weights 2 (bed rate) and
$m-1$ (flux divergence). This is not an identity for any $m\ne3$: there are
wet spatial jets with nonzero flux divergence. Hence the common interior affine
kernel over the dissertation's exponent box, and over the collection that also
includes the Shields candidate, has **exact dimension five**. Stacking 20
additional $m=1$ witnesses also gives exact rank 51 on the full $m\ge1$ family;
the weight argument, rather than an out-of-box witness, justifies the claim in
the narrower box. This does not classify fixed tuples or unrestricted smooth
point symmetries. In particular, the E₂ cubic dilation is not a wall symmetry
of a fixed annulus. A fixed annulus admits rotation geometrically, whereas a
fixed rectangle does not admit any continuous spatial member of this algebra.
Specific initial, forcing and boundary data can break further generators.

On the annulus, $R$ and $T_c=\partial_t+c\partial_B$ commute. Their base and
total orbit ranks are both two for $r>0$ (the time and angular parts are
independent); locally $t=0,\ y=0,\ x>0$ is transverse. The E₂ throughflow ODE
requires $h>0$, $|\mathbf w|>0$ and $C_1\ne0$; for $C_1=0$ azimuthal
momentum does not prescribe the swirl. A divided radial equation
also requires $\Delta_c\ne0$; sonic points must use the undivided equation and
the separate gates in `critical.md`. This reduction is unavailable for the
rectangular-wall template.

## A uniform linear bound (not a nonlinear or boundary stability theorem)

Take a uniform flat-bed E₂ base $(h_0,\mathbf U,B_0)$, $h_0>0$,
$s_0=|\mathbf U|>0$, on the plane or a periodic domain, with $f=0$. This is an
exact smooth solution. For wave number $\kappa>0$ and a unit direction
$\mathbf n$, put $a=\mathbf U\cdot\mathbf n$, $a_\perp=\mathbf U\cdot
J\mathbf n$ and split velocity perturbations into longitudinal and transverse
components. Put

$$
b=K s_0^{m-1}\left(1+(m-1)\frac{a^2}{s_0^2}\right)>0,\quad
\chi=K(m-1)s_0^{m-3}aa_\perp,\quad D=G s_0^{m-1}>0 .
$$

The transverse component is passively advected. For the remaining three
coordinates (depth, longitudinal velocity, bed), write

$$
A=\begin{pmatrix}a&h_0&0\\ g&a&g\\0&b&0\end{pmatrix},\quad
P=\operatorname{diag}(g/h_0,1,g/b),\quad
E=\operatorname{diag}(0,0,1).
$$

In the frame of that transverse advection, the Fourier amplitudes satisfy
$\dot z=(-i\kappa(A-aI)-\kappa^2DE)z-i\kappa\chi e_3v_\perp$, with
$v_\perp$ constant. For homogeneous evolution, $PA=A^\top P$ and $PE=EP$
give $d\|z\|_P^2/dt=-2\kappa^2 D(g/b)|z_3|^2\le0$. For the driven equation
subtract a constant particular solution $(-q,0,q)v_\perp$ with
$q=\chi/(a+i\kappa D)$. If $a=0$ then $\chi=0$ and take $q=0$.
In every direction, $|q|\le K(m-1)s_0^{m-2}$ since $|a_\perp|\le s_0$.
At $\kappa=0$ all amplitudes are constant. The triangle inequality and one
homogeneous contraction yield the pointwise bound

$$
 \|(z(t),v_\perp(t))\|_{P\oplus1}
 \le (1+2K(m-1)s_0^{m-2}\sqrt{g/h_0+g/b})\,
     \|(z(0),v_\perp(0))\|_{P\oplus1}.
$$

$b$ is bounded above and below independently of direction, so Plancherel gives
a frequency- and time-uniform linear $L^2$ solution bound. In particular the
complete symbol, including the transverse forcing, has no high-frequency
exponential instability at this base. There is no decay claim for all waves;
the advected transverse mode persists. The estimate says nothing about
variable-depth, rotating or annular critical base profiles, dry states,
nonlinear stability, or the active Shields model. A constant translating
base with drag and no balancing source would not be an equilibrium of the
latter model.

This is a closure-specific result, not a general morphodynamic well-posedness
claim or literature-priority claim. For different mixed-grain and secondary-flow
closures, see [Chavarrías et al., JFM (2019), §3–4](https://doi.org/10.1017/jfm.2019.166);
for a different suspension and bedload system, see
[Langham et al., *Linear stability of shallow morphodynamic flows*](https://arxiv.org/abs/2007.15989).
The replay checks the matrix and particular-solution identities symbolically, then
checks 180 generated modes as a numerical regression test. Reversing diffusion
is a negative control that grows, not a regime admitted by the emitter.
