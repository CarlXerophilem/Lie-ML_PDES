# Mathematical audit of the compact dissertation

**Pre-repair finding:** two displayed Eulerian elimination weights are wrong for general gravity $g$, and the unrestricted scalar calculation has an $m=5$ power collision that the existing affine-stratum replay misses. These are defects in the published proof and its coverage; the corrected algebra did **not** uncover a new symmetry or overturn the stated 1D dimensions. There are also false scope statements and a materially understated numerical residual in Table E.1.

The correction is tracked in the [resolution table](#correction-disposition) below. The original findings and their source anchors are retained against the frozen revision.

**Version.** [Frozen manuscript](https://github.com/CarlXerophilem/Lie-ML_PDES/blob/9e1bf52dda9d665ac67b8b89b770209a4c2335a0/draft/dissertation_wku_compact.tex) at commit `9e1bf52dda9d665ac67b8b89b770209a4c2335a0`, source SHA-256 `7774cfc292cefe9dbd1a20f4c2cf0f5c3359719d4961adad83caedec0378020a`. Line numbers refer to that source. In [the frozen rendered PDF](https://github.com/CarlXerophilem/Lie-ML_PDES/blob/9e1bf52dda9d665ac67b8b89b770209a4c2335a0/draft/dissertation_wku_compact.pdf), the symmetry classification is **Theorem 2.7**, not 2.6; Remark 2.6 shares the theorem counter. The bed-drift theorem is 2.8, the cubic example is 2.9, and (4.1) is the cubic wave, not the Picard radius (4.2).

**Reading the list.** An *error* is a false identity, implication, scope statement, or data transcription. A *gap* is a missing step or hypothesis that matters for what the text claims. A *limit* is not an error when declared. The listed changes are recommendations; the thesis and its results files were not edited. This initial audit cannot establish that no other mistakes remain.

## 1. Lie theory and reconstruction

### M01 — Two incorrect Eulerian elimination weights (error; load-bearing)

[Appendix A.1, line 2079](https://github.com/CarlXerophilem/Lie-ML_PDES/blob/9e1bf52dda9d665ac67b8b89b770209a4c2335a0/draft/dissertation_wku_compact.tex#L2079). In the second left-nullspace combination replace $ghu\,E_2[h_x]$ by $hu\,E_2[h_x]$; in the third replace $hu^2\,E_2[h_x]$ by $(hu^2/g)\,E_2[h_x]$. Here $E_i[\cdot]$ indexes a **row of the $1+1$ system**, not the planar model $\mathcal E_2$.

Let $C$ be the $3\times3$ matrix of linear spatial-jet coefficients and $J=D_{(h,u,B)}\eta$. For projectable generators the part depending on $J$ is the commutator $A_EJ-JA_E$. Contracting it with a matrix that commutes with $A_E$ gives zero by cyclicity of the trace. The three combinations are

$$
\operatorname{tr} C,\qquad u\operatorname{tr}(A_E C),\qquad
\operatorname{tr}\!\left(\left[\frac u g A_E^2-\frac{u^2}{g}A_E-quI\right]C\right),
\qquad q=m\kappa u^{m-1}.
$$

At $g=2,\ h=u=q=1$, set $\eta^h=h-1$ and all other generator components to zero. All generator values vanish at the point, but $J=\operatorname{diag}(1,0,0)$, giving $C_{12}=-1,\ C_{21}=2$ and zeros elsewhere. The **printed** second and third combinations give $2$ and $1$; the corrected ones give zero. A smoke test at $g=1$ cannot see this error. Recomputing the compatibility after these corrections reproduces the printed $h$ coefficient $-2gu^2(gmq\tau_x+\xi_t)$ and the separate $m=1$ condition. In the write-up make explicit that the remaining compatibility at $\tau_x=\xi_t=0$ forces $(m-3)(\tau_t-\xi_x)=0$ before simplifying $\eta^h$ to $2h(\xi_x-\tau_t)$.

### M02 — Unrestricted and affine resonance sets are different (proof/replay gap; dimensions survive)

[Theorem 2.7, lines 603–629](https://github.com/CarlXerophilem/Lie-ML_PDES/blob/9e1bf52dda9d665ac67b8b89b770209a4c2335a0/draft/dissertation_wku_compact.tex#L603) and [Appendix A.1, line 2077](https://github.com/CarlXerophilem/Lie-ML_PDES/blob/9e1bf52dda9d665ac67b8b89b770209a4c2335a0/draft/dissertation_wku_compact.tex#L2077). The stated $\{1,2,3,4\}$ is correct for **Step 2's affine matrices**. It cannot be reused to justify the **unrestricted Step 1**, as the [existing replay scheduler](lie_reduce/determining.py#L223) does. Also name $69\times12$ and $61\times12$ as *generic* sizes (or explicitly zero-pad specialized matrices).

Write $p=\phi_t>0,\ q=\phi_s>0$, $a=\phi_{tt}, b=\phi_{ts}, c=\phi_{ss}, e=\phi_{tts}, f=\phi_{tss}$. Eliminate $\phi_{ttt}$ using its coefficient $q$ and clear by $p^3q^Q$ with $Q=4$ for $\mathcal E_P$ and $Q=5$ for $\mathcal E_L$. In the same $bq^Q$ channel there are terms

$$
\begin{array}{ll}
\mathcal E_P:&-p^6\tau_{\phi\phi}-2g\kappa m(m-1)p^{m+1}(\eta_{\phi t}-\xi_{st}),\\
\mathcal E_L:&3p^6\tau_{\phi\phi}-2g\kappa m(m-1)p^{m+1}(\eta_{\phi t}-\xi_{st}).
\end{array}
$$

Those two powers are one row at $m=5$. Grouping the complete unrestricted residual by the other jet and $q$ monomials gives 140 terms in 47 groups for $\mathcal E_P$, 153 in 52 for $\mathcal E_L$; the within-group collision set on $m\ge1$ is **$\{1,2,3,4,5\}$ in both** for this clearance. Exact specialization at $5$ still eliminates the Hessians and gives affine rank $8$ for each model.

**Preferred repair:** prove Step 1 without assuming the powers are distinct. The [audit replay](check_thesis_scalar_resonances.py) verifies the exact rows below in the cleared residual.

- For $\mathcal E_P$ use the $a^2q^5,\ a^2q^4,\ eq^5,\ bc$ channels; for $\mathcal E_L$ use $a^2q^6,\ acq^2,\ eq^6,\ eq^4$. These force $\tau_\phi=\tau_s=\xi_t=\xi_\phi=\eta_s=0$ without a split by $m$. The $eq^5$ channel in $\mathcal E_L$ also gives $\eta_t=0$ after $\tau_\phi=0$.
- The $fq^{Q-2}$ channel gives $gp^3(3\eta_\phi-2\tau'-\xi')=0$, hence $\eta=A(t)\phi+C(t)$, $\xi''=0$, and $3A'=2\tau''$. The $aq^{Q+1}$ row gives $p^3(4A'-3\tau'')$ in $\mathcal E_P$ or $p^3(3A'-3\tau'')$ in $\mathcal E_L$, so $A'=\tau''=0$.
- The $fq^{Q-1}$ row now factors as $-g\kappa mp^{m+1}[(m-3)p(A-\tau')+(m-1)C']$. Only the ordinary powers $1,p$ are split after factoring, for **every** $m\ge1$. In $\mathcal E_P$ the $bq^Q$ row gives $p^3C''=0$; in $\mathcal E_L$ we already have $C'=0$. Direct prolongation or finite actions give sufficiency for the surviving generators. No exclusion of $m=5$ is needed in the repaired proof.

### M03 — Invariance is not a solution (error)

[Figure 1.1, lines 224–230](https://github.com/CarlXerophilem/Lie-ML_PDES/blob/9e1bf52dda9d665ac67b8b89b770209a4c2335a0/draft/dissertation_wku_compact.tex#L224). $Q_X=0\implies\mathcal R_{\mathfrak h}[F]=0$ is false. For $u_t+u_x=0$, take the admitted $X=\partial_t$ and $u(t,x)=x$. The graph is invariant but the reduced residual is $F'(x)=1$. Use “$Q_X=0$ gives $U=\ell[F]$; impose $\mathcal R_{\mathfrak h}(F)=0$ to obtain a solution.” Make the same distinction in the orbit drawing caption at [line 531](https://github.com/CarlXerophilem/Lie-ML_PDES/blob/9e1bf52dda9d665ac67b8b89b770209a4c2335a0/draft/dissertation_wku_compact.tex#L531): a lifted graph is an invariant *solution* only after it satisfies the quotient.

### M04 — The converse tangency test needs realizability (error as a general theorem)

[§2.1, lines 275, 286–307](https://github.com/CarlXerophilem/Lie-ML_PDES/blob/9e1bf52dda9d665ac67b8b89b770209a4c2335a0/draft/dissertation_wku_compact.tex#L298). Tangency to a regular equation locus suffices for local preservation of graph solutions. Preservation of all actual solutions need not imply tangency at abstract jets that no solution realizes. For the regular first-order system $u_x=0,\ u_y=xu$, differentiating once shows $u=0$ for every local solution. Thus $u\mapsto e^{\epsilon x}u$ preserves the actual solutions, but for $X=xu\partial_u$, $\operatorname{pr}^{(1)}X(u_x)=u+xu_x=u$ on the formal equation locus, which admits $u\ne0$. Define the determining equation using formal jet-locus preservation, or assume local solution jets fill (or are dense in) the locus for the converse. Restrict transformations of graphs to neighborhoods where the transformed base projection stays invertible.

The advection example's claim that using an infinite-dimensional symmetry *must* collapse the PDE or introduce gauge freedom ([line 317](https://github.com/CarlXerophilem/Lie-ML_PDES/blob/9e1bf52dda9d665ac67b8b89b770209a4c2335a0/draft/dissertation_wku_compact.tex#L317)) is not a theorem. For $u_y=0$ in $(t,x,y)$, arbitrary reparametrizations of $t$ give an infinite-dimensional group with rank-one base orbits; invariant fields $u=F(x,y)$ still satisfy the nontrivial quotient $F_y=0$. The task only needs a finite-dimensional, regular choice.

### M05 — State the reduction map and its chart correctly (proof/normalization gaps)

[Theorem 2.4, lines 421–432](https://github.com/CarlXerophilem/Lie-ML_PDES/blob/9e1bf52dda9d665ac67b8b89b770209a4c2335a0/draft/dissertation_wku_compact.tex#L423). Take $F$ with $(x_\Sigma(z),F(z))\in E$ and shrink to a regular orbit tube. At line 431, $\pi$ restricted to a point orbit is a local diffeomorphism **onto its base orbit**, not onto the $p$-dimensional open base when $r_{\rm orb}<p$. Equal rank means the orbit tangent intersects the fiber tangent trivially; the *saturated graph*, not an individual orbit of lower dimension, is transverse to the fibers. A flow-box/implicit function argument with the transverse section proves the desired local graph statement. [Anderson–Fels–Torre](https://arxiv.org/abs/math-ph/9910015) separate the invariant-section construction from the reduced equations.

The scalar $c_\Sigma(z)\ne0$ is **valid** if Equation (2.8) merely defines the section restriction, since $c_\Sigma=1$ works for a vector residual too. If replacing the rows by normalized polar components and clearing distinct factors, use a pointwise invertible $C_\Sigma(z,j^nF)$ instead. For the footnote, “$\det\mathsf M\not\equiv0$” does not give pointwise equivalence of $\Delta$ and $\mathcal R$ everywhere in the tube, nor does a non-identically-zero base Jacobian certify an entire chart. Use nonzero Jacobian and invertible multiplier on the chosen domain **if that is what certifies both directions**. The identity $\Delta=\mathsf M\mathcal R$ alone only needs $\mathsf M$ defined for the forward implication; the theorem's reverse direction can use the section or orbit preservation, with no multiplier claim.

### M06 — A shared scalar profile need not have a shared bed (error if the catalog means the same lift)

[Appendix B, lines 2175–2176](https://github.com/CarlXerophilem/Lie-ML_PDES/blob/9e1bf52dda9d665ac67b8b89b770209a4c2335a0/draft/dissertation_wku_compact.tex#L2175). $D_s((\phi_t/\phi_s)\mathcal A)=0$ ensures that a $\mathcal E_P$ solution also solves the **scalar** $\mathcal E_L$ equation. It does not turn the advected-law bed lift into a fixed-station Exner lift. Example on $t>0$: $\phi=s+t+t^2/2$ has $p=1+t,\ q=1,\ \mathcal A=1,\ T_m=0$, so both scalar residuals vanish. With zero additive datums,

$$
b_P=-s/g,\qquad b_L=-(s+t+t^2/2)/g,\qquad
B_P(t,x)=-(x-t-t^2/2)/g,\qquad B_L(t,x)=-x/g .
$$

Then $B_{P,t}+\kappa(u^m)_x=(1+t)/g\ne0$. On the positive chart the **same** $B$ solves both sediment laws only if $uB_x=0$, equivalently $\mathcal A=0$ for the reconstructed momentum equation. On overlap of the two scalar solution sets explicitly reconstruct $B_L$ from the compatible one-form; do not reuse $B_P$. Theorem 2.3's compatible one-form, sign, and $C^3\to C^2$ regularity are consistent.

### M07 — Domain and reduction-order corrections

- **Missing Laurent chart condition** ([2157, 2170](https://github.com/CarlXerophilem/Lie-ML_PDES/blob/9e1bf52dda9d665ac67b8b89b770209a4c2335a0/draft/dissertation_wku_compact.tex#L2157)). Since $\phi_t=2\sigma F'(\sigma)/t$ and $\phi_s=t^2 F'(\sigma)$, the listed $\sigma>0$ and $F'>0$ still allow $t<0$, which violates $\phi_t>0$. Add $t>0$ (and take the simply connected reconstruction chart; restrict to an injective Eulerian map).
- **The common-scale integral is not the travelling-wave quadrature** ([819–824](https://github.com/CarlXerophilem/Lie-ML_PDES/blob/9e1bf52dda9d665ac67b8b89b770209a4c2335a0/draft/dissertation_wku_compact.tex#L819), [2156, 2169](https://github.com/CarlXerophilem/Lie-ML_PDES/blob/9e1bf52dda9d665ac67b8b89b770209a4c2335a0/draft/dissertation_wku_compact.tex#L2169)). The common-scale $F'=p,\ p'=I_0/L(z,F,p)$ is generally a coupled second-order equation for $F$, not the separated implicit quadrature for $p$ of the travelling-wave case. List them separately. At $L=0$ the divided equation fails, but $I_0=0$ leaves solutions to check in the undivided equation. Likewise $Q'=0$ excludes $C^1$ drift with $\alpha\ne0$, not constant $\alpha=0$ solutions ([line 2167](https://github.com/CarlXerophilem/Lie-ML_PDES/blob/9e1bf52dda9d665ac67b8b89b770209a4c2335a0/draft/dissertation_wku_compact.tex#L2167)).
- **Non-power flux does not remove all scaling** ([line 547](https://github.com/CarlXerophilem/Lie-ML_PDES/blob/9e1bf52dda9d665ac67b8b89b770209a4c2335a0/draft/dissertation_wku_compact.tex#L547)). The common $(t,x)\mapsto(\lambda t,\lambda x)$ dilation with unchanged fields multiplies all three residuals by $\lambda^{-1}$ for *every* velocity-only $Q$. Even the extra cubic symmetry is unaffected by adding a constant to $Q=\kappa u^3$. Say that a nonhomogeneous flux such as the damped example can break the additional *velocity/amplitude* scaling.

## 2. Annular model, crossings, and analytic proofs

### M08 — The independent-$C_3$ saddle-node needs $b\ne0$ (missing hypothesis; counterexample)

[§5.3, lines 1887–1899](https://github.com/CarlXerophilem/Lie-ML_PDES/blob/9e1bf52dda9d665ac67b8b89b770209a4c2335a0/draft/dissertation_wku_compact.tex#L1887). Explicitly restrict the saddle-node sentence to $\delta=0$ and $b\ne0$, as [the supporting derivation](future_work/critical.md#2-the-threshold-fast-graph-slow-graphs-and-two-different-folds) does. Independently shift $\eta=(C_3-\overline C_3)/G$ at $(m,k,\delta)=(7/2,9,0)$. In $\dot x=y,\ \dot y=F(x,y;\eta)$ the equilibrium equation on $y=0$ is

$$
F(x,0;\eta)=\alpha\eta-30x^3+O(x^4+|\eta x|),\qquad \alpha=3/2^{5/4}>0 .
$$

Thus $\eta=(30/\alpha)x^3+O(x^4)$ is locally strictly monotone, not a fold. The pinned $\delta$-unfolding with $b\ne0$, the quadratic contact there at the threshold, and the slow cubic crossing when $b=0$ in the declared box are different statements. At nodes the integer ratio identifies a *possible* obstruction. Vanishing of the order-$q$ residual, not the ratio alone, distinguishes the compatible resonant germ.

### M09 — Don't extend the saddle margin or the numerical annulus to the whole family (error in scope)

[Appendix B, lines 2158 and 2171](https://github.com/CarlXerophilem/Lie-ML_PDES/blob/9e1bf52dda9d665ac67b8b89b770209a4c2335a0/draft/dissertation_wku_compact.tex#L2158). Use the actual compatible-saddle hypotheses $\Delta_c=N=0,\ \det\mathbf J_*<0$ for the two **local** analytic germs. The equivalence to $\delta>0$ is for the anchored $f=0$ family only. At $g=G=C_1=C_2=r_*=H_*=1$, $f=2,\ m=3,\ k=6,\ \gamma=-11/3,\ C_3=19/6$, compatibility holds and the $f=0$ expression would report $\delta=1$, but $\mathbf J_*=\left(\begin{smallmatrix}2&3\\ 23/3&14\end{smallmatrix}\right)$ has determinant $5>0$. Treat the numerical span $[0.85,2]$ as an observation on 56 anchored $\ell_+$ cases, not on $H_\pm$ for arbitrary saddles. The four-component Cartesian audit has showcased cases, not universal tube-wide validity. It is not a proof of global branch continuation or that a reported event is the exact endpoint.

### M10 — A flux ratio is not a hydrostatic scale (error in physical inference)

[§3.2, lines 914, 925–944](https://github.com/CarlXerophilem/Lie-ML_PDES/blob/9e1bf52dda9d665ac67b8b89b770209a4c2335a0/draft/dissertation_wku_compact.tex#L925). $\chi_{\rm slope}>1$ means the downslope flux exceeds the advective bedload flux in magnitude, not that the physical bed is too steep for hydrostatics. The two showcase profiles already give sampled physical slopes $0.0640,0.0571$ while $\chi_{\rm slope}$ reaches $4.20,7.44$. Changing $H_0/L_0$ can make the slope smaller without changing the ratio for the fixed dimensionless solution. State the geometric diagnostics separately and specify whether their extrema are sampled. “One-way closure” should mean omitted feedback such as stress/drag, not no bed feedback: $g\nabla B$ is in water momentum. A wedge is incompatible with impermeable radial-cut walls **if the swirl produces nonzero normal flux there**; the “never walled” wording is false for a no-swirl member.

For the sediment-budget units, the dimensionless $Q_s$ is the *porosity-adjusted* transport; the dimensional solid-volume discharge is $(1-\epsilon_{\rm bed})H_0U_0L_0\,Q_s$. If $c_{\rm d}$ is a physical bed-height rate, then $c=T_0c_{\rm d}/H_0$; no extra porosity factor multiplies this height rate. In [line 877](https://github.com/CarlXerophilem/Lie-ML_PDES/blob/9e1bf52dda9d665ac67b8b89b770209a4c2335a0/draft/dissertation_wku_compact.tex#L877) make the 1D identification on the positive scalar velocity chart explicit: otherwise the signed flux is $K|u|^{m-1}u$, not $Ku^m$.

**Characteristic determinant notation** ([line 1259](https://github.com/CarlXerophilem/Lie-ML_PDES/blob/9e1bf52dda9d665ac67b8b89b770209a4c2335a0/draft/dissertation_wku_compact.tex#L1259)). The Eulerian principal matrix has bottom row $(0,q,0)$ with $q=m\kappa u^{m-1}$ as defined in Appendix A.1. Thus $\det A_E=-ugq=-ug\,\partial_u(\kappa u^m)$, not $-ugq_u$ under that $q$ definition. At $m=1$ the latter would vanish while the determinant does not. Define $q_b=\kappa u^m$ and write $-ug\,\partial_u q_b$ consistently. In the frozen-bed discussion, the speeds $\pm\sqrt{gH}$ are relative to the fluid; $V\pm\sqrt{gH}$ are measured in the fixed radial coordinate.

### M11 — Explicit slope exclusion in Theorem 3.1 (clarification, theorem stands)

[Lines 1440–1453](https://github.com/CarlXerophilem/Lie-ML_PDES/blob/9e1bf52dda9d665ac67b8b89b770209a4c2335a0/draft/dissertation_wku_compact.tex#L1440). The current argument already writes $\lambda_\pm\ne0$ and only divides after reducing to these slopes. Add the bridging sentence: for any $C^1$ slope $\ell$, the first-order identity gives
$$
\mathbf J_*(1,\ell)^\top=\lambda(1,\ell)^\top,\qquad
\lambda=(\Delta_c)_r+(\Delta_c)_H\ell .
$$
If $\lambda=0$, the displayed nonzero vector lies in $\ker\mathbf J_*$, contradicting $\det\mathbf J_*<0$. There is no need to assume a non-characteristic slope a priori. The two-sided $C^0$ uniqueness proof and the analytic-existence coefficient contraction are distinct and valid under the stated saddle hypotheses.

### M12 — Vector Briot–Bouquet convergence (proof sketch to tighten, theorem stands)

[Theorem 4.1, lines 1603–1610](https://github.com/CarlXerophilem/Lie-ML_PDES/blob/9e1bf52dda9d665ac67b8b89b770209a4c2335a0/draft/dissertation_wku_compact.tex#L1603). Write $\mathbb Z_{\ge1}$, not a convention-dependent $\mathbb Z_+$. Zero is allowed. [Rong, Proposition 2.1, p. 2](https://arxiv.org/pdf/1307.3823) supplies the holomorphic theorem in general dimension; complexify the real power series and use uniqueness plus conjugation for the real germ. If keeping a self-contained proof, use $(\mathcal L^{-1}a)_j=(jI-J)^{-1}a_j$ on series with zero constant. These resolvents have a finite uniform norm $C_J$: the finitely many small $j$ are invertible by nonresonance and the Neumann series gives a bound $2/j$ for $j>2\|J\|$. Shrink the coefficient ball and radius so $\mathcal L^{-1}\Psi$ maps the ball to itself with Lipschitz factor $<1$. A negative real-part spectrum after shifting is not by itself a contraction estimate in the original norm; no diagonalizability is needed for the resolvent argument.

### M13 — Laurent coefficient norm and tail (presentation correction and stronger valid bound)

[Theorem 4.2 and Appendix A.2, lines 1625–1629, 2126–2137](https://github.com/CarlXerophilem/Lie-ML_PDES/blob/9e1bf52dda9d665ac67b8b89b770209a4c2335a0/draft/dissertation_wku_compact.tex#L2126), [Table D.1, line 2395](https://github.com/CarlXerophilem/Lie-ML_PDES/blob/9e1bf52dda9d665ac67b8b89b770209a4c2335a0/draft/dissertation_wku_compact.tex#L2395). The verified ball is $\|v\|_{1/4}\le1/4$ in the weighted $\ell^1$ coefficient norm. Table D.1 credits a sup-norm ball without distinguishing any initial suggestion from the norm used in the proof. Explicitly record the **actual** certificate there. In the proof write $\|Y(q\,\cdot)-1\|_R\le qRM$ to justify the inverse by an algebra geometric series; a pointwise lower bound alone does not give a coefficient norm for the inverse.

The rational bounds $C=8611/54000$ and $33547/236250$ and the displayed first Laurent terms check out. The existing tail inequality (4.5) is loose, **not false**. At the fixed point,
$$
\sum_{n\ge1} n|c_n|\,4^{-(n-1)}=\|v\|_{1/4}\le C,\quad
|c_n|\le C\,4^{n-1}/n .
$$
Using the weighted sum directly, for $\vartheta=4g\sigma^4/w_0^3\le1$ the absolute tail satisfies
$$
|F-F^{[N]}|
\le \frac{Cw_0}{4\sigma}\frac{\vartheta^{N+1}}{(N+1)(4N+3)} .
$$
This stays finite at the endpoint. It is an upper bound, not a claim of optimality or an extension of analyticity past the radius. The analytic regular Picard radius $1/64$ is a separate check.

### M14 — Put the follow-up assumptions and derivations next to the claims (proof access and scope)

[§5.3, lines 1887–1949](https://github.com/CarlXerophilem/Lie-ML_PDES/blob/9e1bf52dda9d665ac67b8b89b770209a4c2335a0/draft/dissertation_wku_compact.tex#L1887). “Unproved in the dissertation body” does not mean no derivation exists. Replace the generic folder reference with the exact supporting results, or move their short arguments to a thesis appendix:

| Claim | Required statement / proof pointer |
|---|---|
| Threshold normal form and node resonances | [Critical-point analysis, §§2–3](future_work/critical.md): use $y=\Delta_c$, $\dot y=\Delta_{c,r}\Delta_c+\Delta_{c,H}N$; give the $b,d$ conditions and order-$q$ obstruction, not a universal obstruction theorem. |
| Radial stationary jump | [Continuous-bed weak extension, §4](future_work/critical.md#4-cdm-mathcal-e_2-a-continuous-bed-weak-extension): assume locally Lipschitz bed, piecewise smooth wet traces, nonzero discharge. The jump equations are $[HV]=0,\ [HV^2+gH^2/2]=0,\ [(HV)W]=0,\ [q_r]=0$, with $[B]=0$ by the chosen function class. For outward flow and $H_-<H_+$ the water specific-energy drop is $g(H_+-H_-)^3/(4H_-H_+)>0$; this is water entropy only, not a coupled selection law. The documented exact trace pair is nonsonic and has regular local continuations. |
| Five-dimensional kernel | [Exact common affine algebra](future_work/kernel.md#exact-common-affine-algebra): specify intersection over the admitted parameter family, fixed parameter-independent affine vector fields, interior only. Finite actions prove the five directions; exact rational on-shell rows give cubic rank $50$ out of $56$, then the cubic dilation fails at $m\ne3$. Exact witness rows give a necessary rank bound, unlike estimating rank from random floating samples. This is not a fixed-tuple, fixed-boundary, or unrestricted classification. |
| Uniform Fourier bound | [Flat-bed linear bound](future_work/kernel.md#a-uniform-linear-bound-not-a-nonlinear-or-boundary-stability-theorem): write **forward $t\ge0$**, $f=0$, constant wet depth, constant nonzero velocity, flat bed, plane or periodic. Exhibit the positive longitudinal symmetrizer and subtract the bounded particular solution for the transverse forcing before Plancherel. The statement does not imply decay of the transverse mode, nor nonlinear, annular, or active-Shields stability. |

The fixed-circulation potential formulation (Theorem A.1), the general-$f$ determinant, and the prescribed zero-throughflow bowl were checked separately. None gives a general IBVP or global profile theorem.

## 3. Computational claims and source fidelity

| ID / frozen anchor | Finding and required repair |
|---|---|
| **C01** [Table E.1, 2419–2425](https://github.com/CarlXerophilem/Lie-ML_PDES/blob/9e1bf52dda9d665ac67b8b89b770209a4c2335a0/draft/dissertation_wku_compact.tex#L2419) | **Wrong Taylor entries.** From the eight frozen `held_out_tuples[*].taylor_K16` records, $2.71\times10^{-11}$ is **Tuple 1's** near-window maximum, not the maximum over all eight. The latter is **$3.46\times10^{-4}$ (Tuple 4)**; the median of the per-tuple maxima is $2.49\times10^{-9}$. The same receipt gives **34.3 ms mean** (33.85 ms median) for coefficient construction, not 17.7 ms. Name the timing scope and aggregate, use generated macros, and do not interpret a machine-dependent time as an invariant. The other methods' global radial-momentum column is a distinct metric from solver-node or Cartesian finite-difference residuals. |
| **C02** [§4.2, 1660](https://github.com/CarlXerophilem/Lie-ML_PDES/blob/9e1bf52dda9d665ac67b8b89b770209a4c2335a0/draft/dissertation_wku_compact.tex#L1660), [1796, 1871, 2355–2367](https://github.com/CarlXerophilem/Lie-ML_PDES/blob/9e1bf52dda9d665ac67b8b89b770209a4c2335a0/draft/dissertation_wku_compact.tex#L2355) | **Threshold, not sonic root.** The code stops at $\operatorname{sgn}(\Delta_{c,0})\Delta_c/s=10^{-6}$, so $|\Delta_c|=10^{-6}s$ for a nonzero $s$. Call these ten numerically detected *near-sonic threshold events*. There is no validated $\Delta_c=0$ or $N\ne0$ at an exact stopping radius. The largest recorded $r_{\rm stop}$ is $0.8120915236779681$ (Train 29); the printed inequality $r_{\rm stop}\le0.81$ is false. Use “largest $\approx0.8121$,” or an upper bound outward-rounded to $0.813$ on the **recorded numbers**. [SciPy status $1$ is a terminal event; $-1$ is numerical failure](https://docs.scipy.org/doc/scipy/reference/generated/scipy.integrate.solve_ivp.html). |
| **C03** [App. C, 2344–2352](https://github.com/CarlXerophilem/Lie-ML_PDES/blob/9e1bf52dda9d665ac67b8b89b770209a4c2335a0/draft/dissertation_wku_compact.tex#L2344) | **Incorrect implementation claim.** The cancellation-free formula for $d$ is correct. The live [continuation RHS](planar/model.py#L267) computes $N/\Delta_c$ away from the anchor and starts at $s_0=10^{-3}$; [reference evaluation](planar/model.py#L415) uses Taylor for $s\le s_0$ and DOP853 dense output above that. No smooth $10^{-7}$ switch is implemented and derivative matching at the seam is not proved. Document the actual code or implement and validate a stable analytic extension before claiming it. |
| **C04** [1850, 1872, 2425, 2448, 2498, 2522, 2526, 2576, 2682](https://github.com/CarlXerophilem/Lie-ML_PDES/blob/9e1bf52dda9d665ac67b8b89b770209a4c2335a0/draft/dissertation_wku_compact.tex#L2448) | Where plots/table captions quantify the data as $\max_{r\in I}$, replace by $\max_{r\in\mathcal G}$ and define the evaluation grid; in the historical inverse plot use $\max_{j\le25}|\widehat Z(r_j)-Z_{\rm ref}(r_j)|$. No “true” profile or uniform error is available. The forward median sampled depth and bed discrepancies vs DOP853 are about $5.70\times10^7$ and $1.27\times10^9$ times smaller for Chebyshev; this is not an exact-profile accuracy ratio or an error bound for an individual case. The useful negative result is no demonstrated advantage at comparable accuracy, not no timing crossover. The quoted online amortization uses unlike-accuracy timings and excludes reconstruction work; say so. |
| **C05** [Fig. E.2, 2580](https://github.com/CarlXerophilem/Lie-ML_PDES/blob/9e1bf52dda9d665ac67b8b89b770209a4c2335a0/draft/dissertation_wku_compact.tex#L2574), [Eq. in-line and Fig. E.3, 2659–2662, 2738–2748](https://github.com/CarlXerophilem/Lie-ML_PDES/blob/9e1bf52dda9d665ac67b8b89b770209a4c2335a0/draft/dissertation_wku_compact.tex#L2659) | The scaling test is $X_4-X_5$, not $X_5$ as labeled in Fig. E.2. For $SO(2)$ the code normalizes by $\|\widehat H(P)\|_2$ on the **unrotated** probes; the printed general definition uses the transformed-input prediction in the denominator. Make them agree or give separate definitions. State 37 sampled angles and 30 probes; the 96 training points are uniform in $r$ and angle separately, not uniform in annular area. $H(r)$ is invariant exactly in real arithmetic, and vector lifts are **equivariant**, not invariant in Cartesian components. The $4.24\%$ vs $3.31\times10^{-16}$ observations match the receipt; do not claim a worst case over the continuum or attribute the Cartesian error solely to representation rather than the particular unconstrained fit. |
| **C06** [Historical inverse method, 2608–2636](https://github.com/CarlXerophilem/Lie-ML_PDES/blob/9e1bf52dda9d665ac67b8b89b770209a4c2335a0/draft/dissertation_wku_compact.tex#L2608) | The present text correctly labels clean-RMS normalization and scoring at fitted gauges as historical. For precise reproduction add the actual safeguards: the derivative baseline evaluates the residual with a floored depth, and the historical bed quadrature for the Lie maps uses depth floors. The Chebyshev optimization and final scoring use different orders (12/20 vs 16/28). The historical helper does not enforce every collocation-success flag; label them evaluated outputs, not all converged or physically certified profiles. The observation-only audit *does* reject failed collocations in its predictor and has a separate fit budget and status report; do not copy the historical settings into that table. Gaussian noises can be called i.i.d. **after standardization within each field**; the two physical fields have different RMS scales. |
| **C07** [Appendix A.1/B, 2082, 2085, 2176](https://github.com/CarlXerophilem/Lie-ML_PDES/blob/9e1bf52dda9d665ac67b8b89b770209a4c2335a0/draft/dissertation_wku_compact.tex#L2081) | The 2026 cubic amplitude is printed in **§3.4 after Eq. (24)**, not §4 ([Paliathanasis–Leon–Leach](https://www.mdpi.com/2227-7390/14/3/433)). Use $\beta=3\kappa$ there; direct substitution in the **two different scalar PDEs** gives $(1-12g\kappa)A^3=27g$ and $(1-4g\kappa)A^3=27g$ respectively. The [2022 source](https://www.mdpi.com/2073-8994/14/8/1679), Eq. (78), exchanges *amplitudes*, not scaling weights; both have the same $t^{-2}$ factor. Eq. (25)'s failed tangency test on water continuity and the 2026 proposition's omitted $m=1$ boost are source discrepancies, not mistakes in the thesis's corrected formulas. Define the adjoint via flow push-forward to disambiguate the sign convention. Do not say Python automatically verifies all optimal-system orbit classes unless an actual coverage check is identified; bracket checks and representative generation do not establish completeness. |
| **C08** [1649, 2352–2382, 2386](https://github.com/CarlXerophilem/Lie-ML_PDES/blob/9e1bf52dda9d665ac67b8b89b770209a4c2335a0/draft/dissertation_wku_compact.tex#L2372) | The saddle phase portrait uses $(2.5,6,2)$, not held-out Tuple 1; only the separate continuation figure shows Tuple 1's $\ell_-$ trajectory. “All ... execute deterministically” overstates byte-for-byte replay, particularly wall times, environment metadata and a benchmark regenerated on different libraries. Rename the receipt-only *finite-prefix diagnostic* key `tuple0_K8_cauchy_majorant_on_0p05` if it is reused: its underlying number does not bound the infinite coefficient norm, as §4.2 already warns. List a pinned publication build and a separate replay with tolerances and deliberate runtime/metadata exceptions. |

**Hardcoded metrics that matched.** In the committed receipts, the corrected upstream holdout log-RMSEs round to $0.604/0.611$, the corrected in-sample $(\beta,R^2_{\log})$ to $(1.614,0.336)$, and the equal-map mean Kinect RMSE to $4.395$ mm (ridge) versus $4.548$ mm (persistence) and $4.561$–$4.580$ mm (tested nonlinear fits). Table E.3's 18 medians match the frozen receipt after rounding; the two noiseless evaluations that hit the limit are properly qualified. The 25 fit and 24 midpoint locations are disjoint, and the committed weight hash matches. Source inspection shows that clean RMS sets synthetic noise, not the replay's fitting weights. These are **receipt/protocol checks** rather than fresh generation of experimental results. Table C.1's ten 3-decimal radii are threshold records, separate from C02's erroneous upper inequality. The legacy flume misjoin is already disclosed and retained as a negative control, not a new finding.

## 4. What to do with the proposed verification layers

| Gemini checkpoint | Disposition on this version |
|---|---|
| Smooth-to-affine separation | **Confirmed and sharpened:** $m=5$ is an actual extra unrestricted power collision; the same dimensions survive uniform rows and specialization. Repair M01–M02 before formalization. |
| Scalar/matrix multiplier | **Qualified:** scalar section restriction is sound. Repair the chart claim and specify invertibility when claiming pointwise equivalence through row transformations (M05). |
| Saddle characteristic slope | **Make explicit**, not a counterexample to Theorem 3.1 (M11). |
| Jordan blocks | **Tighten the sketch or directly apply Rong.** The theorem is valid without diagonalization (M12). |
| Laurent norm and bound | **Fix the disclosure's proof norm.** Sharpen the valid original bound if useful (M13). |
| Follow-up claims | **One missing hypothesis and several scope/visibility fixes.** The external derivations do distinguish local center, resonance, weak-water-entropy, and constant-base Fourier statements (M08, M14). |
| Trust base and hardcoded results | **Confirmed risk with actual counterexamples to the current tables/prose** (C01–C03). Other cited rounded values matched. CAS identities and finite numeric samples are different sorts of evidence. |

**Lean 4.** It would add value for a replayable *deductive* certificate after the statements are fixed; no Lean kernel verification was performed here. Start with the verified commutator trace identities, unrestricted coefficient channels and scalar witnesses, not with a formalization of an incorrect displayed statement. For weighted $\ell^1$ coefficient spaces take $R>0$; evaluation and integration are bounded, but differentiation is not an endomorphism at the same radius. For example $a_n=R^{-n}/n^2$ for $n\ge1$ has finite norm and a derivative of infinite norm at $R$. Use a smaller radius or a separate domain norm for the derivative. A second CAS is a useful independent cross-check, not proof that division or domain restrictions are valid.

**Validated continuation.** §4.2 already denies a continuum certificate. To upgrade it, certify the local seed using explicit coefficient and tail bounds, then validate the continuation, including positivity of $H,S$ and nonvanishing $\Delta_c$ away from the anchor. Near the known crossing certify the nonzero quotient $\Delta_c/\rho$ instead. A radii-polynomial argument must specify the domain/range, bound the full tail (not just the finite collocation matrix), and ensure the approximate inverse is injective or otherwise prove that the fixed point of $I-AF$ solves $F=0$. Match both half-solutions to the same certified local germ. The published 56-case continuation is a DOP853 monitor sweep; Chebyshev forward comparisons are on **8** held-out profiles, not 56 existing certified approximations. For a true secondary fold, isolate $\Delta_c=0$ in the desingularized flow, prove $N\ne0$ there, $\ddot r=(\Delta_c)_H N\ne0$, and exclude earlier obstructions. Looking for a sign change beyond the endpoint of a single-valued graph in $r$ is not a justified event certification.

**Repair order.** Correct M01–M06 before restating the main Lie results. Then apply M07–M14 and correct the numerics/figure claims, regenerating the quoted rows from named receipt fields. Keep explicit statuses for written proof, exact algebra replay, certified arithmetic, sampled agreement and empirical comparison. Add a stale-artifact check for plotted data and reported metrics rather than mechanically replacing mathematical constants or axis settings with macros.

### Replay

```powershell
python -B delivery/check_thesis_math_audit.py
python -B delivery/check_thesis_scalar_resonances.py --repo-m5
```

These are read-only witness checks. The standard symbolic entries (Eulerian, scalar, planar/exchange, `verify_planar.py`, and the order-6 source reproduction) were also run separately with writes confined to an ignored build subfolder; all exited successfully, including 42 planar checks. The 12 follow-up regression tests also passed. Their success does not remove the displayed errors or certify global numerical experiments. The [evidence ledger](thesis_math_audit_ledger.md) records scope, independent review, and replays.


## Correction disposition

The [revised compact source](../draft/dissertation_wku_compact.tex) and its [rebuilt PDF](../draft/dissertation_wku_compact.pdf) implement the following changes. Source-line links in the initial audit intentionally go to the pre-repair commit.

| Finding | Disposition in the revision |
|---|---|
| M01 | Replaced the invalid weight combinations with trace contractions that annihilate the commutator for arbitrary positive $g$. Included the subsequent $m=1$ and $m>1$ compatibility. |
| M02 | Wrote out the uniform selected rows before splitting real powers. The new scalar entry-point certificate verifies these rows on the built-in positive chart; it treats the unrestricted collision set separately and recomputes the specialized affine ranks, including $m=5$. |
| M03?M04 | Separated invariance from solving the PDE and formal equation-locus symmetry from preservation of realizable solutions. Kept the elementary witnesses. |
| M05 | Specified the local transverse tube, correct orbit codomain, graph lift and invertible residual row normalization where used. |
| M06 | Distinguished the two bed lifts, corrected the scalar-overlap claim, and gave an explicit simultaneous scalar solution whose printed-model bed fails Eulerian Exner. |
| M07 | Separated the regular common-scale IVP from the travelling quadrature, added $t>0$ to the local Laurent chart, distinguished a zero divided coefficient from nonexistence, and corrected the closure-scaling statement. |
| M08?M10 | Added $b\ne0$ to the independent-$C_3$ saddle-node condition. Separated the general local saddle from the nonrotating benchmark, and fixed the slope-ratio inference, units, and characteristic determinant. |
| M11?M13 | Excluded the characteristic slope without dividing by it; replaced the vector convergence sketch with a coefficient-resolvent proof; specified the Laurent coefficient norm and included its stronger endpoint-safe tail bound. |
| M14 | Added a proof section for the local threshold and node examples, continuous-bed jump, common affine intersection, and forward flat-base Fourier bound. No global jump, nonlinear stability or boundary claim was added. |
| C01?C03 | Corrected the Taylor time and worst sampled momentum residual, relabeled all near-sonic threshold records, and documented the actual Taylor/DOP853 evaluation seam. |
| C04?C06 | Matched sampled norms, grids, group action, normalization and historic fit protocol to the code. Stated what the timings do and do not compare. |
| C07?C08 | Corrected the source anchor and amplitude terminology. Bound audited numbers to committed receipts with an offline check; removed the unsubstantiated automation and deterministic-runtime claims. |

[Lean 4 arithmetic checker](formal/CompactArithmetic.lean): the Picard and Laurent rational bounds and the Eulerian coefficient-error witness are kernel checked with ordinary Lean axioms only. This is not a Lean proof of the analytic or PDE theorems. The global numerical runs remain sampled comparisons; interval continuation certificates and field PDE identification remain open.
