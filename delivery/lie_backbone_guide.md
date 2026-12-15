# Lie Symmetry as a Mathematical Backbone for Unknown Nonlinear PDEs

# What the SVE experiment adds

**Review date** 16 December 2026. This is a focused comparison of the work in Section 4.4, based on the linked primary papers and abstracts. The repository's source checks verify arithmetic examples, paths and numerical records. They cannot establish priority.

## Prior work

| Question | Relevant evidence | Limit on our claim |
|---|---|---|
| Does the transport exponent change the Lie algebra? | [Paliathanasis (2022)](https://www.mdpi.com/2073-8994/14/8/1679) classifies one-dimensional Saint–Venant–Exner symmetries by power index. [Paliathanasis, Leon and Leach (2026)](https://www.mdpi.com/2227-7390/14/3/433) report an extra symmetry at $m=3$ for their Lagrange equation. | Neither exponent dependence nor a special cubic case establishes priority. Keep the printed equation and the compatible Eulerian pullback distinct. |
| Can known symmetries guide a neural solver? | [Brandstetter, Welling and Worrall](https://arxiv.org/abs/2202.07643) transform training trajectories. [Akhound-Sadegh et al.](https://proceedings.neurips.cc/paper_files/paper/2023/hash/8493c860bec41705f7743d5764301b94-Abstract-Conference.html) incorporate point symmetries in a PINN loss. [Villar et al.](https://arxiv.org/abs/2106.06610) explain how invariant scalars enter equivariant maps. | We impose a rotation and dilation representation. Our seven-feature model is a restricted choice within it. |
| Can a weak formulation estimate a PDE from samples? | [Messenger and Bortz](https://arxiv.org/abs/2007.02848) formulate weak sparse PDE identification. [Morphodynamic data assimilation](https://doi.org/10.1002/qj.1944) already treats estimation of uncertain physical parameters. | The fit uses known water equations, a specified state and a small flux dictionary. It tests prediction conditional on these choices. |
| Can point symmetries be recovered from data? | [Gurcan, Ustun and Cinbis, preprint v2](https://arxiv.org/abs/2611.08421v2) study sampled determining operators on jet data. | The SVD in this repository starts from a known cubic equation. It checks sampled ranks for that equation. No measurement-only symmetry discovery is claimed. |

## Narrow contribution to evaluate

The experiment ties a specific obstruction in a planar Exner inverse problem to a test that can expose it. Let $J(a,b)=(-b,a)$ and let $\chi$ be constant. For smooth $h,B$,

$$
\nabla\cdot(\chi hJ\nabla B)=\chi(h_yB_x-h_xB_y).
$$

The mixed derivatives cancel. The remaining determinant vanishes for concentric radial fields. The added flux is tangent to each circle, and its slope Jacobian is skew. Consequently **state readings on the symmetric orbit, normal flux through concentric circles and the symmetric diffusion test all miss the same direction**. On independent nonparallel gradients this term can alter bed evolution. A transverse direction that vanishes for all tested data may still change the parent equation.

[The algebraic check](evolution/transverse.py) can be inspected independently of learning. [The numerical comparison](evolution/closed_loop.py) holds the radial readout fixed, perturbs just this transverse direction and compares each candidate with an independently sampled reference. [The verification protocol](VERIFICATION.md) gives the assumptions and numerical limitations. The proposed contribution is this model-specific combination of obstruction, diagnostic and controlled comparison. It does not establish a new general symmetry algorithm, a unique flux or experimental recovery.

## Search scope and outstanding questions

Searches paired “Saint-Venant–Exner” with “Lie symmetry”, “dilation”, “rotation” and “bedload identifiability”, then paired “equivariant flux” and “weak PDE discovery” with “moving frames”, “nonuniqueness” and “divergence-free”. The sources above did not establish priority for this precise paired test. Related results may use other names in inverse conservation laws and morphodynamics. A systematic review of those literatures, prior versions and citation chains would be needed for a first-in-literature claim. The identity alone follows by differentiation.

A further claim would require independent off-orbit measurements, calibrated errors and competing laws outside the training dictionary. Neither a full column rank in the restricted weak design nor successful numerical refinement supplies those measurements.
