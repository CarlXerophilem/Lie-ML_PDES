# Lie Symmetry Reduction of PDE Systems: Geometry, Computation, and Reconstruction

Reviewed US English translation of `Lie_reduction.md`, followed by answers to the two research questions.

Review date: October 19, 2026.

The translation preserves the source's six stages and 13 steps. Mathematical changes are identified below; they are not presented as literal translations of the original claims. The scope is local classical point symmetry and local classical solutions unless another scope is stated explicitly.

## Review findings and corrections

The overall reduction strategy is valid under regularity, local solvability, and graph transversality conditions. The following qualifications are necessary for a mathematically defensible presentation.

| Priority | Source location and claim | Mathematical issue | Correction used below |
| --- | --- | --- | --- |
| Major | Overview and Step 9: one remaining independent variable gives an ODE system | The reduced equations can also include identities, algebraic constraints, or a differential-algebraic system; their effective differential order can drop. | Call the result a differential system in one independent variable, and check the leading derivative Jacobian before claiming a regular ODE normal form. |
| Major | Step 5: an \(r\)-dimensional subalgebra produces \(r\)-dimensional orbits | Isotropy can make orbit dimension smaller than algebra dimension. | Use \(s=\dim\mathfrak h\) and \(r=\dim(H\cdot z)\) separately. |
| Major | Step 7: all generators become \(\partial_{y^a}\) | Noncommuting generators cannot all become commuting coordinate fields. | Straighten their distribution. Individual generators generally remain variable linear combinations of \(\partial_{y^a}\). |
| Major | Steps 3 and 7: unrestricted point transformations are followed by a base quotient without further conditions | A nonprojectable point action need not induce an action on the independent-variable space. | Use extended submanifold jets in the general statement. Require projectability for the simpler bundle-coordinate construction, or check the transformed graph Jacobian directly. |
| Major | Step 4: the eliminated residual is always polynomial in free jets | General nonlinear elimination need not preserve polynomial dependence. | Split polynomial coefficients only after proving polynomial dependence. Otherwise use a justified functional identity or guarded denominator clearing. |
| Major | Step 9: symmetry necessarily produces an invertible multiplier factorization of the displayed residuals | Symmetry guarantees descent of the equation zero set under the regular reduction hypotheses. It does not guarantee the particular displayed factorization without regular defining equations and further choices. | Treat a nonzero scalar multiplier or a full-column-rank matrix factorization as an explicit sufficient certificate. |
| Major | Step 11: the displayed scaling automatically produces a rational equation and then a cubic Abel equation | The equation type depends on the actual reduced ODE. | State the general differential-invariant reduction first; derive the cubic Abel form only for the specified printed scalar SVE model. |
| Moderate | Steps 1–2: arbitrary PDEs form an algebraic hypersurface; all jet coordinates are independent affine coordinates | A smooth PDE system is generally neither algebraic nor a hypersurface. Higher jet bundles are not globally affine spaces in the asserted sense. | Use a regular equation submanifold and independent local jet coordinates before equation constraints are imposed. |
| Moderate | Step 6: a vertical orbit cannot be projected to the base; all boundary data must be invariant to obtain a restricted invariant PDE solution | A vertical orbit projects to a point. Symmetry of a fixed boundary-value problem is stronger than compatibility of one invariant PDE solution with prescribed traces. | Separate projection rank, symmetry of the complete problem, and satisfaction of data by a particular solution. |
| Moderate | Step 10: every leading-coefficient zero is a separate solution branch | A zero can occur at an isolated crossing; an entire solution lying in the zero set requires additional consistency conditions. | Preserve the undivided equation and analyze both constrained branches and possible crossings. |
| Moderate | Step 12: independent derivative channels are prohibited; \(W^{4,\infty}\) regularity is necessary for third-derivative approximation | Mixed first-order formulations are legitimate. Small sampled compatibility residuals alone do not control higher derivatives. Particular quantitative approximation hypotheses are not universal necessity statements. | State the derivative compatibility requirement and the exact norm needed for each claimed conclusion. |
| Moderate | The flow parameter and model parameters are not explicitly separated | Moving along a one-parameter group orbit does not normally change the dimension of the fixed equation's symmetry algebra. | Distinguish the flow parameter \(\epsilon\), equation parameters \(\lambda\), data parameters, and learned parameters \(\theta\). |

These repairs do not establish a new maximal classification or a new physical model by themselves. The exact identities derived below are distinguished from classifications reported in the current dissertation and from proposed numerical or machine-learning procedures.

## Reviewed translation

This account integrates the reduction and reconstruction workflow around local group actions on point spaces and jet spaces. Each step explains both its operation and its mathematical purpose. The research focus is adaptive algorithm design, function iteration, and symmetry analysis: determine a valid reduction, choose an appropriate profile solver, and reconstruct fields with a traceable error analysis.

The local geometric framework follows Olver [1] and Oliveri [2]. The scalar comparison model is the equation being replicated from the SVE paper [3].

### Overview: the geometric sequence

On a regular local chart, the reduction mechanism is represented by

\[
\boxed{\mathfrak g_\Delta=\ker\mathscr D_\Delta\supset\mathfrak h
\ \xrightarrow{\text{local flows}}\ H
\ \curvearrowright\ (\mathcal E_\Delta\cap\mathcal I_H^n)
\ \xrightarrow{\pi_H^{(n)}}\ \overline{\mathcal E}_{\Delta,H}
\subset\mathcal J^n_{p-r}(M/H),\qquad
\operatorname{Sol}^{\mathrm{loc,adm}}_H(\Delta)
\ \underset{\Gamma_F\mapsto\pi_H^{-1}(\Gamma_F)}{\overset{\Gamma_w\mapsto\Gamma_w/H}{\rightleftarrows}}\
\operatorname{Sol}^{\mathrm{loc,adm}}(\overline{\mathcal E}_{\Delta,H}).}
\]

Here \(\mathcal J^n_d(N)\) denotes the extended space of \(n\)-jets of \(d\)-dimensional submanifolds of \(N\). In a transverse graph chart it can be represented by the usual jets of functions. The superscript “loc,adm” restricts the correspondence to local solution germs satisfying the chart, graph, and domain conditions. The diagram is a sequence of constructions, not an exact sequence of groups or vector spaces.

The group \(H\) is generated locally by the flows \(G_{\epsilon,X}=\exp(\epsilon X)\) for \(X\in\mathfrak h\). This notation does not assert that every group element is one exponential or that the flows exist for every real \(\epsilon\). For the finite-dimensional reduction described here, \(\mathfrak h\) is finite dimensional even if the full symmetry algebra is infinite dimensional.

The integer \(p\) is the number of independent variables, and \(r\) is the constant effective orbit rank on the chosen chart. If \(p-r=1\), the quotient equations have one independent variable. They are a regular ODE system only after their effective order and leading derivative rank have been checked. The quotient need not exist as a global Hausdorff manifold.

#### Basic geometric vocabulary

Let \(B\subset\mathbb R^p\) be the open independent-variable domain and let \(M\) be an open subset of \(B\times\mathbb R^{N_u}\) with point coordinates \((x,u)\). The local bundle projection is

\[
\pi_0:M\to B,\qquad\pi_0(x,u)=x.
\]

The number of dependent fields is denoted by \(N_u\) to avoid confusing it with the material slope \(q=\phi_s\) used in the scalar SVE examples.

A point coordinate \(u\) is distinct from a function \(u=w(x)\). The graph of that function is the \(p\)-dimensional submanifold

\[
\Gamma_w=\{(x,w(x)):x\in B\}\subset M.
\]

A point transformation \(\Phi(x,u)=(\widetilde x,\widetilde u)\) first moves this graph. It defines a transformed function only where

\[
\det\left[\frac{\partial\widetilde x^i}{\partial x^j}
+\sum_{\alpha=1}^{N_u}\frac{\partial\widetilde x^i}{\partial u^\alpha}w^\alpha_{x^j}\right]\ne0.
\]

This is the graph Jacobian. It explains why a general point transformation is not described merely by composing two functions. A transformation is projectable when \(\widetilde x\) depends only on \(x\); then it induces a transformation on \(B\).

### Stage 1. Select the representation and construct the equation manifold

Before introducing generators, specify the physical model, its constitutive laws, parameter ranges, domain, and data. Represent the differential equations as a subset of an appropriate jet space.

#### Step 1. Select the equation representation and verify local equivalence

**Operation.** Record the equation and its nondimensionalization before changing variables. A concrete source-free Eulerian Saint-Venant–Exner system used in this document is

\[
\begin{aligned}
\Delta_1^{\mathrm c}&=h_t+(hu)_x=0,\\
\Delta_2^{\mathrm c}&=(hu)_t+\left(hu^2+\frac g2h^2\right)_x+ghb_x=0,\\
\Delta_3&=b_t+(\kappa u^m)_x=0.
\end{aligned}\tag{T.1}
\]

All variables in the worked examples are dimensionless. The chart is \(h>0\), \(u>0\), with fixed \(g,\kappa>0\), \(m\ge1\), and \(\beta=m\kappa\). Any porosity coefficient is absorbed into the declared \(\kappa\). Additional sources, signed-velocity transport, dry states, or other closures require a separate model record. On \(h>0\), subtracting \(u\Delta_1^{\mathrm c}\) from \(\Delta_2^{\mathrm c}\) gives

\[
\Delta_2^{\mathrm c}-u\Delta_1^{\mathrm c}
=h\bigl(u_t+uu_x+gh_x+gb_x\bigr).
\]

Thus the primitive momentum residual is \(\Delta_2^{\mathrm p}=u_t+uu_x+gh_x+gb_x\).

To introduce a material label, use the mass conservation law to define

\[
\omega_s=h\,dx-hu\,dt,\qquad
d\omega_s=\bigl[h_t+(hu)_x\bigr]dt\wedge dx=0.
\]

On a simply connected local neighborhood there is a potential \(s\) with \(ds=\omega_s\). Since \(s_x=h>0\), the map \((t,x)\mapsto(t,s)\) is locally invertible. Write its inverse as \(x=\phi(t,s)\). Differentiate \(s(t,\phi(t,s))=s\) in each independent variable:

\[
s_x\phi_s=1,\qquad s_t+s_x\phi_t=0,
\qquad q:=\phi_s=\frac1h>0,\qquad v:=\phi_t=u>0.
\]

For an Eulerian field \(f\), define \(f^{\mathrm L}(t,s)=f(t,\phi(t,s))\). The chain rule gives

\[
f_t^{\mathrm L}=f_t+v f_x,\qquad f_s^{\mathrm L}=q f_x,
\qquad f_x=\frac1q f_s^{\mathrm L},\qquad
f_t=f_t^{\mathrm L}-\frac vq f_s^{\mathrm L}.
\]

