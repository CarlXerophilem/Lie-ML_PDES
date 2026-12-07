# Annular critical points and stationary jumps

In the anchored, nonrotating annular reduction of $\mathcal E_2$, $\delta=0$ is generically a pinned transcritical **equilibrium** bifurcation, not a saddle-node along the anchored parameter path. Its fast graph crosses the sonic line analytically; its slow graphs generically touch it without crossing. A codimension-two curve inside the exploratory parameter box has cubic slow crossings. In the real-node regime an integer eigenvalue ratio is only a **candidate** resonance obstruction: one exact second-order example obstructs analytic slow crossing, and another removes the obstruction. A separate continuous-bed weak extension supports a local entropy-dissipating stationary hydraulic jump, with a bed-slope kink rather than a bed-height jump.

## 1. Reduction and coordinates

Use the [compact dissertation](../../draft/dissertation_wku_compact.tex), equations `eq:planar`, `eq:DN` and `eq:bend-det`. For the critical-point analysis take $g=C_1=C_2=r_*=H_*=1$, $f=0$, $G>0$, $k=K/G\in[2,10]$, and $m\in[1.5,3.5]$. Vary $\delta$ outside the earlier positive computational interval; do not change the transport law. For $r,H>0$ put

$$
V=(rH)^{-1},\quad W=r^{-1},\quad S=V^2+W^2,\quad a=(m-1)/2,\qquad
P_Z=kV-\frac{\widehat C_3/r-\gamma r/2}{S^a},\quad
\Delta=H-V^2,\quad N=H(S/r-P_Z).
$$

The reconstruction is $Z'=P_Z$, $B=Z+ct$ with $\gamma=c/G$ and $\widehat C_3=C_3/G$. Fix $\widehat C_3=\gamma/2+2^a(k-2)$, so $\Delta=N=0$ holds at $(1,1)$ for every $\gamma$. The margin is $\delta=\gamma_*-\gamma$ with $\gamma_*=2^{a+1}[k(m-2)-2(m+1)]/3$.

Use $x=r-1$, $y=\Delta(r,H)$; $\Delta_H(1,1)=3$ makes this a real-analytic local coordinate chart. The desingularized flow and the graph equation are respectively

$$
\dot x=y,\qquad \dot y=F(x,y):=\Delta_r\Delta+\Delta_HN,\qquad
y\,\frac{dy}{dx}=F(x,y).
$$

Here the dot is an auxiliary flow time, not PDE time. The Jacobian in this chart is

$$
\begin{pmatrix}0&1\\ \alpha\delta&T\end{pmatrix},\qquad
T=2+\frac{m+1}{2}(k-2)>0,\quad \alpha=3/2^a>0 .
$$

It is similar to the dissertation Jacobian, so $\det J=-\alpha\delta$. Along a $C^1$ graph through the origin, differentiation to first order (equivalently division by $x$ and passage to the limit) gives $y'(0)=\lambda$ for a real eigenvalue $\lambda$. The associated depth slope is $(\lambda-2)/3$. Since $1-\mathrm{Fr}_r^2=\Delta/H$, $\lambda\ne0$ means a simple crossing, with $(\mathrm{Fr}_r^2)'(1)=-\lambda$.

## 2. The threshold: fast graph, slow graphs, and two different folds

