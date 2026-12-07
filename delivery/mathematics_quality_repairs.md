# Repairs to the compact dissertation

The three findings in the [quality review](mathematics_quality_review.md)
are addressed in the [manuscript of record](../draft/dissertation_wku_compact.tex).
The review describes the pre-repair manuscript. Its negative controls and
its historical input hashes, along with the earlier numerical receipts, are
retained.

| Finding | Repair in the manuscript | Check and scope |
|---|---|---|
| General rank lemma used exponent collisions in the original PDE. | Hypothesize a finite real-power expansion **on the equation**, after prolongation and elimination on a common regular chart. Collect collisions there. Prove lower semicontinuity by a finite residual-evaluation minor at the candidate, not by comparing merged and unmerged ranks at a single point. | The [exact counterexample](check_mathematics_quality.py) still refutes the old statement. The specialized 1D model certificates are separate. |
| Saddle proof inferred a coefficient bound from real pointwise estimates. | Derive the integral equation using the positive punctured-side coordinate. Prove uniqueness among continuous remainders separately in the supremum norm. Prove existence using the absolute Taylor majorant and a common complex parameter neighborhood, then recover $C^1$ depth graphs and fix the bed datum. | The pointwise counterexample still refutes the old implication. The corrected proof does not assert numerical values for the saddle radius. |
| Sampled numerical evidence was labeled certified or observation-only. | Retain analytic defect and tail inequalities, but distinguish them from the old non-validated numerical diagnostics. Label the inverse comparison as historical, report its clean-reference scales and fitted-gauge metric, and remove the causal speed and identifiability-ridge claims. Add an observation-only fit tested at withheld midpoints. | [New replay](check_inverse_protocol.py) and [receipt](logs/data_discovery/observation_only.json). No measured-data calibration, full-domain error certificate, or timing claim is made. |

The second proofread also separated radial water throughflow from sediment
flux: at $C_1=0$ azimuthal momentum no longer determines the swirl law. The
prescribed $W=-fr/2$ bowl does agree with the continued throughflow formulas
at $C_1=C_2=C_3=0$ on the wet $r>0$, $f>0$ chart. The exact checker now
replays the azimuthal identity and the specialized radial and bed balances.

## Replay

```powershell
$env:OPENBLAS_NUM_THREADS='1'
$env:OMP_NUM_THREADS='1'
python delivery/check_mathematics_quality.py
python delivery/symbolic_sv2022.py
python delivery/symbolic_sve2026.py
python delivery/verify_planar.py
python delivery/check_inverse_protocol.py
```

The inverse replay uses the frozen, SHA-256-checked network and does not
retrain it. For each of eight test tuples it uses 25 observed gauge locations
and 24 held-out midpoints at both zero and two percent synthetic noise.
The optimizer sees only the noisy observations and a known model/anchor;
clean RMS is used by the experiment generator to inject noise. At two
percent noise the three median maximum midpoint bed discrepancies are
0.03351 (frozen network), 0.03355 (Chebyshev, box start), and 0.03346
(Chebyshev, network start), all dimensionless. The receipt records optimizer
status; two noiseless fits stopped at the work limit with evaluable
profiles. The scoring grid bounds neither the between-midpoint error nor
the error against an exact solution.

Lean 4 was not used. The revised general statements have direct written
proofs; SymPy replays the negative controls and the model-specific checks. Neither those checks nor the numerical replay amount to a formal
verification of the full dissertation.