Define the two scalar differential expressions

\[
A=q\phi_{tt}-\frac{g\phi_{ss}}{q^2},\qquad
J=\frac{\beta v^{m-1}\phi_{ts}}q.
\]

The momentum equation and transformed Exner equation imply

\[
b_s^{\mathrm L}=-\frac Ag,\qquad
b_t^{\mathrm L}-\frac vq b_s^{\mathrm L}+J=0,
\qquad b_t^{\mathrm L}=-\frac{vA}{gq}-J.
\]

Equality of the mixed derivatives of \(b^{\mathrm L}\) therefore requires

\[
D_tA-D_s(vA/q)-gD_sJ=0.\tag{T.2}
\]

For clarity, retain three separate model identifiers:

\[
E:\text{ the Eulerian system (T.1)},\qquad
P:\ \mathscr E_P=D_tA-gD_sJ=0,\qquad
M:\ \mathscr E_M=D_tA-D_s(vA/q)-gD_sJ=0.
\]

The model \(P\) is the printed scalar comparison equation in the replication. The compatibility equation derived here from \(E\) is \(M\). Their difference is an exact algebraic fact for the declared Eulerian equations, not a numerical observation. A solution of \(P\) is not automatically a solution of \(M\) or of \(E\).

Conversely, an \(M\)-solution gives the bed one-form

\[
\omega_M=\left(-\frac{vA}{gq}-J\right)dt-\frac Ag\,ds.
\]

Indeed,

\[
d\omega_M=
\left[-\frac1gD_tA+\frac1gD_s(vA/q)+D_sJ\right]dt\wedge ds
=-\frac{\mathscr E_M}{g}\,dt\wedge ds.
\]

On a simply connected regular neighborhood, integrating this closed form reconstructs \(b^{\mathrm L}\) up to one additive constant. The inverse coordinate map then reconstructs \(h=1/q\) and \(u=v\). On a nonsimply-connected domain, vanishing periods are an additional requirement.

**Purpose.** This calculation determines which model is actually being reduced. The mass potential depends on the solution, so the material conversion is not an ordinary point transformation on the original five-dimensional point space \((t,x,h,u,b)\). Consequently, the Eulerian and scalar point-symmetry algebras cannot be identified without a separate argument. The advective correction must also be distinguished explicitly from a printed literature formula [3].

#### Step 2. Construct the jet space and eliminate principal jets

**Operation.** In a graph chart, let \(u_J^\alpha\) denote a derivative coordinate with multi-index \(J=(j_1,\ldots,j_p)\), \(|J|=j_1+\cdots+j_p\). Mixed partial derivatives are identified. Derivatives of exact order \(k\) contribute

\[
N_u\binom{p+k-1}{k}
\]

coordinates. Including field values gives

\[
\dim J^n(\pi_0)=p+N_u\binom{p+n}{n}.
\]

These are independent local coordinates in the ambient jet chart; they need not remain independent on the equation manifold. A smooth order-\(n\) system defines

\[
\mathcal E_\Delta=\{(x,u^{(n)}):\Delta_\nu(x,u^{(n)})=0\text{ for every }\nu\}
\subset J^n(\pi_0).
\]

On a chart where the relevant Jacobian has full rank, the implicit function theorem permits a principal-jet normal form

\[
u_{\mathrm{principal}}=\mathcal G(x,u,u_{\mathrm{parametric}}).
\]

For example, a first-order evolution system solves for \(u_t\), while either scalar model above can solve for \(\phi_{ttt}\) where its coefficient \(q\) is nonzero. For an overdetermined system, include the necessary differential consequences and compatibility conditions before declaring remaining coordinates free.

**Purpose.** The prolongation test is an identity on \(\mathcal E_\Delta\). Principal-jet elimination evaluates the prolonged residual on that manifold. The resulting tangency condition is then tested there. A general equation manifold is a smooth submanifold on its regular locus; it is not automatically algebraic or a hypersurface. No metric or orthogonality is implied by choosing independent jet coordinates.

### Stage 2. Compute \(\mathfrak g_\Delta=\ker\mathscr D_\Delta\)

The aim is to find point vector fields whose prolonged local flows preserve the equation manifold. This produces linear differential determining equations for the generator coefficients, even when the original PDE is nonlinear.

#### Step 3. Introduce the unrestricted point generator and derive prolongation

**Operation.** Begin with the general point vector field

\[
X=\sum_{i=1}^p\xi^i(x,u)\partial_{x^i}
+\sum_{\alpha=1}^{N_u}\eta^\alpha(x,u)\partial_{u^\alpha}.
\]

Its local flow is defined by

\[
\frac{d\widetilde x^i}{d\epsilon}=\xi^i(\widetilde x,\widetilde u),\qquad
\frac{d\widetilde u^\alpha}{d\epsilon}=\eta^\alpha(\widetilde x,\widetilde u),\qquad
(\widetilde x,\widetilde u)|_{\epsilon=0}=(x,u).
\]

Neither projectability nor polynomial dependence of \(\xi,\eta\) is assumed at this stage. Define the total derivatives

\[
D_i=\partial_{x^i}+\sum_{\alpha,J}u^\alpha_{J+e_i}\partial_{u_J^\alpha},
\]

where \(e_i\) is the multi-index with one in position \(i\). On finite jets, apply this formula at the order needed for the expression being differentiated.

The transformed derivative must satisfy the contact relation

\[
D_i\widetilde u^\alpha=\sum_j\widetilde u_j^\alpha D_i\widetilde x^j.
\]

Write \(\widetilde u^\alpha=u^\alpha+\epsilon\eta^\alpha+O(\epsilon^2)\), \(\widetilde x^j=x^j+\epsilon\xi^j+O(\epsilon^2)\), and \(\widetilde u_j^\alpha=u_j^\alpha+\epsilon\eta_j^\alpha+O(\epsilon^2)\). Comparing first-order terms gives

\[
u_i^\alpha+\epsilon D_i\eta^\alpha
=u_i^\alpha+\epsilon\left(\eta_i^\alpha+\sum_j u_j^\alpha D_i\xi^j\right)+O(\epsilon^2),
\]

and hence

\[
\eta_i^\alpha=D_i\eta^\alpha-\sum_j u_j^\alpha D_i\xi^j,\qquad
\eta_{J+e_i}^\alpha=D_i\eta_J^\alpha-\sum_j u_{J+e_j}^\alpha D_i\xi^j.
\]

With repeated indices summed, define the characteristic

\[
Q^\alpha=\eta^\alpha-\xi^i u_i^\alpha.
\]

The recurrence becomes

\[
\eta_J^\alpha=D_JQ^\alpha+\xi^i u_{J+e_i}^\alpha,\qquad
\operatorname{pr}^{(n)}X
=X+\sum_{\alpha=1}^{N_u}\sum_{1\le|J|\le n}\eta_J^\alpha\partial_{u_J^\alpha}.
\]

**Purpose.** A PDE contains derivatives, so invariance of point coordinates alone is insufficient. Prolongation is the action on derivatives forced by the chain rule [1, Theorem 2.36, pp. 113–115].

The apparent order-\((n+1)\) term in \(D_JQ^\alpha\) is \(-\xi^i u_{J+e_i}^\alpha\). It cancels the displayed positive term. Thus the prolonged point field is defined on \(J^n(\pi_0)\). Its coefficients are linear in the unknown functions \(\xi,\eta\) and their derivatives and polynomial in derivative coordinates, with smooth point-coordinate coefficients. This last statement concerns prolongation itself; subsequent substitution of a nonlinear PDE normal form need not preserve polynomial dependence on free jets.

#### Step 4. Apply the tangency criterion and solve the determining equations

**Operation.** Define the linear determining operator

\[
\mathscr D_\Delta X
:=\left.\operatorname{pr}^{(n)}X(\Delta)\right|_{\mathcal E_\Delta}.
\]

Perform the operations in this order:

1. Compute the full prolonged residual. Do not impose \(Q=0\): that would restrict individual graphs before computing the classical symmetry algebra.
2. Substitute the principal-jet relations, including required differential consequences.
3. Establish the functional dependence on the remaining free jets. If it is polynomial, collect its monomials. If it is rational, clear denominators only on a declared nonzero chart. For general smooth dependence, prove the required functional independence rather than asserting a polynomial expansion.
4. Set independent coefficients equal to zero and solve the resulting linear differential equations for \(\xi,\eta\), retaining all parameter branches.

For a first-order quasilinear system with field vector \(w\),

\[
\Delta=w_t+\mathbf A(t,x,w)w_x-f(t,x,w)=0,
\qquad r=w_x,\qquad w_t=f-\mathbf A r,
\]

the substituted first prolongation has a constant part, a linear part in \(r\), and a quadratic part:

\[
\left.\operatorname{pr}^{(1)}X\Delta\right|_{\mathcal E_\Delta}
=c+\mathbf Lr+\mathcal N(r).
\]

Each coefficient is linear in the generator and its coefficient derivatives. The quadratic dependence is on free field derivatives, not on the unknown generator coefficients.

As an explicit small example, take \(u_t+a(u)u_x=0\), write \(r=u_x\), and use \(X=\tau\partial_t+\xi\partial_x+\eta\partial_u\). Substitution of \(u_t=-ar\) gives

