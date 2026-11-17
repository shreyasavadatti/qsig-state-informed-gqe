# QSIG: a state-informed generative quantum eigensolver

A standard generative quantum eigensolver (GQE) returns a single scalar to the generative
model, namely the ground-state energy. For most chemistry this is sufficient, but it is not
sufficient for extreme-ultraviolet photoacid generators, because whether a PAG performs well
depends on its excited-state and ionization structure rather than on the depth of its
ground-state well.

QSIG therefore returns a fingerprint of the state instead of a single number. The fingerprint
consists of Schmidt probabilities, orbital occupations, the diagonal of the quantum Fisher
information, quantum subspace expansion gaps, and particle-number leakage, and the generator is
optimized against this object.

This repository contains the full Phase 3 study, every serialized result on which it rests,
and a script that recomputes each headline number from the raw records.

Finalist, AQRORA quantum hackathon. Track: Mitsubishi Chemical and AIST, "Scaling the
Generative Quantum Eigensolver with NVIDIA CUDA-Q". Solo entry.

```
python scripts/verify_claims.py     # 17/17 checks recomputed from results/*.json
python scripts/make_figures.py      # regenerates every figure below
```

## Circuit resources

![Compiled circuit resources](figures/fig1_circuit_resources.png)

Fingerprint-guided ansatz selection reaches the same noiseless energy as the fixed-depth
baseline while using half as many entangling gates. After compilation to Rigetti native gates,
the selected one-layer circuit uses 8 CZ gates rather than 16, 72 native gates rather than 104,
and has a depth of 12 rather than 17.

The ideal truncated energies of the two circuits agree to within 0.0117 mHa, and the shallower
circuit has the marginally lower energy of the two, so no accuracy is given up at this scale.
The same ordering holds across the 32-pair molecule and ansatz batch, where the selected
circuit has an error of 2.952 mHa against 2.963 mHa for the fixed-depth baseline.

## The cost of the fingerprint objective

![Ablation tradeoff](figures/fig2_ablation_tradeoff.png)

Adding fingerprint terms to the objective moves the optimizer away from the energy minimum and
towards the target state structure, as intended. Both effects are shown, because the cost to
the energy is as much a part of the result as the gain in fingerprint agreement.

## Hardware results

![Hardware outcome](figures/fig3_hardware_outcome.png)

My expectation was that the shallower circuit would also produce the better measurement on
hardware. It did not.

After identical four-electron postselection was applied to both methods, QSIG came out
105.56 mHa worse than the fixed-depth baseline, with a 95% confidence interval of
[54.6, 156.2] and a bootstrap probability of 0.000 that it is in fact lower. Error mitigation
improved both methods but improved the baseline more. The retention figures suggest why: 30.86%
of QSIG shots remained in the correct particle-number sector, compared with 42.77% for the
baseline. On this device, the reduction in gate count did not lead to a better-conditioned
measurement.

I consider this negative result to be the most informative finding in the repository, and so
I report it to the same precision as the positive one.

## Scope of the claims

The complete account is in [CLAIMS.md](CLAIMS.md). In summary:

| Claim | Status |
|---|---|
| Computational quantum advantage | Not claimed. Exact diagonalization is faster and more accurate at 8 qubits. |
| Compilation-level resource saving | Demonstrated for one molecule family and one compiler target. |
| Shallower circuit measures better on hardware | Falsified on Rigetti Cepheus-1-108Q. |
| 0.236 eV QSE gap accuracy | Holds only within one (4e,4o) active space and does not transfer. |
| QM9 transfer predictions | Out of domain, because QM9 contains no sulfur. |
| 20- and 40-qubit ladder rows | Estimates rather than executions. |

The limit on the spectroscopic result is clearer in a figure than in a sentence:

![QSE transfer](figures/fig4_qse_transfer.png)

The four gaps that agree with exact diagonalization to within 0.236 eV inside the active
space differ by 3.606 eV from full-molecule TD-DFT and by 4.973 eV from EOM-EE-CCSD, since
these use a different active space and a different reference theory. I ran this comparison
rather than reporting only the favourable figure.

The QM9 graph Transformer used to pretrain the generator is reported on the same basis:

![QM9 pretraining](figures/fig5_qm9_pretraining.png)

## Numbers

