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

#print axioms laurentRationals
#print axioms picardRationals
#print axioms eulerWeightWitness

end CompactArithmetic
