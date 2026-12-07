# Mathematical quality review — compact dissertation

> Historical audit of the pre-repair draft. See the [repair note](mathematics_quality_repairs.md) for the revised arguments and checks.
> The line numbers below refer to the audited draft, not the current one.

**Recommendation: substantive revision before submission.** The distinction
between symmetry changes in the PDE and singularities of the reduced ODE is a
strong organizing idea. The material-coordinate correction has a clean
derivation and a separating example. The annular reduction and local saddle
result have a sound mathematical route. But the general rank lemma is false
as stated, the printed saddle contraction uses the wrong norm hypothesis,
and parts of the numerical discussion promise more than the runs measure.
These are repairable; they do not invalidate the entire dissertation.

Reviewed [the manuscript of record](../draft/dissertation_wku_compact.tex),
the corresponding 59-page PDF, and relevant code, receipts, literature,
and companion material. This is a targeted audit of load-bearing claims, not
a line-by-line formal verification or a comprehensive novelty search.
The manuscript and existing receipts were not changed.

## 1. Proof corrections required

### P1 — The general exponent-stratification lemma misses rank jumps

**Location:** [§2.3, lines 557–576](../draft/dissertation_wku_compact.tex#L557).
**Verdict:** false under its stated general hypotheses.

Take the regular (spatially uncoupled) evolution equation
$u_t=u^m-1$ on $u>0$ and use the permitted affine trial space
$X=(a+bt+cu)\partial_t+(d+et+fu)\partial_u$, with no spatial component.
The original powers are $1,u^m$ and never collide on $m\ge1$.
On the equation, the prolongation residual is

$$
e+(f-b)(u^m-1)-c(u^m-1)^2-m(d+et+fu)u^{m-1}.
$$

For $m>1$ the split matrix has rank five and an explicit rank-five minor
$m^3$, which does not vanish at $m=1$. Yet at $m=1$ the true rank is four:
$(u-1)\partial_u$ is an additional symmetry. In the determining residual,
$u^{m-1}$ merges with $1$. The collision was not present in the original PDE.

**Repair:** State the finite expansion hypothesis for the **on-shell
determining residual** after differentiation, elimination, and denominator
clearing, not just the original PDE. Require free positive bases to be
independent, or explicitly prove independence for the actual bases used.
Form the resonance set from that expansion; fix the remaining parameters or
prove that a pivot certificate is uniform over them. For rank
semicontinuity at a candidate point, use a nonzero minor of size equal to the
rank **at that point**. One clean proof samples finitely many fixed
admissible jets giving that many independent rows at the candidate; the same
minor remains nonzero nearby by continuity. The row-merging inequality
alone in line 576 is not this argument.

This counterexample does **not** refute the specific $E_1,P,M$ symmetry
classifications, for which the manuscript has separate characteristic,
jet-splitting and pivot calculations. Present those as model-specific
results; expose a compact table of the actual eliminated exponents and
certificates, including the smooth-to-affine hypotheses and the specialized
checks at every candidate. A working symbolic replay is supporting evidence,
not a substitute for identifying the hypotheses used in the printed proof.

### P2 — The saddle estimate confuses pointwise and coefficient norms

**Location:** [Theorem 3.1 proof, lines 1424–1445](../draft/dissertation_wku_compact.tex#L1424)
and [Appendix A.2, line 2092](../draft/dissertation_wku_compact.tex#L2092).
**Verdict:** the quantitative implication used in the proof is false; the
local two-branch conclusion is repairable.

Use $b=2$, $R=R_w=1$, and $\Psi(\rho,w)=T_5(\rho)/2$, where
$T_5$ is the fifth Chebyshev polynomial. The printed real pointwise
conditions hold with $K_0=5/2$, $L=0$, including $K_0/3=5/6<1$.
But the image of zero under the stated integral operator has absolute
coefficient norm

$$
\left\|\frac{8}{7}\rho^5-2\rho^3+\frac56\rho\right\|_{\mathcal A_{\mathbb R}(1)}
=\frac{167}{42}>1.
$$

**Repair:** Use the absolute Taylor-coefficient majorant
$\widetilde\Psi(R,0)\le K_0R$ and
$\partial_W\widetilde\Psi(R,R_w)\le L$ for the power-series ball.
Because $\Psi(0,0)=\partial_w\Psi(0,0)=0$, shrinking the radii gives
the required *local* bounds. For uniqueness among merely $C^1$ depth
graphs, $w=(H-H_*)/\rho-\ell$ is only known to be continuous at zero.
Use a **separate** supremum-norm contraction (or a stable/unstable-manifold
argument), with the integrating factor $|\rho|^b$ on each punctured side;
$\rho^b$ need not be real at negative $\rho$. Solve the analytic problem
in the coefficient space and identify it with that same continuous fixed
point. Specify that the bed reconstruction is unique after fixing $Z(r_*)$.
[Rong, Proposition 2.1](https://arxiv.org/pdf/1307.3823#page=2) supports
the analytic nonresonance statement, not uniqueness among all $C^1$ graphs
without the additional argument.

## 2. Numerical evidence to relabel or rerun

| Priority and anchor | What the current evidence supports | Required revision |
|---|---|---|
| **P1 — local error certificates** ([lines 1828–1829](../draft/dissertation_wku_compact.tex#L1828), [2146](../draft/dissertation_wku_compact.tex#L2146)) | The Banach defect inequality is correct on a verified contraction ball. The displayed Tuple 0 Taylor “bound” estimates the coefficient constant from a finite prefix, and the numerical comparison samples only positive $\rho$ ([runner, lines 181–202](planar_ode_experiments.py#L181)). The Laurent defect calculation uses a sampled grid, ordinary quadrature and a finite-series reference ([driver, lines 276–317](verify_hardening_and_realdata.py#L276)). | Retain the analytical inequalities and the actual Laurent majorant proof. Label both demonstrations as numerical diagnostics, not enclosures of the exact error. To certify the displayed numbers, bound the whole coefficient/defect norm with a validated calculation and state the domain. |
| **P1 — inverse inputs and error metric** ([lines 2584–2608](../draft/dissertation_wku_compact.tex#L2584)) | Clean-reference RMS values generate noise **and** weight the residuals supplied to the estimators; the same fit locations are used for scoring against the clean profiles. The implemented parameter metric is $\sqrt{\frac13\sum_j((\hat\nu_j-\nu_j)/s_j)^2}$, not a ratio of Euclidean norms. NN-Raw bed error is from its smoother, not a forward profile of its fitted parameters ([runner, lines 944–1051](planar_ode_experiments.py#L944)). | Remove “given only,” or rerun with observable or fixed train-derived scales. Replace $\max_r$ by $\max_j$ over fitted gauge locations unless a separate dense/intersample test is performed. Define the componentwise spans $s_j$ and distinguish the smoothed versus forward predictions. |
| **P2 — ML mechanism and speed** ([lines 2614–2616](../draft/dissertation_wku_compact.tex#L2614)) | The pipelines differ in more than noisy differentiation; the results do not isolate its effect. The optimizer takes finite-difference parameter Jacobians in the comparison. The 51× figure compares a coarse estimator against a refinement pipeline that includes it, with no matched classical cold-start timing or fit-status comparison. No sensitivity spectrum or profile likelihood identifies an actual ridge. | Say “under these estimator choices” rather than assigning causation. Call the warm start a feasible initializer, not an established speedup. Report the timing boundary, and use matched tolerances and final errors if claiming acceleration. Keep “consistent with weak practical identifiability”; remove the asserted curved manifold, or show it by Jacobian singular values and profile perturbations against the noise scale. |
| **P2 — sampled vs. certified continuation** ([lines 213, 1251, 1641, 1862 and Table E.1](../draft/dissertation_wku_compact.tex#L1862)) | The four-component Cartesian finite-difference audit belongs to one showcase tuple; worst held-out radial momentum residual and reference disagreement are different metrics. The Taylor recurrence has exact algebraic form but the numerical coefficient implementation uses floating point. Neither tighter tolerances nor increased grid size produce validated enclosures. | Keep the tuple, sampling grid, measured norm and reference attached to every number. Say “analytical local bounds; sampled global checks.” In table headers define per-tuple grid maxima separately from a median across tuples. |

**Do not replace the strongest comparative result.** The current receipts
support that Chebyshev is markedly more accurate on these eight held-out
profiles. In the manuscript run its median sampled depth discrepancy is
$3.70\times10^{-11}$ versus $2.11\times10^{-3}$ for the neural surrogate.
That is a useful negative result; the test does not assess all closures,
unreduced PDE solvers, or cost at matched target error.

## 3. Mathematical writing and source boundaries

| Anchor | Finding and proposed change |
|---|---|
| [Abstract and opening](../draft/dissertation_wku_compact.tex#L156) | Shorten the abstract to one sentence each for model scope, contribution, precise theorem conditions, and sampled evidence. State the corrected bed law and the saddle hypotheses once. Keep tool names, timing, source-history detail and multi-decimal benchmark values in the methods or appendix. Define “symmetry change” with an example and distinguish it from a radial ODE singularity before introducing two kernels. |
| [Local invariant reduction](../draft/dissertation_wku_compact.tex#L423) | Strong structure, but explicitly restrict the section data $(x_\Sigma,F)$ to the chart, shrink to a local flow box, and assume actual point symmetries (or regular equation manifold plus the infinitesimal criterion). “Determinant not identically zero” in the footnote gives at most a possible chart; require nonzero at the claimed points. Equal orbit rank is used precisely to prevent motion in a vertical fibre, not to assert that all PDE solutions are invariant. |
| [Physical annulus and radial fluxes](../draft/dissertation_wku_compact.tex#L957) | At line 979, $C_1\ne0$ guarantees radial **water** flux, not nonzero sediment flux: $C_3=c=0$ gives $q_r=0$ while a regular radial profile can have $C_1\ne0$. Rotation orbits should be called symmetry orbits, not physical streamlines; when $V\ne0$, a fluid trajectory changes $r$. Keep frozen-bed unit Froude separate from a characteristic criterion for the full coupled system. |
| [Solvability table and Laurent theorem](../draft/dissertation_wku_compact.tex#L1566) | $Q'(U_0)\ne0$ gives a local inverse, not necessarily a closed form. Retitle the table “Solvability tests used in this dissertation,” not “complete solvability conditions.” At line 1616 the cancelled leading power is $\sigma^{-3}$, not $\sigma^{-4}$. State the contraction-ball uniqueness and then explain uniqueness of analytic germs by shrinking the radius (the equation fixes $v(0)=-1/8$). Closed-disk coefficient convergence by itself does not prove analyticity at the boundary; if that is wanted on the real endpoints, use the regular equation there with $Y\ne0$. |
| [Follow-up results](../draft/dissertation_wku_compact.tex#L1876) | Current limitations are mostly well written: local jump, wet manufactured FV test, conditional measured-data prediction, and stability at a single class of flat bases are not conflated. To make the follow-up part of a mathematics dissertation, add a short numbered proposition and derivation for each headline mathematical claim, or a durable pinned supplement. At minimum, state the anchored parameter set and give $b(m,k)$ (or a numbered pointer), identify the fixed-coefficient Fourier domain and norms, distinguish the cubic six-generator class from the five common directions, and state the positive-depth and continuous-bed conditions of the jump. A script name is not a proof locator. |
| [Related work](../draft/dissertation_wku_compact.tex#L861) and [inverse workflow](../draft/dissertation_wku_compact.tex#L2506) | [Cao et al., arXiv v2](https://arxiv.org/abs/2610.22432v2) is supervised with TELEMAC-2D/GAIA reference solutions; do not label it direct empirical support for the annular closure or a test of bed-operator switches. The [Hashimoto et al. preprint](https://arxiv.org/abs/2609.18566) is a holographic inverse problem. If kept, label it an analogy; it does not validate the SVE identifiability claim or establish the manuscript's proposed four-step workflow as general PDE practice. [Arora et al.](https://jmlr.org/papers/v25/23-1511.html) and [Nagesh et al.](https://proceedings.mlr.press/v288/nagesh25a.html) support invariant / Taylor-constrained learning, not Chebyshev benchmark results or this equation's crossing slope. [Goeury–Souillé](https://link.springer.com/article/10.1007/s10596-025-10400-7) is the closer inverse-morphodynamics comparator; cite volume 30, article 2 (2026; online 2025). |
| [Historical flume table](../draft/dissertation_wku_compact.tex#L2734) and [disclosure](../draft/dissertation_wku_compact.tex#L2360) | Keep the run-33/run-34 correction and the original regression as an explicitly versioned negative control. Describe the regression as the thesis's analysis **of** Johannot's data, not a regression published by Johannot. Add the follow-up's status to Appendix D after the author checks it. Avoid certifying human verification that the reviewer has not observed. The reference inventory's “20-entry” audit remains historical, not coverage of the current 36-entry bibliography. |
| [README](../README.md#L25), [verification dossier](VERIFICATION.md#L130), and [defense PDF](../draft/defense_wku_madrid.pdf) | These retain a different timing/results snapshot: e.g. Chebyshev **40.7 ms** and **$3.37\times10^{-11}$** there vs. **69.9 ms** and **$3.70\times10^{-11}$** in the current manuscript benchmark. Mark version/date or synchronize from the same receipt. The [earlier six-generator computation](annular-transcritical-theorem-20261101/document/local-continuation.tex) is cubic; the [shared kernel](future_work/kernel.md) over the exponent family has dimension five. Add “cubic” where the verification dossier recounts the six. |

**The revision order:** fix the rank lemma and saddle proof; relabel the
numerical evidence and repair the inverse benchmark protocol; then tighten
notation, abstract, and cross-document claims. Do not hide the physical
model limitations or remove the negative ML results.

## Checks and limits

- `python delivery/check_mathematics_quality.py` reproduces the two exact
  counterexamples, the printed-vs-compatible material witness, and the
  Laurent leading-power correction using SymPy.
- `python -m unittest discover -s delivery/future_work -v`: 12 passed.
- `python delivery/symbolic_sv2022.py`, `python delivery/symbolic_sve2026.py`,
  and `python delivery/verify_planar.py` each exited successfully.
  The model-specific replay recovered exceptional exponents $\{3\}$ for
  the compatible scalar and $\{1,3\}$ for the printed scalar. The planar
  receipt recorded 42 identities and no failures. These passes do not test
  the false general lemma, the missing coefficient-norm hypothesis, or
  the experimental scope of Appendix E.
- Compared the forward manuscript numbers with `numbers.tex` and the
  frozen `planar_ode_results.json`, and compared the defense PDF against
  those numbers. Spot-inspected the rendered abstract, conclusion and
  corrected flume appendix. The manuscript PDF was not regenerated.
- Primary-source checking was targeted to the citation findings above and
  the [two](https://www.mdpi.com/2073-8994/14/8/1679)
  [SVE source targets](https://www.mdpi.com/2227-7390/14/3/433), not all
  references or questions of historical priority. The author review,
  machine-learning training, full flume retrieval, and external FV/DG
  benchmarks were not rerun as part of this audit.