| Quantity | Value |
|---|---|
| Molecule | Trimethylsulfonium, `C[S+](C)C`, STO-3G, charge +1 |
| Active space | (4e,4o), 8 qubits, 381 Pauli terms, 52-operator pool |
| Exact diagonalization | −511.8778317089 Ha |
| GQE expert, 12 of 52 generators | −511.8743948749 Ha, 3.437 mHa error |
| Ablation, energy / no-QFI / full QSIG | 3.437 / 10.570 / 17.575 mHa, fingerprint distance 1.591 → 1.489 |
| Ansatz selection accuracy | True best pair in 8 of 8 molecules |
| QSE gap MAE, internal | 0.236 eV, meeting the Phase 2 target of under 0.3 eV |
| Circuit compression | CZ 16 → 8, native gates 104 → 72, depth 17 → 12 |
| Ideal energy difference across that compression | 0.0117 mHa |
| Hardware campaign | 12 jobs × 1,024 shots on Rigetti Cepheus-1-108Q |
| Hardware outcome | QSIG worse by 35.6 mHa raw (p = 0.057) and 105.6 mHa mitigated (p = 0.000) |
| CUDA-Q cross-check | −511.8743948748502 Ha, differing from NumPy by −1.71 × 10⁻¹³ Ha |

`scripts/verify_claims.py` recomputes each of these from `results/` and fails with a nonzero
exit status on any mismatch, rather than simply reading back a stored summary.

## Reproducing the study

The notebook is fully self-contained. There is no separate source directory to unpack and
nothing to download. It can be uploaded to qBraid Lab as
`notebooks/qsig_phase3_standalone_qbraid.ipynb` or run on any Python 3.10 to 3.12 kernel.

Section 0 installs the environment, and the kernel should be restarted if prompted. The
`numpy<2.5` pin is necessary, because numba does not accept newer versions and the qBraid
import chain fails without it.

Sections 1 to 14 should be run in order. They are free, deterministic at seed 11, and
reproduce the complete local result set: the chemistry, the exact reference, the GQE expert,
the fingerprint, the QSE gaps, the three ablations, the shot audits, the CUDA-Q cross-check
and the resource ladder.

Sections 15 and 24 consume QPU credits and are locked by default. Nothing that costs money
runs unless the following flags are deliberately changed:

```python
RUN_QBRAID_FREE_SIMULATOR      = False
SUBMIT_QBRAID_HARDWARE         = False
SUBMIT_20Q_HARDWARE_VALIDATION = False
I_CONFIRM_QBRAID_CREDIT_USE    = "NO"     # must be "YES" before anything is submitted
```

These should be left as they are. Every number reported here is already serialized in
`results/`, including the hardware job records and their job IDs, so the default settings
reproduce the full study without spending any credits.

Sections 16 to 23 cover the reproducibility record, the interpretation audit, the
quantum-benefit audit, the TD-DFT and EOM-CCSD validation, the multi-PAG panel, the QM9
pretraining and the 32-pair batch.

`REGENERATE_PAG_HAMILTONIAN` defaults to `False`, so that the embedded Hamiltonian is loaded
rather than rebuilt. This keeps the run deterministic across PySCF and RDKit point releases.
Setting it to `True` regenerates the chemistry from the SMILES string.

The scripts in `scripts/` read only from `results/` and require nothing beyond matplotlib:

```bash
pip install -r requirements.txt
python scripts/verify_claims.py
python scripts/make_figures.py
```

## Layout

```
README.md                 this file
CLAIMS.md                 each claim, its evidence and its limits
docs/
  METHODS.md              the pipeline, from SMILES to hardware counts
  phase1-proposal.pdf     original proposal
  phase2-methods.pdf      methods and commitments
  phase3-report.pdf       final report
  original-hackathon-readme.md
notebooks/
  qsig_phase3_standalone_qbraid.ipynb     the complete study, Sections 0 to 24
results/                  every serialized metric and QPU job record
figures/                  figures in this README, regenerated by scripts/make_figures.py
scripts/
  verify_claims.py        recomputes each headline number
  make_figures.py         regenerates every figure from results/
```

## Future work

The open question can be stated in a falsifiable form. On a 20-qubit chemical Hamiltonian, one
would compare the number of useful PAG candidates obtained per dollar, at matched wall-clock
time and energy tolerance, against tensor-network and selected-CI baselines. The hardware
result above indicates that the measurement-level argument needs this test before the resource
saving can be said to matter in practice.

The current data also motivates two narrower follow-ups. The first concerns the retention
asymmetry, which is not yet explained. If the shallower circuit loses more population from the
correct particle-number sector, the cause is more likely to be qubit routing or readout
assignment than gate count, and this can be tested by running the same circuits on a different
subset of qubits. The second concerns the weighting of the fingerprint objective, which is
currently set by hand. The ablation shows that the weighting has a substantial effect, so
learning it is the natural next step.

## Author

Shreya Savadatti, MS Information Security, Carnegie Mellon University.

Citation details are in [CITATION.cff](CITATION.cff). Code and documentation are MIT licensed,
see [LICENSE](LICENSE).
