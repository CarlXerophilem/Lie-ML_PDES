import Std

/-!
Exact arithmetic from the compact dissertation. This file checks only the
rational identities below; the analytic and PDE proofs are in the manuscript.
-/
namespace CompactArithmetic

private def R : Rat := 1 / 4
private def M : Rat := 1 / 4
private def a : Rat := 1 - R * M

private def laurentMap : Rat :=
  3 / (24 * a^2) + (3 / 4) * R * (M^2 / a + M / (12 * a^3))

private def laurentLipschitz : Rat :=
  (3 / 4) * R / (12 * a^3) +
  (3 / 4) * R * (2 * M / a + 1 / (12 * a^3)) +
  (3 / 7) * R^2 * (M^2 / a^2 + M / (4 * a^4))

theorem laurentRationals :
    a = 15 / 16 ∧ laurentMap = 8611 / 54000 ∧ laurentMap < M ∧
    laurentLipschitz = 33547 / 236250 ∧ laurentLipschitz < 1 ∧
    laurentMap / 4 = 8611 / 216000 := by decide +kernel

private def picardMajorant (z u v : Rat) : Rat :=
  u + (1 + u) * (1 / (1 - v)^3 - 1) +
  z * (1 + u) / (1 - v) + (2 + u) * z^2

private def picardGradient (z u v : Rat) : Rat :=
  1 / (1 - v)^3 + z / (1 - v) + z^2 +
  3 * (1 + u) / (1 - v)^4 + z * (1 + u) / (1 - v)^2

theorem picardRationals :
    let s : Rat := 1 / 16
    let d := picardMajorant s s s
    d = 5092367 / 13824000 ∧ d < 1 ∧ 1 / (1 - d) < 2 ∧
    picardGradient s s s / (1 - d)^2 < 16 ∧
    min s (min (s / (2 * 2)) (1 / (2 * 16))) = 1 / 64 := by decide +kernel

-- On the commutator witness, C₁₂ = -h, C₂₁ = g, all other entries zero.
private def originalEulerRows (u h g : Rat) : Rat × Rat :=
  (g * u * (-h) + g * h * u * g, u^2 * (-h) + h * u^2 * g)

private def correctedEulerRows (u h g : Rat) : Rat × Rat :=
  (g * u * (-h) + h * u * g, u^2 * (-h) + (h * u^2 / g) * g)

theorem eulerWeightWitness :
    originalEulerRows 1 1 2 = (2, 1) ∧ correctedEulerRows 1 1 2 = (0, 0) := by decide +kernel

-- Gate 2: Polar weight-3 divergence factor (r^{-1} d/dr (r * r^3) = 4 r^2) and pullback det M_G = r^6 * det(O)
private def det2 (a11 a12 a21 a22 : Rat) : Rat := a11 * a22 - a12 * a21

theorem quotientWeightAndDivergenceWitness :
    let r : Rat := 3 / 2
    let detO := det2 (3 / 5) (-4 / 5) (4 / 5) (3 / 5)
    let detMG := (r^2) * (r^2 * detO) * (r^2)
    detO = 1 ∧ detMG = r^6 ∧ detMG > 0 ∧ (1 + 3 : Rat) = 4 := by decide +kernel

-- Gate 1: Transverse ambiguity delta = h_y B_x - h_x B_y (zero on radial orbit, nonzero off orbit)
theorem transverseAmbiguityWitness :
    let hx0 : Rat := (5 / 3) * (-1 / 2)
    let hy0 : Rat := (5 / 3) * (3 / 4)
    let bx0 : Rat := (-7 / 4) * (-1 / 2)
    let by0 : Rat := (-7 / 4) * (3 / 4)
    det2 hx0 hy0 bx0 by0 = 0 ∧
    det2 hx0 hy0 (bx0 + 1 / 3) (by0 + 1 / 2) ≠ 0 := by decide +kernel

-- Gate 1: Observation kernel Y = h d_h - u d_u - v d_v preserves m = h w yet fails F_h prolongation
theorem observationKernelRejectionWitness :
    let h : Rat := 2
    let u : Rat := 3 / 2
    let v : Rat := -1 / 2
    let hx : Rat := 1 / 4
    let hy : Rat := -1 / 8
    let ux : Rat := 1 / 2
    let vy : Rat := 1 / 3
    let div_hw := u * hx + h * ux + v * hy + h * vy
    -- D_U(h*u) Y = (-u)*h + h*u, D_U(h*v) Y = (-v)*h + h*v; pr^(1)Y(F_h)|_{F_h=0} = -div(h*w)
    (-u * h + h * u) = 0 ∧ (-v * h + h * v) = 0 ∧ (-div_hw) ≠ 0 := by decide +kernel

#print axioms laurentRationals
#print axioms picardRationals
#print axioms eulerWeightWitness
#print axioms quotientWeightAndDivergenceWitness
#print axioms transverseAmbiguityWitness
#print axioms observationKernelRejectionWitness

end CompactArithmetic