At $\delta=0$ the eigenvalues are $T$ and $0$. In the nonzero direction write $y=x(T+w(x))$. Then $xw'=-w+\Psi(x,w)$ with analytic $\Psi$, $\Psi(0,0)=\Psi_w(0,0)=0$. The scalar Briot–Bouquet nonresonance theorem gives an analytic solution; it is also the unique $C^1$ depth graph with the fast slope. In fact, the difference of any two corresponding $w$ satisfies $x(w_1-w_2)'=(-1+o(1))(w_1-w_2)$, so a nonzero difference on either side cannot tend to zero. This reduction uses the analytic existence result of [Rong, Proposition 2.1](https://arxiv.org/pdf/1307.3823), not the saddle theorem's hypothesis $\det J<0$.

At $\delta=0$ define $b,d$ by $F(x,0)=b x^2+d x^3+O(x^4)$. The quadratic coefficient and its zero set are

$$
b=\frac{4m^2+22m+18-k(2m^2-m-5)}{3},\qquad
k_0(m)=\frac{2(2m^2+11m+9)}{2m^2-m-5}.
$$

The formula for $k_0$ is used only where its denominator is nonzero. To derive these coefficients without solving for $H(x,y)$, use $\Delta=0\Rightarrow H=r^{-2/3}$; there $\Delta_H=3$, so $F(x,0)=3N(r,r^{-2/3})$. Set $t=r^{1/3}$, so $H=t^{-2}, V=t^{-1}, W=t^{-3}$. The second derivative in $t$ divided by $18$ is $b$; the third derivative divided by $162$ minus the second divided by $27$ is $d$, all at $t=1$. On the degeneracy curve the simplification is

$$
d\big|_{k=k_0(m)}=-\frac{4(m+1)(12m^3+44m^2-47m-169)}{27(2m^2-m-5)}<0
$$

within the box. For $m\le3$ the numerator of $3b$ is positive: if the coefficient of $-k$ is nonpositive this follows immediately, and otherwise use $k\le10$ to bound it below by $84-16(m-1)^2$. Thus a zero requires $m>3$; the denominator of $d|_{k_0}$ is then positive, and the cubic polynomial in its numerator is positive at $3$ and increasing for $m\ge3$.

A $C^1$ local center manifold exists for this analytic vector field with eigenvalues $0,T$ ([Sideris, Corollary 9.1](https://web.math.ucsb.edu/~sideris/pdffiles/BookPublishedComplete.pdf#page=168)). Its tangent is the $x$ axis, hence it is a graph. More generally, **every** $C^1$ slow graph has $y'(0)=0$. Writing $F(x,y)=F(x,0)+y[T+O(|x|+|y|)]$ in the graph equation gives

$$
y(x)=-\frac{F(x,0)}{T+o(1)}.
$$

This proves quadratic contact with no Froude sign change when $b\ne0$, and cubic crossing with zero Froude derivative when $b=0$ in the box. The examples $(m,k)=(3,6)$ and $(7/2,9)$ give $y=-2x^2+o(x^2)$ and $y=(120/71)x^3+o(x^3)$, respectively. The slow depth slope at the anchor is in both cases $-2/3$. Neither analyticity nor uniqueness of the slow center graph is asserted.

**Pinned bifurcation versus fold.** The equilibrium equation is $y=0$ and

$$
F(x,0;\delta)=x\{\alpha\delta+b x+d x^2+O(|\delta x|+|x|^3)\}.
$$

Equivalently, extend the flow by $\dot\delta=0$ and let $y=h_c(x,\delta)$ be a local center manifold, tangent to the $(x,\delta)$ plane. Its graph invariance equation is $h_{c,x}h_c=F(x,h_c;\delta)$, so $\dot x=h_c=-F(x,0;\delta)/(T+o(1))$. The reduced leading terms are therefore $-\alpha\delta x/T-bx^2/T$; at $b=\delta=0$ the leading term is $-d x^3/T$.

For $b\ne0$ the second equilibrium curve meets the pinned origin with $x=-\alpha\delta/b+O(\delta^2)$, and the two equilibria exchange saddle/node type because their determinants have opposite leading signs and their traces remain positive. This is the transcritical equilibrium unfolding. For $b=0$ with $(m,k)$ fixed, the additional equilibrium equation is $\delta=-d x^2/\alpha+O(x^3)$: two nearby extra equilibria for small $\delta>0$, none for $\delta<0$. This is a cubic pinned unfolding, not an exact reflection symmetry claim.

Two actual folds are different from this anchored transition.

1. At a non-equilibrium sonic point where $N\ne0$, $\dot r=0$ and $\ddot r=\Delta_H N\ne0$; the trajectory's projection onto $r$ folds. That is a graph failure, not an equilibrium bifurcation.
2. At $b\ne0,\delta=0$, independently perturbing $\widehat C_3$ by $\eta$ (holding $\gamma$ fixed) gives $F(0,0;\eta)=\alpha\eta$. The equilibrium equation then has a genuine saddle-node unfolding: $F_\eta(0,0)=\alpha\ne0$, $F_{xx}(0,0)=2b\ne0$ along $y=0$, with nonsingular transverse eigenvalue $T$. One can also solve for $\eta(x)=-b x^2/\alpha+O(x^3)$ and recover the two-equilibrium versus no-equilibrium alternatives directly. This parameter path unpins the point.

## 3. Exact node resonances

The distinct unstable-node strip is $-T^2/(4\alpha)<\delta<0$. Put $\lambda_s=(T-\sqrt{T^2+4\alpha\delta})/2$ and $\lambda_f=(T+\sqrt{T^2+4\alpha\delta})/2$. Both are positive. A fast graph has a negative Briot–Bouquet index $\lambda_s/\lambda_f-1$ and remains uniquely analytic among $C^1$ fast graphs. A slow graph has index $\lambda_f/\lambda_s-1$. The complete list of **candidate** resonances in this strip is

$$
\delta_q=-\frac{qT^2}{\alpha(q+1)^2},\qquad
\frac{\lambda_f}{\lambda_s}=q,\qquad q=2,3,\ldots .
$$

This follows by taking $\lambda_s=T/(q+1)$ and multiplying the two eigenvalues; it is not a series-truncation observation. At the repeated real eigenvalue boundary $\delta=-T^2/(4\alpha)$, the Jacobian has one eigenline and the graph Briot–Bouquet index is zero, giving one analytic graph. This is not a distinct-node resonance. For $\delta<-T^2/(4\alpha)$ there is no real $C^1$ graph through the point because the necessary real tangent slope does not exist. No full regularity census is claimed for the repeated eigenline.

For a resonant slow direction use the depth slope $\ell_s=(\lambda_s-2)/3$ and solve for coefficients of $P_{q-1}(x)=1+\ell_s x+\sum_{j=2}^{q-1}a_jx^j$ in the undivided residual $\Delta H'-N$. The multiplier of $a_j$ at order $j$ is $j\lambda_s-\lambda_f$, so the lower coefficients are uniquely determined. Write $R_q$ for the coefficient of $x^q$ in the residual of $P_{q-1}$. Then:

- $R_q\ne0$ rules out a $C^q$ slow graph by Taylor's theorem.
- $R_q=0$ gives one analytic graph for each coefficient $a_q$. Indeed, setting $H=P_{q-1}+x^q v$ reduces the residual at order $q$ to $R_q+(q\lambda_s-\lambda_f)v+\lambda_s x v'$. After dividing by $x^{q+1}$ at resonance and zero residual, the result is an ordinary analytic equation for $v'$ with a nonzero coefficient at $x=0$. Thus the formal compatibility test is sufficient, not merely necessary.

The regularity distinction can also be checked via the convergent Poincaré–Dulac normal form ([Ilyashenko–Yakovenko, Theorem 5.5](https://doi.org/10.1090/GSM/086)). The two positive eigenvalues put the field in the Poincaré domain; for a distinct node the only possible nonlinear resonance is a slow power in the fast equation. With eigen-coordinates $(X,Y)$ the analytic normal form is $\dot X=\lambda_s X$, $\dot Y=\lambda_f Y+\beta X^q$ in the resonant case. On each punctured side $Y=X^q(C+(\beta/\lambda_s)\log|X|)$; $\beta=0$ exactly when $R_q=0$ by the analytic criterion above. This proves that an obstructed resonant slow germ still has many $C^{q-1}$ graph continuations, none $C^q$. For noninteger $p=\lambda_f/\lambda_s$ the normal form is linear: the slow family is $Y=C_\pm|X|^p$ on the two sides, and $C_\pm=0$ gives the unique analytic slow graph. Both eigenvectors have nonzero radial projection in the original chart; the return to radial graphs uses an inverse with nonzero first derivative. In particular, losing analyticity does not automatically force a hydraulic jump.

| Check | Exact conclusion |
|---|---|
| Dissertation example $(m,k,\delta)=(5/2,6,-2)$ | $20<\lambda_f/\lambda_s<21$ exactly, so both graph slopes admit analytic crossings; only the fast one is unique among all $C^1$ graphs with that slope. |
| $q=2,\ m=3,\ k=6,\ \delta=-400/27$ | $R_2=160/81$; no $C^2$ slow graph but $C^1$ logarithmic continuations. |
| $q=2,\ m=3,\ k$ the unique root of $3k^3-4k^2+14k-508=0$ in $(5,6)$, $\delta=\delta_2$ | $R_2=0$; the $x^2$ coefficient is free. $k\simeq5.70987838448$ is displayed only for orientation. |

For the last two rows the exact expression is $R_2=2(3k^3-4k^2+14k-508)/81$; the polynomial's derivative is strictly positive and its endpoint signs isolate the root. For the first row, compare the positive determinant $6/2^{3/4}$ with $21T^2/22^2$ and $20T^2/21^2$ using fourth powers. No catalog of the zero sets of $R_q$ for $q\ge3$ is claimed.

## 4. CDM-$\mathcal E_2$: a continuous-bed weak extension

**Definition.** Use distributional conservation of water mass, conservative depth-weighted water momentum and Exner flux:

$$
\begin{aligned}
h_t+\nabla\cdot(h\mathbf w)&=0,\\
(h\mathbf w)_t+\nabla\cdot(h\mathbf w\otimes\mathbf w+\tfrac12 gh^2 I)
 &=-gh\nabla B-fh\mathcal J\mathbf w,\\
B_t+\nabla\cdot\{|\mathbf w|^{m-1}(K\mathbf w-G\nabla B)\}&=0 .
\end{aligned}
$$

Assume bounded piecewise classical wet states, locally positive water speed and locally Lipschitz $B$ across a piecewise smooth interface so $\nabla B$ is a bounded a.e. function. The momentum source is then locally bounded, with no surface measure; the weighted equations agree with the primitive equations on smooth wet pieces. The bed assumption is part of this weak extension, not a proof that arbitrary distributional regularizations select it. A discontinuous bed would put a surface distribution into $\nabla B$ and leave products with discontinuous coefficients undefined without an additional law. See [Maldonado–Borthwick (2018)](https://doi.org/10.1098/rsos.172018) for distinct morphodynamic diffusion modeling, and [Bohr–Dimon–Putkaradze (1993)](https://www.cambridge.org/core/journals/journal-of-fluid-mechanics/article/abs/div-classtitleshallow-water-approach-to-the-circular-hydraulic-jumpdiv/575ACF777C7217B55BBAD4FAF33589E9) for viscous circular-water jump modeling. Neither supplies the present weak extension or its bed-flux proof.

**Stationary ring.** Let $[A]=A_+-A_-$, with $+$ the larger-radius trace, and take nonzero outward discharge $j=hV>0$. Integrating across a shrinking radial strip gives

$$
[hV]=0,\qquad [hV^2+gh^2/2]=0,\qquad [W]=0,\qquad
[B]=0,\qquad
[Q_r]=0,\quad Q_r=S^a(KV-GZ').
$$

The tangential momentum condition is first $[jW]=0$; the bed continuity is from the function class, while Exner gives the continuity of the **combined** advective–diffusive normal flux. For drift $B=Z+ct$ these imply the same $C_1,C_2,C_3$ on the two sides. In general $[Z']\ne0$. In particular, imposing equal advective bedload flux or equal bed slopes would insert unsupported extra constraints.

If the depths are distinct, $j^2=gH_-H_+(H_-+H_+)/2$. The map $H\mapsto j^2/H+gH^2/2$ is strictly convex with its minimum at $H_c=(j^2/g)^{1/3}$. If one trace is exactly sonic then both depths must be $H_c$ (the momentum difference from its minimum factors as $g(H-H_c)^2(H+2H_c)/(2H)$). Thus a nonzero hydraulic jump **straddles** sonic rather than having a sonic trace. Taking $H_-<H_+$ gives the supercritical-to-subcritical orientation. In this direction the water specific mechanical energy drop is

$$
\mathcal E_{\rm water,-}-\mathcal E_{\rm water,+}
=\frac{g(H_+-H_-)^3}{4H_-H_+}>0,\qquad
\mathcal E_{\rm water}=\tfrac12(V^2+W^2)+g(H+B).
$$

For positive $j$ this is the water mechanical energy entropy inequality across the stationary interface. Smoothly, the energy density $h|\mathbf w|^2/2+gh^2/2+ghB$ has flux $h\mathbf w\mathcal E_{\rm water}$ and source $ghB_t$; Coriolis does no work. The bounded source supplies no jump measure, so the flux inequality is the relevant local entropy check. This is not a claim about a total sediment–water entropy, vanishing viscosity selection, or evolution stability.

**Constructed local solution.** In the same anchored $f=0$ chart take $G=1$, $m=3$, $k=6$, $\gamma=-8/3$, $\widehat C_3=20/3$ and place the ring at $r_j=1$. Select traces $H_-=1/2$, $H_+=(\sqrt{65}-1)/4$, $Z_-=Z_+=0$. They give $j=1$, $W=1$, $Q_r=8$ on both sides; $Z'_-=52/5$ and $Z'_+=6/H_+-8/(1+H_+^{-2})\ne Z'_-$. The checked water specific energy loss is approximately $0.5740361$. The two traces have $\Delta\ne0$ so regular analytic IVPs for $H,Z$ exist on their own sides of the same radius. The exact jump conditions and prescribed common bed trace then make the joined solution distributionally valid on a sufficiently small annulus, with the water energy entropy inequality. The radius was prescribed, not selected by boundary data. The pair is an uncalibrated mathematical test, not a physical prediction at this slope.

The sampled consistency check integrates to $r=0.995$ and $1.005$ in DOP853 at two tolerances; over 51 samples per side it checks depth positivity and $|\Delta|>0$, water/sediment fluxes, and the integrated radial conservative momentum balance, splitting the quadrature at $r_j$. The maximum sampled flux defect is about $1.3\times10^{-14}$ and the integrated momentum defect is below $10^{-12}$ in the recorded run. These are floating-point checks, not interval enclosures; local weak existence follows from the exact traces and regular IVPs.

## Reproduction and scope

    python delivery/future_work/critical.py

[Exact/sampled checker](critical.py) · [JSON receipt](../logs/future_work/critical.json). It checks the anchored formulas, contact examples, resonance obstruction and exact trace identities, then runs the narrow-annulus audit. The literature check was bounded to the cited theorem and modeling references (arXiv/alphaXiv and public author/publisher texts, 2026-12-07; no citation-depth or novelty-exhaustiveness claim).

This analysis does not classify rotating or unanchored critical loci, prove all slow-germ analyticity or global annular continuation, compute all higher resonance obstruction loci, establish an IBVP-selected jump radius, or supply a discontinuous-bed or vanishing-viscosity law.
