# What I claim, and what I do not

Each claim below names the evidence file it rests on, the scope within which it holds, and
what would invalidate it. Claims marked as verified are recomputed by
`scripts/verify_claims.py` from the raw records rather than read back from a summary field.

## Claims I make

**Fingerprint-guided selection halves the number of entangling gates.** After compilation, the
CZ count falls from 16 to 8, the native gate count falls from 104 to 72 (a reduction of
30.77%), and the compiled depth falls from 17 to 12. This is verified from the compiled gate
counts in `results/qpu_campaign_60_specs.json`.

The result covers one molecule family (sulfonium PAGs), one active space and one compiler
target, the Rigetti native gate set. The baseline is a fixed two-layer number-preserving
ansatz. The claim would not survive a compiler that already reduced the two-layer circuit to
the same count, or a comparison against a baseline chosen by some criterion other than fixed
depth.

**The compression costs nothing in exact energy at this scale.** The ideal truncated energies
of the two circuits agree to within 0.0117 mHa, and the shallower circuit has the marginally
lower energy. In the full-Hamiltonian batch, the selected circuit has an error of 2.952 mHa
against 2.963 mHa for the baseline. This is verified from
`results/qpu_campaign_12job_pilot_audit.json` and `results/batch32_molecule_ansatz.json`.

The comparison is made at 8 qubits. A difference of 0.0117 mHa lies far inside chemical
accuracy and should be read as "indistinguishable" rather than as an improvement. A larger
active space, in which the shallower circuit lost expressivity, could reverse it, and of all
the claims here this is the one most likely to fail as the system is scaled up.

**The fingerprint objective trades energy for state structure in a predictable way.** As
fingerprint terms are added, the energy error rises from 3.437 to 10.570 to 17.575 mHa, while
the distance to the target fingerprint falls from 1.591 to 1.523 to 1.489. This is verified
from the ablation block of `results/qsig_phase3_results.json`.

Every arm uses 12 generators on one molecule with hand-set term weights. Nothing about this
result is surprising, and it is reported because the cost side of such trade-offs is usually
left out. Whether the improvement in fingerprint agreement justifies an additional 14 mHa of
energy error is a question this study does not answer.

**Selection identifies the best ansatz in all eight molecules.** In every row of
`results/qsig_selection_audit.json`, the stored QSIG choice matches the true best pair, and no
selection was forced. This is verified.

The test covers eight sulfonium PAGs with four ansatz families each, and selection is compared
against an exhaustive search over the same 32 pairs. Because the candidate set is small and
the score margins are narrow, at roughly 0.598 in every case, a result of 8 of 8 is weaker
evidence than it may first appear. A larger or less uniform candidate pool could break it.

**QSE gaps reach a mean absolute error of 0.236 eV within the active space.** This is verified
from `results/qsig_phase3_results.json` and meets the Phase 2 target of under 0.3 eV.

The result is strictly internal to the active space. The section below on transfer describes
how the same figure fails outside it.

**The CUDA-Q path agrees with the NumPy reference.** The CUDA-Q energy is
−511.8743948748502 Ha, which differs from the NumPy value by −1.71 × 10⁻¹³ Ha on the
`qpp-cpu` target. This is verified from the `cudaq` block of
`results/qsig_phase3_results.json`.

This is a correctness check rather than a performance result, and no GPU timing is claimed.

## Claims I do not make

**There is no computational quantum advantage.** At 8 qubits, exact diagonalization is both
faster and more accurate than this method. All three audit flags in the records state this
explicitly, and `verify_claims.py` asserts that they remain false. What the study offers
instead is a compilation-level resource saving, together with a symmetry-based method for
diagnosing hardware error using a quantity that the chemistry supplies at no extra cost.

**The hardware hypothesis was falsified.** I predicted that the shallower circuit would
produce the better measurement. After identical four-electron postselection was applied to
both methods, QSIG was 105.56 mHa worse, with a 95% confidence interval of [54.6, 156.2] and a
bootstrap probability of 0.000 that it is in fact lower. On raw counts it was 35.58 mHa worse,
with p = 0.057. Error mitigation improved both methods but improved the baseline more. These
figures are recorded in `results/qpu_campaign_12job_postselected_bootstrap.json`.

As far as the data indicates a mechanism, it lies in particle-number retention, which was
30.86% for QSIG against 42.77% for the baseline. The reduction in gate count did not produce a
better-conditioned measurement on this device. The underlying cause has not been established,
and qubit routing and readout assignment remain untested alternatives to gate count.

The negative result has its own limits. It rests on one molecule, one device and 12 jobs, so it
cannot establish significance across molecules or platforms. It also does not show that the
resource saving is without value, only that it did not lead to a better measurement here.

**The 0.236 eV gap agreement does not transfer.** When compared with full-molecule STO-3G
TD-DFT and EOM-EE-CCSD spectra, the same four gaps differ by 3.606 eV and 4.973 eV
respectively, as recorded in `results/external_validation_results.json`. These references use
a different active space and a different level of theory. The figure of 0.236 eV is a
comparison between QSE and exact diagonalization within a single (4e,4o) Hamiltonian and
nothing more. It is not a claim about spectroscopic accuracy and should not be cited as one.

**QM9 transfer predictions are out of domain.** QM9 contains no sulfur, so the graph
Transformer is used only to pretrain the generator. Every transfer prediction in the artifacts
carries a warning to this effect, and none is used as a physical claim. On QM9 itself, the
test mean absolute errors are 0.626 D for the dipole moment, 0.170 eV for the HOMO, 0.204 eV
for the LUMO and 0.254 eV for the gap.

**The 20- and 40-qubit ladder rows are estimates.** They were not executed. The figure of
16 TiB for a statevector at 40 qubits is given to motivate measurement-level fingerprints and
does not represent a claim of speedup.

**The campaign comprised 12 jobs rather than the 60 requested.** The 60-job design is recorded
in `results/qpu_campaign_60_specs.json` and is reported as a resource request rather than as
completed work. Twelve jobs were completed.

**One run failed outright.** The first attempt at full 12-generator state preparation exceeded
a 120-second compiler timeout on Rigetti and returned nothing, at no cost in credits. Rather
than retry and spend credits, I reduced the scope to the optimized single-excitation block. I
record the failure because leaving it out would misrepresent how the campaign went.

## Reproducibility

Seed 11 is used throughout. The Hamiltonian is embedded in the notebook rather than
regenerated, so that changes to RDKit conformer generation or PySCF point releases cannot shift
the benchmark. Setting `REGENERATE_PAG_HAMILTONIAN = True` rebuilds it from the SMILES string
for anyone who wishes to check that path. The hardware job records in
`results/qbraid_hardware.json` include their qBraid job IDs, the device QRN, timestamps and the
cost of each job.
