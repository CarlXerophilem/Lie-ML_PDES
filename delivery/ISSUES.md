<!-- Math rendering: GitHub MathJax / KaTeX compatible LaTeX. Use $...$ or standalone $$ blocks; no custom macros or injected scripts. -->

# Thesis closeout review

[Issue #8](https://github.com/CarlXerophilem/Lie-ML_PDES/issues/8) covers the evidence supporting the manuscript. The [research checklist](TODO.md) tracks a wider set of questions. An unchecked item can have a partial implementation.

| Discrepancy in the earlier revision | Current check |
|---|---|
| The off-orbit table reported a quotient trajectory. | [The replay](evolution/closed_loop.py) separately measures section prediction, agreement on the invariant orbit and bed prediction on an unseen perturbation. |
| The point cloud had fixed transport coefficients. | [The cloud](evolution/cloud.py) accepts the frozen feature flux and its step estimate. The learned path receives only gravity and rotation alongside the model. |
| A low objective alone could accept an unconverged optimizer. A rejected fit could authorize export. | [Training](evolution/moving_frame_nn.py) checks optimizer status, stationarity, unpenalized residual and physical admissibility. [Regression tests](evolution/test_acceptance.py) include budget exhaustion and zero transverse support. No tested regime authorizes export of a uniquely identified parent law. |
| Handwritten sensitivity matrices and predictions appeared as evidence for a fit. | The reported design is evaluated on training measurements. Frozen cloud predictions supply the fixed-pair distance. The review makes no claim about all possible nuisance states. |
| The summary omitted the flume score and stored fitted transverse coefficients. | [The audit](check_global_local_validity.py) compares the original QM4ZOO, Kinect and fishway records and rejects fitted coefficients and missing evidence. |
| A browser selection could assert successful identification. | [The browser](../web-demo/data-to-pde.html) illustrates scope and links to aggregate evidence. It cannot validate or export an unknown PDE. |

## Limits

The synthetic test conditions on known water balances and a rotation and dilation action. A rank test of seven features cannot select an unrestricted PDE. Public measurements retain their original group splits and measured channels. All three remain observation-only. The local theorem remains specific to the regular, wet cubic model. General smooth classification in two space dimensions, high-order estimates for arbitrary learned fluxes and direct continuation between the printed and compatible Lagrangian equations remain open.

See the [replay instructions](VERIFICATION.md) and [literature comparison](lie_backbone_guide.md).