\[
\begin{aligned}
\eta^t={}&\eta_t-a\eta_u r+ar\tau_t-a^2\tau_u r^2-r\xi_t+a\xi_u r^2,\\
\eta^x={}&\eta_x+\eta_u r+ar\tau_x+a\tau_u r^2-r\xi_x-\xi_u r^2,\\
\operatorname{pr}^{(1)}X\Delta\big|_{\mathcal E_\Delta}
={}&\eta_t+a\eta_x
+\bigl(a\tau_t-\xi_t+a^2\tau_x-a\xi_x+a'(u)\eta\bigr)r.
\end{aligned}
\]

The two quadratic contributions cancel. Setting the constant and linear coefficients equal to zero gives the determining equations for this example. In particular, this scalar calculation does not justify assuming projectability. For the positive three-field SVE system, the separate matrix calculation can force projectability through its quadratic coefficients and distinct characteristic speeds; that conclusion is model dependent.

**Purpose and status.** For a regular defining system, the infinitesimal condition is tangency of \(\operatorname{pr}^{(n)}X\) to \(\mathcal E_\Delta\), and tangency implies preservation by the local prolonged flow. To infer necessity from a definition in terms of mapping actual solutions to actual solutions, the equation must also have sufficient local solvability: the jets being tested must be realizable by local solutions [1, Theorems 2.31 and 2.71]. Analytic noncharacteristic normal forms provide one route through Theorem 2.73; they are not automatic for every PDE.

Polynomial coefficient splitting is justified because a polynomial that vanishes on an open set of independent free jets has every coefficient equal to zero. The arithmetic of multi-indices and product-rule coefficients is combinatorial, but the determining equations are differential equations over real or complex function spaces. The method is not integer linear-combination enumeration.

If a determining equation contains \((3-m)\omega_u=0\), preserve the two cells \(m\ne3\) and \(m=3\) before dividing. Otherwise an exceptional symmetry can be discarded. A verified candidate proves admission, whereas a complete classification additionally requires exhaustion of the unrestricted determining system.

### Stage 3. Select a subgroup and identify invariant graphs

After determining the admitted algebra, choose a subgroup suited to the desired reduction. One nonzero verified generator already defines a one-dimensional local subgroup; an optimal-system classification is needed only for a coverage claim concerning inequivalent subgroup reductions.

#### Step 5. Select a closed subalgebra and classify it under the adjoint action

**Operation.** Choose a finite-dimensional subalgebra

\[
\mathfrak h=\operatorname{span}_{\mathbb R}\{X_1,\ldots,X_s\}
\subset\mathfrak g_\Delta,\qquad
[X_a,X_b]=\sum_{c=1}^s c_{ab}^{\ c}X_c.
\]

The constants \(c_{ab}^{\ c}\) express bracket closure. Its pointwise orbit distribution is

\[
\mathcal V_z=\operatorname{span}\{X_1(z),\ldots,X_s(z)\}\subset T_zM.
\]

Restrict to a chart where \(\dim\mathcal V_z=r\) is constant. In general, \(r\le s\), with the difference attributable to isotropy. Frobenius' theorem applies to this constant-rank involutive distribution and gives local orbit leaves. It does not require every involutive distribution to arise from a finite-dimensional Lie algebra with constant structure coefficients.

For systematic classification, use the explicitly stated pushforward convention

\[
\operatorname{Ad}_{G_\epsilon}Y:=(G_\epsilon)_*Y
=Y-\epsilon[X,Y]+\frac{\epsilon^2}{2}[X,[X,Y]]-\cdots,
\quad G_\epsilon=\exp(\epsilon X).
\]

This is the convention used for the associated transformation-group calculation in Olver. An inverse conjugation convention changes the sign; a bracket or adjoint table must state which convention it uses. The series can be understood locally through the differential equation for the pushforward, and not as an unqualified global convergence assertion.

**Purpose.** An optimal system selects representatives of conjugacy classes of subalgebras [1, Definition 3.11, p. 206]. For one-dimensional subalgebras, the objects being classified are lines \(\mathbb RX\); multiplying \(X\) by a nonzero real number preserves the line. For higher-dimensional subalgebras, the action is on subspaces of the corresponding dimension.

An adjoint orbit is an orbit in the space of algebra elements or subalgebras. A point orbit \(H\cdot z\) is an orbit in \(M\). These are different constructions. Fixed boundary data or restricted charts can further reduce the conjugacies relevant to a particular physical problem. Arbitrary-function symmetry families require bracket calculations and a declared functional domain; they are not automatically an ordinary finite-dimensional Lie group.

#### Step 6. Check orbit rank, graph transversality, and data compatibility

**Operation.** Write

\[
X_a=\xi_a^i\partial_{x^i}+\eta_a^\alpha\partial_{u^\alpha}.
\]

At a point, compute

\[
r_{\mathrm{tot}}=\operatorname{rank}[\xi_a^i,\eta_a^\alpha],\qquad
r_{\mathrm{base}}=\operatorname{rank}[\xi_a^i].
\]

The standard regular graph reduction uses an open chart on which

\[
r_{\mathrm{tot}}=r_{\mathrm{base}}=r\le p.
\]

Equivalently, the orbit tangent space has zero intersection with the vertical tangent space \(\ker d\pi_0\). For each generator, impose the invariant-surface condition only now:

\[
Q_a^\alpha=\eta_a^\alpha-\xi_a^i u_i^\alpha=0.
\]

For \(n\ge1\), its differentiated jet constraints are

\[
\mathcal I_H^n=
\{D_JQ_a^\alpha=0:\ |J|\le n-1,\ a=1,\ldots,s,\ \alpha=1,\ldots,N_u\}.
\]

Redundancies among these equations are possible. Their regular locus is the part used in the displayed quotient construction [1, Proposition 3.37 and Theorem 3.38, pp. 233–235].

If the complete problem includes a boundary \(\rho(x)=0\) and a trace condition \(C(x,u^{(k)})=0\), symmetry of that fixed problem requires boundary tangency and the corresponding prolonged data tangency:

\[
X_a\rho\big|_{\rho=0}=0,\qquad
\operatorname{pr}^{(k)}X_a C\big|_{\mathcal B}=0,
\]

where \(\mathcal B\) includes the boundary, data, and any required equation compatibility. Transform normal derivatives and fluxes as part of the data. A family of moving boundaries or parameterized data may instead admit an equivalence transformation between different problems.

**Purpose.** A PDE symmetry usually takes one solution graph to another. Reduction searches for graphs that the selected subgroup preserves as sets. On \(\Gamma_w\),

\[
X_a\bigl(u^\alpha-w^\alpha(x)\bigr)
=\eta_a^\alpha-\xi_a^iw_i^\alpha=Q_a^\alpha.
\]

Thus \(Q=0\) says that the orbit directions are tangent to one graph. Uniqueness of the local group-flow ODE then keeps those local orbits within the graph.

If \(r_{\mathrm{base}}<r_{\mathrm{tot}}\), the orbit has a nonzero vertical tangent direction that a function graph cannot contain. For example, \(Z=\partial_u\) has \(Q_Z=1\), so it fixes no graph \(u=w(x)\). Its orbit does project to the base, but that projection is a point. Rank-changing loci may permit other restricted constructions and must be analyzed separately.

Preservation of the entire fixed boundary-value problem is stronger than satisfaction of its data by a particular invariant PDE solution. An invariant PDE graph can be restricted to a noninvariant domain and satisfy its prescribed traces, provided those traces agree with the graph. That fact does not make the fixed problem group invariant.

### Stage 4. Form the orbit quotient, derive an ansatz, and pull back the PDE

The quotient identifies points lying on the same local connected orbit. It removes orbit directions; it does not identify arbitrary points with the same physical base coordinate.

#### Step 7. Integrate the flow and construct the quotient chart

**Operation.** For a projectable subgroup satisfying the regular rank conditions, construct coordinates

\[
(y,z,v)=(y^1,\ldots,y^r,z^1,\ldots,z^{p-r},v^1,\ldots,v^{N_u})
\]

such that \((y,z)\) are coordinates on the base, \(z\) and \(v\) are invariant along the orbit distribution, and the full transformation is locally invertible. Record

\[
(x,u)=\Psi(y,z,v),\qquad
\det\frac{\partial(y,z)}{\partial x}\ne0,\qquad
\det\frac{\partial v}{\partial u}\ne0.
\]

For a single nonvanishing generator, an orbit parameter can satisfy \(Xy=1\). With several generators, the correct statement is

\[
\mathcal V=\operatorname{span}\{\partial_{y^1},\ldots,\partial_{y^r}\},\qquad
X_a=\sum_{b=1}^r A_a^{\ b}(y,z,v)\partial_{y^b},\qquad
\operatorname{rank}A=r.
\]

Only under additional conditions, such as independent commuting generators, can the selected fields themselves all be coordinate derivatives. Define the local quotient projection by

\[
\pi_H:(x,u)\mapsto(z,v).
\]

For a nonprojectable action, first construct invariants in the point space or extended jet space. The independent quotient coordinates may mix \(x\) and \(u\). Check the Jacobian along each candidate graph; do not presume a base action or a bundle quotient \(B/H\).

**Purpose and example.** The ordinary base projection \(\pi_0\) retains the projected orbit, an \(r\)-dimensional local immersed submanifold on a transverse chart. The orbit quotient \(\pi_H\) collapses the local orbit to one point. These maps have different fibers.

For the verified cubic scalar generator \(X_5=t\partial_t-2s\partial_s\), solve

\[
\frac{d\widetilde t}{d\epsilon}=\widetilde t,\qquad
\frac{d\widetilde s}{d\epsilon}=-2\widetilde s,\qquad
\frac{d\widetilde\phi}{d\epsilon}=0.
\]

The flow is

\[
G_\epsilon(t,s,\phi)=(e^\epsilon t,e^{-2\epsilon}s,\phi).
\]

On \(t>0\), take \(y=\log t\), \(z=st^2\), \(v=\phi\). Direct differentiation gives

\[
X_5y=1,\qquad X_5z=2st^2-2st^2=0,\qquad X_5v=0.
\]

The base determinant is \(t\ne0\), and the inverse is \(t=e^y\), \(s=ze^{-2y}\), \(\phi=v\). An orbit through \((t_0,s_0,\phi_0)\) has constant \(st^2=s_0t_0^2\) and constant \(\phi=\phi_0\). Its base projection is a curve in \((t,s)\); its orbit-quotient image is the single point \((s_0t_0^2,\phi_0)\).

#### Step 8. Integrate the invariant-graph condition to obtain the ansatz

**Operation.** In the regular projectable quotient chart, tangency to all orbit directions is equivalent to

\[
\partial_{y^a}v^\alpha=0,
\qquad a=1,\ldots,r,\quad\alpha=1,\ldots,N_u.
\]

On connected local orbit plaques, integrate these equations:

\[
v^\alpha=F^\alpha(z^1,\ldots,z^{p-r}).
\]

Apply the inverse chart and solve the graph relation to obtain

\[
u=(\mathcal T_HF)(x).
\]

For \(X_5\), the condition is \(-t\phi_t+2s\phi_s=0\), and the result is \(\phi=F(st^2)\).

**Purpose.** The similarity ansatz is a graph on a local quotient, rather than an unexplained substitution. Its quotient graph is

\[
\Gamma_F=\{(z,F(z))\}\subset M/H.
\]

The inverse image \(\pi_H^{-1}(\Gamma_F)\), restricted to the checked chart, is swept out by the group orbits and becomes the original invariant graph \(\Gamma_w\). For instance, if \(h=x^2H(t)\) is generated by a spatial scaling, \(h\) varies along an orbit; the invariant quotient coordinate is \(h/x^2\). A quotient coordinate can be invariant even when the original dependent variable is not.

#### Step 9. Pull back the derivatives and establish the reduced equations

**Operation.** Differentiate the complete ansatz through every order used by the original PDE. Substitute the resulting jets into all original residuals. Define the reduced equation by descent of the invariant equation zero set, as in [1, Theorem 3.36, p. 232].

A useful explicit sufficient certificate is

\[
\Delta[\mathcal T_HF](y,z)=
\mathbf M(y,z,F^{(\le n)})\,\mathcal R(z,F,DF,\ldots,D^nF).
\]

If the matrix has \(N_R\) columns, prove \(\operatorname{rank}\mathbf M=N_R\) throughout the declared chart. For a square matrix this is \(\det\mathbf M\ne0\); for a scalar it is a nonzero multiplier. Then

\[
\Delta[\mathcal T_HF]=0\quad\Longleftrightarrow\quad\mathcal R=0.
\]

Keep every row of the original residual vector. An empty residual list or an unsupported simplification is not a successful certificate.

**Purpose.** Under the regular reduction hypotheses, moving along an orbit preserves the equation zero set. The quotient equation can therefore be described in variables \((z,F^{(\le n)})\). Its displayed defining residuals can still require recombination, normalization, or a different local presentation; an invertible multiplier for the residuals first written down is not automatic.

Do not set an orbit coordinate to a convenient constant before taking all required derivatives. For example, if \(\phi=F(z)\), \(z=st^2\), then

\[
\phi_t=\frac{2z}{t}F',\qquad
\phi_{tt}=\frac{2zF'+4z^2F''}{t^2}.
\]

The second formula includes differentiation of both \(2z/t\) and \(F'(z)\). Setting \(t=1\) before differentiating would lose part of this calculation. A cross-section such as \(t=1\) may be used after the jet pullback and the residual equivalence have been established.

### Stage 5. Analyze and reduce the differential order of the quotient ODE

The PDE quotient reduces the number of independent variables from \(p\) to \(p-r\). It does not, by itself, guarantee a reduction in differential order. The effective order may remain \(n\), or it may drop through cancellation or constraints. Further ODE order reduction requires a justified first integral, an ODE symmetry, or another valid structure.

#### Step 10. Check the leading derivative and preserve singular loci

**Operation.** If a scalar residual is affine in the highest derivative, retain its undivided form

\[
\mathcal R=L(z,F,\ldots,F^{(n-1)})F^{(n)}
+\mathcal P(z,F,\ldots,F^{(n-1)})=0.
\]

Only on \(L\ne0\) write \(F^{(n)}=-\mathcal P/L\). On \(L=0\), the original equation also requires \(\mathcal P=0\). A solution constrained to \(L=0\) must satisfy that constraint and its differential consistency conditions. A solution that reaches \(L=0\) at an isolated point requires a separate crossing or continuation analysis.

For a general implicit system, replace this scalar division test by the rank test for the Jacobian of the residuals with respect to the selected highest derivatives. Multiple normal-form charts or a differential-algebraic formulation may be necessary.

**Purpose.** Loss of an explicit normal form does not prove nonexistence of an underlying solution. It is also distinct from a singular orbit, a parameter-dependent symmetry enhancement, or a physical shock. A shock requires an appropriate weak formulation and jump conditions; it cannot be diagnosed from a zero denominator alone.

#### Step 11. Reduce ODE order using first integrals or differential invariants

**Route A: total derivatives and first integrals.** A function \(I(z,F,\ldots,F^{(n-1)})\) is a first integral if it is constant along the relevant ODE solutions. An identity

\[
\Lambda\mathcal R=D_zI
\]

with a nonzero integrating factor \(\Lambda\) gives the equivalent lower-order equation \(I=I_0\) on that chart. A particular example is

\[
\mathcal R=(LF'')'=L F'''+(D_zL)F''=0,
\qquad LF''=I_0.
\]

Another is

\[
\mathcal B(P)P''+\mathcal B'(P)(P')^2
=\frac{d}{dz}\bigl[\mathcal B(P)P'\bigr]=0.
\]

The constant \(I_0\) is evaluated from the same admissible initial jet used for the original equation. Do not assign it independently when comparing two formulations.

**Route B: ODE symmetries and differential invariants.** If an admitted PDE symmetry \(Y\) normalizes the reduction algebra,

\[
[Y,\mathfrak h]\subset\mathfrak h,
\]

its local flow can descend to the quotient. Check that the induced field is nonzero and acts on the reduced equation. Reduced equations can also possess additional symmetries that do not arise in this way. Write a scalar induced field as

\[
Z=\zeta(z,F)\partial_z+\psi(z,F)\partial_F.
\]

For order reduction of the general ODE solution family, use invariants of its prolonged action rather than imposing a fixed-graph condition \(Q_Z=0\) [2, Sections 5.4.1–5.4.2]. Imposing that condition would instead search for a special invariant ODE solution, if any.

If the equation does not explicitly contain \(F\), the admitted translation \(\partial_F\) suggests \(\mu=F'\). A third-order equation becomes a second-order equation for \(\mu(z)\), and the additive constant in \(F\) is restored by integration. The contradictory condition \(Q_{\partial_F}=1=0\) is irrelevant to this order-reduction procedure.

For the second-order equation \(\mu''=f(z,\mu,\mu')\), suppose that the admitted scaling is

\[
Z=3z\partial_z-2\mu\partial_\mu.
\]

On \(z>0\), the finite scaling weights are \(3\) for \(z\), \(-2\) for \(\mu\), and \(-5\) for \(\mu'\). Hence zero- and first-order invariants are

\[
\Sigma=z^{2/3}\mu,\qquad M=z^{5/3}\mu'.
\]

Differentiate both:

\[
\begin{aligned}
\frac{d\Sigma}{dz}
&=\frac23z^{-1/3}\mu+z^{2/3}\mu'
=z^{-1}\left(M+\frac23\Sigma\right),\\
\frac{dM}{dz}
&=\frac53z^{2/3}\mu'+z^{5/3}\mu''
=z^{-1}\left(\frac53M+z^{8/3}\mu''\right).
\end{aligned}
\]

The symmetry implies that \(z^{8/3}f\), expressed in these coordinates, is independent of the orbit coordinate; denote it by \(\mathcal F(\Sigma,M)\). On

\[
W:=M+\frac23\Sigma\ne0,
\]

the chain rule gives

\[
\frac{dM}{d\Sigma}
=\frac{\frac53M+\mathcal F(\Sigma,M)}{M+\frac23\Sigma}.\tag{T.3}
\]

This is not necessarily rational. A reciprocal substitution \(N=W^{-1}\) does not automatically make it a cubic Abel equation. The cubic SVE calculation in Appendix B supplies the additional equation-specific algebra.

**Purpose.** In ODE order reduction, symmetry identifies a family of solution curves related by the group action; differential invariants describe that family with one fewer differential order and a reconstruction equation. This differs from eliminating an independent PDE variable by selecting fixed solution graphs.

If \(W=0\) identically, then \(\Sigma\) is constant and

\[
\mu=\Sigma_0z^{-2/3}.
\]

This is a candidate profile to substitute into the original undivided equation. It is not automatically a solution for every \(\Sigma_0\). If \(W\) vanishes only at an isolated point, change the independent-variable chart rather than discarding the solution.

### Stage 6. Analyze local solutions, control approximation error, and reconstruct fields

When the reduced ODE has no available closed form, use a convergent local series, numerical integration, or a justified function approximation. A general cubic Abel equation is not automatically integrable in elementary functions. An exact quadrature, a formal series, a convergent analytic germ, and a numerical approximation have different mathematical statuses.

#### Step 12. Establish a regular tube, compute series, and quantify defects

**Local existence and uniqueness.** Write a regular ODE as \(Y'=G(z,Y)\). Suppose \(G\) is continuous and uniformly Lipschitz in \(Y\), with constant \(L\), on a neighborhood of the compact convex tube

\[
T=[z_0,z_0+b]\times\overline{B_R(Y_0)},\qquad
\|G\|\le M_G.
\]

On continuous paths starting at \(Y_0\), define the integral operator

\[
(\mathcal PY)(z)=Y_0+\int_{z_0}^zG(r,Y(r))\,dr.
\]

Its range stays in the tube if \(bM_G\le R\). For two such paths,

\[
\|\mathcal PY_1-\mathcal PY_2\|_\infty
\le bL\|Y_1-Y_2\|_\infty.
\]

Thus \(bL<1\) yields a contraction and a unique local \(C^1\) solution. Analytic \(G\) yields a local analytic germ by the analytic ODE theorem, a special case of the Cauchy–Kovalevskaya framework [1, Theorem 2.73]. This statement does not supply a global interval or a computable convergence radius by itself.

For \(Y=\sum_{j=0}^{\infty}a_jr^j\), \(r=z-z_0\), the recurrence is

\[
a_0=Y_0,\qquad
a_{j+1}=\frac1{j+1}[r^j]\,
G\left(z_0+r,\sum_{\ell=0}^{j}a_\ell r^\ell\right).
\]

Here \([r^j]\) means coefficient extraction. Without analyticity or a separate convergence proof, a computed formal recurrence remains formal. For a third-order normal form \(F'''=G(z,F,F',F'')\), for example,

\[
F'''(z_0)=G_0,\qquad
F^{(4)}(z_0)=G_z+G_FF'+G_{F'}F''+G_{F''}G
\quad\text{evaluated at }z_0.
\]

**Derivative-compatible approximation.** A possible profile architecture is

\[
\widehat F_\theta(z)=P_K(z)+(z-z_0)^{K+1}N_\theta(z).
\]

The polynomial \(P_K\) contains the prescribed initial derivatives and any additional derivatives derived consistently from the ODE. The remainder factor preserves these derivatives through order \(K\), provided \(N_\theta\) is sufficiently smooth. Use the actual derivatives of this same profile when evaluating a scalar order-\(n\) residual. The basis or activation must support the required classical derivatives.

A mixed first-order state formulation is also valid. For independent channels \((\widehat F,\widehat P,\widehat C)\), define

\[
r_1=\widehat F'-\widehat P,\qquad
r_2=\widehat P'-\widehat C.
\]

Differentiation gives the exact identity

\[
r_1''+r_2'
=(\widehat F'''-\widehat P'')+(\widehat P''-\widehat C')
=\widehat F'''-\widehat C'.
\]

Small values of \(r_1,r_2\) do not bound their derivatives. A first-order defect estimate can control state error, while a claim about the original third-order residual additionally needs derivative compatibility in appropriate norms. The issue is the claimed implication, not a prohibition on every multi-channel architecture.

An approximation theorem, optimizer convergence, small sampled residuals, and a certified continuous defect bound are separate results. Quantitative neural approximation theorems have specific smoothness and architecture hypotheses; \(W^{4,\infty}\) is not a universal necessary condition for third-derivative approximation. For comparison, if \(F\in C^n\) on a compact interval, uniformly approximate \(F^{(n)}\) by a polynomial and integrate \(n\) times using the correct initial derivatives. If the highest-derivative error is at most \(\varepsilon\), the resulting polynomial satisfies

\[
\|\widehat F^{(j)}-F^{(j)}\|_\infty
\le\varepsilon\frac{\ell^{n-j}}{(n-j)!},\qquad 0\le j<n,
\]

where \(\ell\) is the interval length. This constructive existence argument is independent of whether an optimizer finds an analogous neural approximation.

**Conditional defect-to-error estimate.** Let

\[
d(z)=\widehat Y'(z)-G(z,\widehat Y(z)),\qquad
e(z)=\widehat Y(z)-Y(z).
\]

Assume both trajectories remain in the same declared Lipschitz tube. Subtract the exact and approximate equations and integrate:

\[
e(z)=e(z_0)+\int_{z_0}^z\bigl[G(r,\widehat Y(r))-G(r,Y(r))+d(r)\bigr]dr.
\]

Consequently,

\[
\|e(z)\|\le\|e(z_0)\|+
\int_{z_0}^z\bigl[L\|e(r)\|+\|d(r)\|\bigr]dr,
\]

and Grönwall's inequality gives

\[
\|e(z)\|
\le e^{L(z-z_0)}\|e(z_0)\|
+\int_{z_0}^ze^{L(z-r)}\|d(r)\|\,dr.\tag{T.4}
\]

If \(\|d\|_\infty\le\varepsilon\), the integral is bounded by \(\varepsilon(e^{L(z-z_0)}-1)/L\) for \(L>0\), and by \(\varepsilon(z-z_0)\) for \(L=0\). The estimate is conditional until residence in the tube is proved, for example by a validated enclosure or a bootstrap argument with a strict margin.

**Purpose.** A low loss at finitely many points does not prove the continuous defect envelope needed in (T.4). Normal-form residuals must also be distinguished from undivided physical residuals, especially near a small leading coefficient. This is where rigorous error analysis enters a semi-analytic or learned solver.

#### Step 13. Reconstruct the original fields and track conditioning

**Operation.** Reverse each reduction in its declared chart. In the scaling example, if \(N=(M+2\Sigma/3)^{-1}\), then

\[
\frac{d\log z}{d\Sigma}=N,\qquad
z=z_*\exp\left(\int_{\Sigma_*}^{\Sigma}N(\rho)\,d\rho\right),\qquad
\mu=\Sigma z^{-2/3},\qquad
F=F_*+\int\mu(z)\,dz.
\]

Next apply the inverse quotient chart \(u=\mathcal T_HF\). The notation \(\pi_H^{-1}(\Gamma_F)\) denotes the inverse image of a graph as a set; it is not a single-valued inverse map on quotient points. Orbit parameters supply the remaining coordinates.

For material-to-Eulerian reconstruction, integrate the checked bed one-form and invert \(x=\phi(t,s)\). Require

\[
\phi_s,\widehat\phi_s\ge q_{\min}>0
\]

on a common label interval. Compare physical points lying in the common range of the two maps. If \(\phi(t,s)=\widehat\phi(t,\widehat s)=x\), the mean value theorem gives

\[
q_{\min}|s-\widehat s|
\le|\phi(t,s)-\phi(t,\widehat s)|
=|\widehat\phi(t,\widehat s)-\phi(t,\widehat s)|
\le\|\widehat\phi-\phi\|_\infty.
\]

For a material field with \(\|\partial_sf^{\mathrm L}\|_\infty\le K_f\), insert and subtract \(f^{\mathrm L}(t,\widehat s)\):

\[
\begin{aligned}
|\widehat f^{\mathrm E}(t,x)-f^{\mathrm E}(t,x)|
&\le|\widehat f^{\mathrm L}(t,\widehat s)-f^{\mathrm L}(t,\widehat s)|
+|f^{\mathrm L}(t,\widehat s)-f^{\mathrm L}(t,s)|\\
&\le\|\widehat f^{\mathrm L}-f^{\mathrm L}\|_\infty
+K_fq_{\min}^{-1}\|\widehat\phi-\phi\|_\infty.
\end{aligned}\tag{T.5}
\]

The reciprocal water-depth reconstruction satisfies the separate bound

\[
\left|\frac1{\widehat q}-\frac1q\right|
=\frac{|\widehat q-q|}{q\widehat q}
\le q_{\min}^{-2}|\widehat q-q|.
\]

Finally, substitute the reconstructed fields into every original PDE and every prescribed trace. Check integrated mass and sediment balances with the actual boundary fluxes.

**Purpose.** A profile residual and a physical residual differ by chart-dependent multipliers and coordinate factors. Inverse maps and reciprocals can amplify errors. For an approximate material profile, \(d\widehat\omega_M\) need not vanish, so integrating the bed form along different paths can give different values. On a suitable surface \(S\) between two paths, Stokes' theorem yields

\[
\left|\int_{\gamma_1}\widehat\omega_M-\int_{\gamma_2}\widehat\omega_M\right|
=\left|\int_Sd\widehat\omega_M\right|.
\]

For constant \(g\), the integrand is controlled by \(|\widehat{\mathscr E}_M|/g\) in the declared coordinates. Integrating only one bed derivative does not prove the other evolution equation. Direct verification of the reconstructed fields closes the reduction workflow.

### Quick-reference table

| Stage | Operation | Mathematical purpose | Required guard or distinction |
| --- | --- | --- | --- |
| 1. Representation and jets | Specify the model; choose coordinates; solve for principal jets. | Identify the actual equation manifold and a valid local chart. | Nonzero principal Jacobian; compatibility; exact distinction among \(E,P,M\). |
| 2. Prolongation and determining equations | Compute \(\operatorname{pr}^{(n)}X\); eliminate principal jets; split justified functional identities. | Find the admitted point fields. | No invariant-graph condition yet; preserve exceptional parameter factors. |
| 3. Subgroup and transversality | Check brackets, effective orbit rank, graph rank, and data. | Select a legitimate invariant-solution class. | Algebra dimension differs from orbit rank; fixed-problem symmetry differs from trace compatibility. |
| 4. Quotient and pullback | Construct the quotient chart; derive the ansatz; differentiate and substitute. | Obtain equations in fewer independent variables. | Local graph Jacobian; full residual arity; a valid zero-set descent or full-rank multiplier certificate. |
| 5. ODE structure | Check leading rank; use first integrals or differential invariants. | Analyze or reduce effective differential order. | Preserve leading-coefficient zeros and failed independent-variable charts; do not impose fixed-graph conditions for general order reduction. |
| 6. Analysis and reconstruction | Prove local existence; approximate the profile; invert all transformations. | Obtain a solution or approximation of the declared original problem. | Continuous defect control, tube residence, inverse-map conditioning, complete PDE and data checks. |

The quotient, prolongation, and invariant-surface definitions above are established Lie-theory constructions. The model identifiers, review ledger, and workflow acceptance records are organizational conventions used for this project, not newly proved geometric definitions.

## Appendix A. What describes symmetry dimension across PDE parameters?

### A.1 Separate group parameters, equation parameters, and orbit dimension

Let a smooth parameterized PDE class be

\[
\mathcal E_\lambda=\{\Delta(x,u^{(n)};\lambda)=0\},\qquad
\lambda=(\lambda^1,\ldots,\lambda^k)\in\Lambda\subset\mathbb R^k.
\]

The exponent \(m\) can be one component of \(\lambda\). At each fixed \(\lambda\), define

\[
\mathfrak g_\lambda=\ker\mathscr D_\lambda
=\left\{X:\left.\operatorname{pr}^{(n)}X\Delta_\lambda\right|_{\mathcal E_\lambda}=0\right\},
\qquad
\boxed{d_{\mathrm{sym}}(\lambda):=\dim_{\mathbb R}\mathfrak g_\lambda.}\tag{A.1}
\]

Under the regularity and local-solvability qualifications already stated, this is the dimension function of the local point-symmetry algebra. It can take finite integer values or be infinite. There is no universal formula depending only on the number \(k\) of PDE parameters.

For a nonzero field \(X_\lambda\), the notation

\[
G_{\epsilon;\lambda}=\exp(\epsilon X_\lambda)
\]

means: hold the equation parameter \(\lambda\) fixed and move for flow time \(\epsilon\). Its one-dimensional subgroup has algebra \(\mathbb RX_\lambda\), regardless of how many other symmetries the equation admits. Therefore the full algebra should ordinarily be written \(\mathfrak g_\lambda\), not \(\mathfrak g(\epsilon,m)\). If \(\epsilon\) is intended to perturb the PDE itself, rename that perturbation \(\delta\), put it into \(\lambda\), and reserve \(\epsilon\) for the flow.

The different dimensions are summarized here:

| Quantity | Definition | Dependence |
| --- | --- | --- |
| Full symmetry dimension | \(d_{\mathrm{sym}}(\lambda)=\dim\mathfrak g_\lambda\) | Equation parameters and declared symmetry category |
| Selected subgroup dimension | \(s=\dim\mathfrak h\) | Chosen subalgebra; one for a nonzero single-generator flow |
| Point-orbit dimension | \(r(z;\lambda)=\dim\operatorname{ev}_z(\mathfrak h)\) | Point and parameter chart; \(\operatorname{ev}_z(X)=X(z)\) |
| Base projection rank | \(r_{\mathrm{base}}=\operatorname{rank}[\xi_a^i]\) | Chosen coordinates, point, and subgroup |
| Number of reduced independent variables | \(p-r\) | Effective transverse orbit rank, rather than full algebra dimension |

An infinite-dimensional algebra can still have finite-dimensional point orbits because those orbits lie in the finite-dimensional point space. Its infinite dimension must be described through its arbitrary-function families or other functional structure; a finite basis count is then inadequate.

### A.2 Rank–nullity is available under an explicit finite representation

Suppose a declared rank-\(N\) candidate class has an independent basis \(Y_1(\lambda),\ldots,Y_N(\lambda)\). Let

\[
X=\sum_{j=1}^Nc_jY_j(\lambda),\qquad c_j\in\mathbb R.
\]

If exact prolongation, on-shell elimination, and justified coefficient splitting are equivalent to a finite system

\[
A(\lambda)c=0,
\]

then rank–nullity gives

\[
\boxed{d_V(\lambda)=N-\operatorname{rank}A(\lambda).}\tag{A.2}
\]

This counts admitted fields in the candidate class. It equals \(d_{\mathrm{sym}}\) only if the unrestricted determining system has been proved to have no other solutions. A fixed finite matrix is not automatically available for arbitrary determining PDEs or arbitrary-function symmetry families.

For an analytic matrix on a connected real-analytic parameter cell, put

\[
r_*:=\max_{\lambda}\operatorname{rank}A(\lambda).
\]

For \(r_*>0\), the exceptional set is

\[
\Sigma=\{\lambda:\text{every }r_*\text{-by-}r_*\text{ minor of }A(\lambda)\text{ vanishes}\}.
\]

For \(r_*=0\), set \(\Sigma=\varnothing\). Outside \(\Sigma\), the dimension is \(N-r_*\); inside it, the dimension is larger. The sets

\[
\Sigma_j=\{\lambda:\operatorname{rank}A(\lambda)\le j\}
\]

are defined by vanishing \((j+1)\)-minors, and exact-rank pieces are \(\Sigma_j\setminus\Sigma_{j-1}\), with \(\Sigma_{-1}=\varnothing\). These pieces may require further geometric stratification; they are not all automatically smooth manifolds.

**Proof and qualification.** A minor nonzero at one point remains nonzero near that point. Thus matrix rank is lower semicontinuous and nullity is upper semicontinuous:

\[
d_V(\lambda_0)\ge\limsup_{\lambda\to\lambda_0}d_V(\lambda).
\]

For an analytic matrix, a maximal minor that is not identically zero cannot vanish on an open subset of a connected analytic cell. Consequently the maximal-rank set is open and dense. For a merely smooth matrix, upper semicontinuity still holds, but the dense-generic conclusion need not hold. For example,

\[
A(a)=[f(a)],\qquad
f(a)=\begin{cases}0,&a\le0,\\e^{-1/a^2},&a>0\end{cases}
\]

is smooth, yet its maximal-rank set is not dense in \((-1,1)\). Smooth variation of PDE coefficients alone therefore does not establish a finite analytic rank-stratification theorem for the full symmetry algebra.

### A.3 The exceptional SVE exponents \(m=1\) and \(m=3\)

The current dissertation [D, Section 8.3, Proposition 8.1] records the local smooth point classification of the **printed scalar model \(P\)** on \(q=\phi_s>0\), \(v=\phi_t>0\), for fixed \(g,\kappa>0\) and \(m\ge1\). Its common fields are

\[
X_1=\partial_t,\quad X_2=\partial_s,\quad X_3=\partial_\phi,\quad
X_4=t\partial_t+s\partial_s+\phi\partial_\phi.
\]

The exceptional fields are

\[
X_5=t\partial_t-2s\partial_s\quad(m=3),\qquad
X_6=t\partial_\phi\quad(m=1).
\]

The published source [3] identifies the cubic extension. The endpoint boost at \(m=1\) is a correction recorded in the dissertation, not a result attributed to that source. No claim of historical novelty follows from this local review.

| Parameter stratum | Basis recorded for \(\mathfrak g_m\) | Dimension | Additional action |
| --- | --- | ---: | --- |
| \(m\ge1\), \(m\notin\{1,3\}\) | \(X_1,X_2,X_3,X_4\) | 4 | None beyond the common algebra |
| \(m=1\) | \(X_1,X_2,X_3,X_4,X_6\) | 5 | \(\phi\mapsto\phi+\epsilon t\), a uniform-velocity boost |
| \(m=3\) | \(X_1,X_2,X_3,X_4,X_5\) | 5 | \((t,s)\mapsto(e^\epsilon t,e^{-2\epsilon}s)\) |

Accordingly, within this classification's scope,

\[
\boxed{d_P(m)=4+\mathbf1_{\{1\}}(m)+\mathbf1_{\{3\}}(m).}\tag{A.3}
\]

These are indicator functions, not Dirac distributions. The algebra has an additional direction at each exceptional exponent. It does not have a pole there. Equal dimensions at the two exponents do not imply identical actions or reductions.

The identities verifying these candidates can be checked without accepting a maximality claim. The common scaling gives

\[
\operatorname{pr}^{(3)}X_4\mathscr E_P=-2\mathscr E_P.
\]

For \(X_5\), the weights of \(D_tA\) and \(D_sJ\) are \(-1\) and \(2-m\). Therefore

\[
\operatorname{pr}^{(3)}X_5\mathscr E_P+\mathscr E_P
=(m-3)gD_sJ.
\]

For \(X_6\), only \(v=\phi_t\) changes among the derivative arguments of \(A,J\), and its variation is one. Thus

\[
\operatorname{pr}^{(3)}X_6\mathscr E_P
=-g\beta(m-1)D_s\left(\frac{v^{m-2}\phi_{ts}}q\right).
\]

This vanishes identically at \(m=1\). The boost remains within the positive chart only where \(v+\epsilon>0\).

To see the rank mechanism explicitly, use the six-field candidate class with ordered basis \((X_1,X_2,X_3,X_4,X_6,X_5)\). For \(aX_6+bX_5\), the coefficient of the free jet \(\phi_{tss}\), modulo \(\mathscr E_P\), is

\[
\frac{g\beta v^{m-2}}q\bigl[-a(m-1)+b(m-3)v\bigr].
\]

The prefactor is positive and \(v\) varies independently through an open positive interval. Hence

\[
a(m-1)=0,\qquad b(m-3)=0.
\]

These conditions are also sufficient for the six-field class, by the displayed identities. A representing determining matrix is

\[
A_V(m)=
\begin{pmatrix}
0&0&0&0&m-1&0\\
0&0&0&0&0&m-3
\end{pmatrix}.
\]

It has rank two generically and rank one at each exceptional exponent. The maximal two-by-two minor is \((m-1)(m-3)\). The matrix calculation independently establishes the count in this candidate class; the equality to the full point-algebra dimension uses the unrestricted classification recorded in [D]. It is not a new proof of every necessity step in that classification.

The notation \(\mathfrak g|_{m=a}\) should mean: fix \(m=a\) in the PDE and solve its determining equations. Merely substituting \(m=a\) into a basis obtained after dividing by \(m-a\) loses the exceptional direction. Across a rank jump, the family of kernels is not a fixed-rank vector bundle. On a constant-rank matrix stratum it is a kernel bundle.

For a larger positive parameter class \((m,g,\kappa,\ldots)\), the sets \(m=1\) and \(m=3\) become parameter strata. Allowing \(g=0\), \(\kappa=0\), or a failed jet guard creates additional cases requiring a fresh analysis. Formula (A.3) is not a classification of \(E\), \(M\), their boundary-value problems, or generalized symmetries.

## Appendix B. The equation-specific cubic Abel reduction

This calculation supplies the missing equation behind the example in Step 11. It concerns \(P\) at \(m=3\), with \(t>0\), \(z=st^2>0\), and \(F'(z)>0\). It does not transfer the printed model's profiles to \(E\) without the reconstruction test in Step 1.

### B.1 Obtain the third-order profile equation

The admitted flow and invariant-graph condition give \(\phi=F(z)\), \(z=st^2\). Write, within this appendix,

\[
P_1=F',\qquad C_1=F'',\qquad K_1=F''',\qquad
z_t=2z/t,\qquad z_s=t^2.
\]

The derivatives through order three are

\[
\begin{aligned}
\phi_t&=2zP_1/t,& \phi_s&=t^2P_1,\\
\phi_{tt}&=(2zP_1+4z^2C_1)/t^2,&
\phi_{ts}&=2t(P_1+zC_1),&\phi_{ss}&=t^4C_1,\\
\phi_{ttt}&=(12z^2C_1+8z^3K_1)/t^3,&
\phi_{tts}&=2P_1+10zC_1+4z^2K_1,\\
\phi_{tss}&=t^3(4C_1+2zK_1),&\phi_{sss}&=t^6K_1.
\end{aligned}
\]

Consequently,

\[
A=\mathcal A_5:=2zP_1^2+(4z^2P_1-g/P_1^2)C_1,\qquad
J=t^{-3}\mathcal B_5,\qquad
\mathcal B_5:=8\beta z^2P_1(P_1+zC_1).
\]

Using \(D=d/dz\) along the profile gives

\[
\mathscr E_P[\phi]=t^{-1}\mathcal R_5,\qquad
\mathcal R_5=2zD\mathcal A_5-gD\mathcal B_5.
\]

Expand the two derivatives:

\[
\begin{aligned}
D\mathcal A_5={}&2P_1^2+12zP_1C_1+4z^2C_1^2+4z^2P_1K_1
-gK_1/P_1^2+2gC_1^2/P_1^3,\\
D\mathcal B_5={}&16\beta zP_1^2+40\beta z^2P_1C_1
+8\beta z^3C_1^2+8\beta z^3P_1K_1.
\end{aligned}
\]

Collecting the \(K_1\), \(C_1^2\), \(C_1\), and constant terms, and defining \(\chi=4(g\beta-1)\), yields

\[
\mathcal R_5=-\frac{2z}{P_1^3}\mathcal C_5,
\]

\[
\mathcal C_5=
P_1(\chi z^2P_1^3+g)K_1
+(\chi z^2P_1^3-2g)C_1^2
+(20g\beta-12)zP_1^4C_1+(8g\beta-2)P_1^5.
\]

The displayed multiplier is nonzero on the stated chart. Hence the third-order ODE is \(\mathcal C_5=0\), with no division yet by its leading derivative coefficient.

### B.2 Reduce order using translation and scaling

There is no explicit \(F\) in \(\mathcal C_5\). Set \(\mu=F'\). The resulting second-order equation is

\[
\mu(\chi z^2\mu^3+g)\mu''
+(\chi z^2\mu^3-2g)(\mu')^2
+(20g\beta-12)z\mu^4\mu'
+(8g\beta-2)\mu^5=0.\tag{B.1}
\]

The common field \(X_4\) induces \(3z\partial_z+F\partial_F\) on the \(X_5\) quotient, because \(X_4(st^2)=3st^2\) and \(X_4\phi=\phi\). Passing to \(\mu=F'\) gives the scaling \(3z\partial_z-2\mu\partial_\mu\). Use the invariants derived in Step 11:

\[
\Sigma=z^{2/3}\mu,\qquad M=z^{5/3}\mu',\qquad
D(\Sigma):=g+\chi\Sigma^3,
\]

and define

\[
\mathcal P(\Sigma,M):=
(\chi\Sigma^3-2g)M^2
+(20g\beta-12)\Sigma^4M+(8g\beta-2)\Sigma^5.
\]

Substituting \(\mu=\Sigma z^{-2/3}\) and \(\mu'=Mz^{-5/3}\) into (B.1) gives

\[
z^{-10/3}\left[\Sigma D(\Sigma)z^{8/3}\mu''+\mathcal P(\Sigma,M)\right]=0.
\]

On \(\Sigma>0\), \(D\ne0\), and \(W=M+2\Sigma/3\ne0\), equation (T.3) is therefore

\[
\frac{dM}{d\Sigma}
=\frac{\frac53M-\mathcal P(\Sigma,M)/(\Sigma D)}{M+\frac23\Sigma}.\tag{B.2}
\]

This equation is rational in \(M\). The denominator comes from the change of independent variable and cannot be omitted.

### B.3 Introduce the reciprocal variable and collect every power

Define \(N=W^{-1}\), so that \(M=N^{-1}-2\Sigma/3\). In this subsection a prime denotes \(d/d\Sigma\). Then

\[
\begin{aligned}
N'&=-N^2(M'+2/3)\\
&=-\frac73N^2+\frac{10}{9}\Sigma N^3
+\frac{N^3\mathcal P(\Sigma,N^{-1}-2\Sigma/3)}{\Sigma D}.
\end{aligned}
\]

To expand the polynomial, temporarily set

\[
A_*=\chi\Sigma^3-2g,\qquad b_*=20g\beta-12,\qquad c_*=8g\beta-2.
\]

Thus

\[
\mathcal P(\Sigma,N^{-1}-2\Sigma/3)
=A_*N^{-2}
+\left(-\frac43\Sigma A_*+b_*\Sigma^4\right)N^{-1}
+\frac49\Sigma^2A_*-\frac23b_*\Sigma^5+c_*\Sigma^5.
\]

The coefficient of \(N\) is \(A_*/(\Sigma D)\). The coefficient of \(N^2\) is

\[
-\frac73+\frac{-4A_*/3+b_*\Sigma^3}{D}
=\frac{g+(3b_*-11\chi)\Sigma^3}{3D}
=\frac{g+8(2g\beta+1)\Sigma^3}{3D}.
\]

The coefficient of \(N^3\) is

\[
\begin{aligned}
\frac{10}{9}\Sigma+
\frac{4\Sigma A_*/9-2b_*\Sigma^4/3+c_*\Sigma^4}{D}
&=\frac{\Sigma\{2g+(14\chi-6b_*+9c_*)\Sigma^3\}}{9D}\\
&=\frac{2\Sigma\{g+(4g\beta-1)\Sigma^3\}}{9D}.
\end{aligned}
\]

The resulting cubic Abel equation is

\[
\boxed{
N'=\frac{\chi\Sigma^3-2g}{\Sigma D}N
+\frac{g+8(2g\beta+1)\Sigma^3}{3D}N^2
+\frac{2\Sigma\{g+(4g\beta-1)\Sigma^3\}}{9D}N^3.}\tag{B.3}
\]

This is an exact algebraic reduction in the reciprocal variable \(N\). It does not establish an elementary closed-form solution of a general Abel equation. The formal Abel solution \(N=0\) is outside the image of this reciprocal chart and must not be reconstructed as a finite \(W\).

### B.4 Restore the excluded branch and reconstruct

For a regular nonzero \(N\), use

\[
z=z_*\exp\left(\int N\,d\Sigma\right),\qquad
\frac{dF}{d\Sigma}=\mu\frac{dz}{d\Sigma}=\Sigma N z^{1/3}.
\]

If \(W=0\) identically instead, then \(\mu=\Sigma_0z^{-2/3}\) and

\[
F=F_*+K_*z^{1/3},\qquad K_*=3\Sigma_0>0.
\]

Direct substitution into the undivided equation gives

\[
\mathcal R_5=
\frac{4}{81K_*z^{1/3}}
\left[(1-4g\beta)K_*^3-27g\right].
\]

Consequently this positive branch requires

\[
K_*^3=\frac{27g}{1-4g\beta},\qquad 1-4g\beta>0.
\]

It is an exact profile of \(P\), recovered by checking the branch excluded by the independent-variable change. It is not excluded because it fails to solve that model. Points with \(D=0\) require return to the undivided equation; \(\mathcal P=0\) there is necessary but does not alone establish continuation.

## Appendix C. What can changing the PDE or boundary structure produce?

### C.1 Define the object that is being changed

A complete problem includes more than its interior equation. Write

\[
\mathcal P_\lambda=(\mathcal E_\lambda,\mathcal B_\lambda,\mathcal A_\lambda),
\]

where \(\mathcal E_\lambda\) is the equation manifold in its jet space, \(\mathcal B_\lambda\) consists of the boundary and trace constraints at their required jet orders, and \(\mathcal A_\lambda\) specifies admissibility, such as positive depth, regularity, and the physical domain. For a fixed problem,

\[
\mathfrak g_{\mathrm{problem}}\subseteq\mathfrak g_{\mathrm{PDE}}.
\]

Changing only a representation, changing a constitutive law, and changing data have different consequences:

| Deliberate change | What it can produce | What must be established |
| --- | --- | --- |
| An invertible point-coordinate change | Another representation of the same local solutions and an isomorphic pushed-forward point algebra | Both graph Jacobians, inverse maps, parameter mapping, and data transformation |
| Multiplication or recombination of residuals by an invertible matrix | Different residual formulas for the same equation zero set | Full rank throughout the common chart |
| A factor allowed to vanish | Extra equation components or constrained branches | Whether the altered equation is an intended physical model; analysis of every zero-factor component |
| A changed exponent, closure, source, or coupling | Another member of a model class; possible symmetry enhancement, loss, or a different admitted algebra | Fresh determining equations, physical dimensions, parameter strata, and reconstruction |
| Symmetry-compatible initial or boundary data | Selection of invariant profiles that solve a specified problem | Actual satisfaction of the pulled-back data and flux conditions |
| A different subgroup of the same PDE | Different invariant-solution candidates, possibly inequivalent under conjugacy | Subgroup admission, orbit ranks, the reduced equations, and solvability |
| An added conservation law, integrable structure, or a verified larger ODE algebra | Possible first integrals, quadratures, or linearization | The relevant identity or theorem hypotheses; symmetry count alone is insufficient |

If \(\widetilde\Delta=B\Delta\), then

\[
\operatorname{pr}X(\widetilde\Delta)
=\operatorname{pr}X(B)\Delta+B\operatorname{pr}X(\Delta).
\]

On \(\mathcal E_\Delta\), the first term vanishes. If \(B\) is invertible, the two tangency tests are equivalent. Thus multiplying by an everywhere nonzero factor does not create new intrinsic solutions or symmetries.

Allowing a zero factor changes this conclusion. For example,

\[
u_x(u_t-1)=0
\]

admits every spatially constant function \(u=F(t)\), whereas \(u_t-1=0\) requires \(F'(t)=1\). Those additional functions solve the altered product equation, not the original equation in general.

### C.2 Design a symmetry-preserving SVE closure rather than guessing it

The operation of prescribing a subgroup and determining the closures that admit it is **inverse group classification**. It is an established method for constructing symmetry-preserving physical parameterizations [4]. It can identify a class of admissible models; physical selection within that class still requires constitutive and observational evidence.

Consider the source-free mass equation and the primitive momentum equation from (T.1). Seek a spatial scaling with time unchanged,

\[
S=x\partial_x+a_hh\partial_h+a_uu\partial_u+a_bb\partial_b.
\]

Here \(a_h,a_u,a_b\) are constant weights, and \(g\) is fixed. In the mass equation, \(h_t\) has weight \(a_h\), while \((hu)_x\) has weight \(a_h+a_u-1\). Equality requires \(a_u=1\). In momentum, \(u_t\) then has weight one, \(uu_x\) also has weight one, and the fixed-gravity terms require

\[
a_h-1=1,\qquad a_b-1=1.
\]

Thus the candidate is forced within this diagonal search:

\[
S=x\partial_x+2h\partial_h+u\partial_u+2b\partial_b.\tag{C.1}
\]

The flow is

\[
(t,x,h,u,b)\mapsto(t,e^\epsilon x,e^{2\epsilon}h,e^\epsilon u,e^{2\epsilon}b).
\]

Now leave the autonomous bed flux \(Q(u)\) undetermined and write \(\Delta_3=b_t+Q'(u)u_x\). The first prolongation gives

\[
\operatorname{pr}^{(1)}S\Delta_3-2\Delta_3
=\bigl[uQ''(u)-2Q'(u)\bigr]u_x.
\]

Since \(u_x\) is free, require \(uQ''-2Q'=0\). On \(u>0\), let \(V=Q'\). Then

\[
uV'-2V=0,
\qquad (u^{-2}V)'=u^{-3}(uV'-2V)=0,
\]

so \(V=c u^2\) and

\[
Q(u)=\frac c3u^3+Q_0=\kappa u^3+Q_0.
\]

The constant offset \(Q_0\) does not change the interior derivative \(Q_x\), although absolute flux data must still be treated consistently. For the pure power-law family, the same result is expressed by the exact identity

\[
\operatorname{pr}^{(1)}S\Delta_3-2\Delta_3
=(m-3)\beta u^{m-1}u_x.
\]

Thus this candidate is admitted at the cubic exponent. This derivation classifies \(Q(u)\) within the stated restricted closure class for the chosen scaling; it is not a maximal classification of all SVE symmetries or all possible fluxes.

### C.3 Add a physical term while preserving the same reduction

As a controlled extension, place an autonomous resistance term \(R(h,u,b)\) in primitive momentum:

\[
u_t+uu_x+gh_x+gb_x+R(h,u,b)=0.
\]

For (C.1) to remain a symmetry, the source must have weight one:

\[
2hR_h+uR_u+2bR_b=R.
\]

On \(u>0\), the ratios \(h/u^2\) and \(b/u^2\) are invariant. For orbit segments inside the declared domain, the source relation is \(R(e^{2\epsilon}h,e^\epsilon u,e^{2\epsilon}b)=e^\epsilon R(h,u,b)\). In the local coordinates \(w=\log u\), \(r_1=h/u^2\), \(r_2=b/u^2\), it becomes \(\partial_w(e^{-w}R)=0\). Thus the local class is

\[
R(h,u,b)=u\,\mathcal D(h/u^2,b/u^2),
\]

with an otherwise unrestricted sufficiently smooth function \(\mathcal D\). If invariance under adding a constant to the bed elevation is also physically required, dependence on \(b\) must be reconsidered; retaining one subgroup does not automatically retain every original symmetry.

In particular, \(R=\nu u\) with constant \(\nu\ge0\) satisfies the condition. Its conservative momentum source is \(-\nu hu\), so define \(\Delta_{2,\nu}^{\mathrm c}=\Delta_2^{\mathrm c}+\nu hu\) and \(\Delta_{2,\nu}^{\mathrm p}=\Delta_2^{\mathrm p}+\nu u\). The altered cubic model has the exact admission identities

\[
\operatorname{pr}^{(1)}S\Delta_1^{\mathrm c}=2\Delta_1^{\mathrm c},\qquad
\operatorname{pr}^{(1)}S\Delta_{2,\nu}^{\mathrm p}=\Delta_{2,\nu}^{\mathrm p},\qquad
\operatorname{pr}^{(1)}S\Delta_3=2\Delta_3.
\]

On \(x>0\), \(h>0\), the rank is one and the base rank is one. Choose the invariants

\[
z=t,\qquad v_h=h/x^2,\qquad v_u=u/x,\qquad v_b=b/x^2,
\]

and the orbit parameter \(y=\log x\). The inverse chart is \(x=e^y\), \(h=e^{2y}v_h\), \(u=e^yv_u\), \(b=e^{2y}v_b\). Hence the invariant graph is

\[
h=x^2H(t),\qquad u=x a(t),\qquad b=x^2C(t).
\]

Its derivatives are

\[
h_t=x^2H',\ h_x=2xH,\ u_t=xa',\ u_x=a,\ b_t=x^2C',\ b_x=2xC.
\]

At \(m=3\), substituting into the three equations gives

\[
\Delta_1^{\mathrm c}=x^2r_H,\qquad
\Delta_{2,\nu}^{\mathrm p}=xr_a,\qquad
\Delta_3=x^2r_C,
\]

where

\[
\boxed{
H'=-3aH,\qquad
a'=-a^2-2g(H+C)-\nu a,\qquad
C'=-\beta a^3,\qquad \beta=3\kappa.}\tag{C.2}
\]

Here \(r_H=H'+3aH\), \(r_a=a'+a^2+2g(H+C)+\nu a\), and \(r_C=C'+\beta a^3\). The conservative residual certificate is

\[
\begin{pmatrix}\Delta_1^{\mathrm c}\\\Delta_{2,\nu}^{\mathrm c}\\\Delta_3\end{pmatrix}
=\begin{pmatrix}
x^2&0&0\\x^3a&x^3H&0\\0&0&x^2
\end{pmatrix}
\begin{pmatrix}r_H\\r_a\\r_C\end{pmatrix},
\qquad\det\mathbf M=x^7H\ne0.
\]

This constructs an exact invariant class of the modified physical system. The polynomial right-hand side of (C.2) determines analytic profiles locally from finite initial values; positive \(H\) and \(a\) persist on a sufficiently small interval when initially positive. The existence of this class does not establish a general closed form or physical accuracy for arbitrary river data.

For comparison, when \(\nu=0\), let \(T=t-t_*>0\). A directly checked member is

\[
h=\frac{3-4g\beta}{27g}\frac{x^2}{T^2},\qquad
u=\frac{2x}{3T},\qquad
b=\frac{4\beta}{27}\frac{x^2}{T^2},\qquad
0<4g\beta<3.\tag{C.3}
\]

Indeed, writing the amplitudes as \(H=A_H/T^2\), \(a=A_u/T\), \(C=A_C/T^2\), system (C.2) at \(\nu=0\) becomes

\[
-2A_H=-3A_uA_H,\qquad
-A_u=-A_u^2-2g(A_H+A_C),\qquad
-2A_C=-\beta A_u^3.
\]

Positive \(A_H\) gives \(A_u=2/3\); the third relation gives \(A_C=4\beta/27\); the second gives \(A_H=(3-4g\beta)/(27g)\). For \(\nu>0\), the same profile leaves the nonzero primitive momentum residual \(\nu u\), so it does not remain a solution unchanged.

This example supplies a useful semi-analytic research target: a closure or source can preserve a rigorously verified reduction while changing its profile dynamics. One can then study the modified ODE with first integrals, local series, numerical continuation, or a learned approximation, without relearning the orbit geometry.

### C.4 Boundary geometry can select or exclude those classes

For the spatial scaling (C.1), the initial surface \(t=t_0\) is preserved. Data of the form

\[
h(t_0,x)=H_0x^2,\qquad u(t_0,x)=a_0x,\qquad b(t_0,x)=C_0x^2
\]

are compatible with the invariant class. A fixed wall \(x=L>0\), however, is not preserved, since

\[
S(x-L)\big|_{x=L}=L\ne0.
\]

Allowing \(L\) itself to scale produces a transformation between members of a family of boundary-value problems. It does not give a symmetry of one fixed wall. An already constructed PDE solution can nevertheless be restricted to \(0<x<L\) and given its actual boundary traces.

For a scalar model with verified \(X_5\) symmetry, on \(t>0\) take \(\sigma_b>0\). The moving material boundaries

\[
\rho(t,s)=st^2-\sigma_b=0
\]

are preserved because \(X_5\rho=0\). The ansatz \(\phi=F(st^2)\) turns a fixed boundary value there into \(F(\sigma_b)=\phi_b\). This illustrates how boundary design makes a reduction usable. It does not prove that the resulting profile boundary-value problem has a solution; existence, compatibility, and the number of independent data must still be checked.

### C.5 What these constructions do and do not solve

The available outcomes include invariant solution families, extra symmetry directions at exceptional parameters, classes of symmetry-preserving constitutive laws, lower-order equations, first integrals, implicit quadratures, and rigorously bounded approximations. None is guaranteed solely by increasing the number of symmetries or parameters.

Changing a model usually changes the solution set. If a connection to a reference model is required, introduce a genuine perturbation on a fixed reference chart,

\[
\Delta_\delta=\Delta_0+\delta\mathcal R+O(\delta^2),\qquad
w_\delta=w_0+\delta w_1+O(\delta^2).
\]

If such a differentiable solution family exists and \(\Delta_0[w_0]=0\), its first correction must solve

\[
\ell_{\Delta_0,w_0}(w_1)=-\mathcal R[w_0],
\]

where \(\ell\) denotes the linearization. Differentiating the boundary constraints gives a corresponding linearized data problem. These are necessary perturbation equations, not a proof that the family exists. An \(O(\delta^2)\) residual alone is not an \(O(\delta^2)\) solution-error estimate without a stability bound.

If the model is kept fixed, apply another admitted subgroup, a conservation-law method, or an independently verified solution transformation. Nonlinear SVE solutions cannot generally be added by superposition. Shock construction and interface matching require the appropriate weak or path-dependent formulation and admissibility conditions, beyond the classical graph reduction treated here.

### C.6 Consequences for the proposed semi-analytic and ML workflow

The appropriate learnable object depends on the unresolved computation. A verified symmetry need not be learned again. Potential targets include a profile over a declared data family, a first-integral candidate, a closure within the admissible class, or a decision rule selecting among verified solvers.

Use the following acceptance requirements when investigating those targets:

1. **Parameter structure:** preserve exact cells such as \(m=1\), \(m=3\), and their complement. A small nonzero singular value or a small defect near \(m=3\) does not establish an exact symmetry there.
2. **Analytic content:** verify a proposed symmetry by prolongation, a first integral by its derivative along the ODE, and a closed-form profile by substitution. A learned label is a proposal until those checks pass.
3. **Approximation content:** compare with appropriate deterministic ODE and polynomial or spectral baselines at matched accuracy and computational cost. Separate solver residual, state error, derivative error, optimization behavior, and reconstruction error.
4. **Physical content:** assess depth positivity, bed and water flux balances, boundary compatibility, and the effect of the changed constitutive law. Symmetry preservation is not a validation of that law against measurements.
5. **Claim status:** report exact identities, reported classifications, local existence results, numerical observations, and untested architecture ideas separately. Neither improved accuracy nor a computational advantage for ML is established by this translation.

The resulting research program is a stratified, verified family of reductions and profile problems. It does not rely on a smooth regression of a discontinuous symmetry count, and it does not require every profile problem to use machine learning.

## Source map and manually formatted references

The numbered bibliography is formatted manually using the GB/T 7714 sequential coding form. Local project inputs are identified separately because their authorship and publication metadata were not supplied.

| Source | Role in this document |
| --- | --- |
| Uploaded `Lie_reduction.md` | Chinese source translated and reviewed; all six stages and 13 steps retained |
| Olver [1], pp. 112–119 | Total derivatives, prolongation, characteristics, and determining equations |
| Olver [1], pp. 165–166 | Nondegeneracy, local solvability, and analytic normal-form existence |
| Olver [1], p. 206 and pp. 230–235 | Optimal systems, quotient reduction, graph transversality, and invariant jets |
| Oliveri [2], Sections 5.4.1–5.4.2 | Internal ODE order reduction by admitted symmetries |
| Published SVE paper [3] | Printed scalar comparison model and the cubic reduction being replicated |
| Popovych and Bihlo [4] | Direct and inverse group classification for symmetry-preserving parameterizations |
| Vaneeva, Bihlo, and Popovych [5] | Equivalence-aware group classification and exceptional symmetry extensions |
| Current dissertation [D], Section 8.3 | Reported unrestricted positive-chart classification, including the \(m=1\) correction |

[1] OLVER P J. Applications of Lie groups to differential equations[M]. New York: Springer-Verlag, 1986. (Graduate Texts in Mathematics, 107). DOI: 10.1007/978-1-4684-0274-2.

[2] OLIVERI F. Lie symmetries of differential equations: theory, applications, and symbolic computation[M]. Cham: Birkhäuser, 2026. DOI: 10.1007/978-3-032-12791-4.

[3] PALIATHANASIS A, LEON G, LEACH P G L. Lie symmetries and similarity solutions for a shallow-water model with bed elevation in Lagrange variables[J]. Mathematics, 2026, 14(3): 433. DOI: 10.3390/math14030433.

[4] POPOVYCH R O, BIHLO A. Symmetry preserving parameterization schemes[J]. Journal of Mathematical Physics, 2012, 53(7): 073102. DOI: 10.1063/1.4734344.

[5] VANEEVA O O, BIHLO A, POPOVYCH R O. Generalization of the algebraic method of group classification with application to nonlinear wave and elliptic equations[J]. Communications in Nonlinear Science and Numerical Simulation, 2020, 91: 105419. DOI: 10.1016/j.cnsns.2020.105419.

[D] Local project input: `main(1).pdf`, titled *Replicated Scalar SVE Reductions and a Verified Lie-Point Reducer: Toward Machine-Assisted ODE Order Reduction*, 51 pages. This is an unpublished supplied manuscript, not an independent peer-reviewed authority for its new claims.

The Chinese source read for this review contains 419 lines. Its SHA-256 is `49b2549a007469b6e978de189fc1e03dffe622ec477e1a3c04339bfab804470a`. The supplied dissertation PDF used for the parameter-classification cross-check has SHA-256 `7b9329208e9b885b94f63a083080f2741dcf69dcc79992c21cd9c0b1191c4c25`.

Twenty-three exact identity and rank checks passed using SymPy 1.14.0. They cover the scalar coefficient collection, reciprocal Abel transformation, candidate-dimension constraints, closure condition, resistance-term scaling, physical residual factorization, and exact profile amplitudes. All mathematical expressions passed a KaTeX syntax check. These checks verify the stated calculations and formatting, not the completeness of an unrestricted symmetry classification, a neural training outcome, or a global solution theorem.
