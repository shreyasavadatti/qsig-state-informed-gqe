# QSIG — Quantum-State-Informed Generative Eigensolver

**Team:** QSIG (solo — Shreya Savadatti, MS Information Security, Carnegie Mellon University)
**Project:** Circuit-resource advantage and a hardware reality check for EUV photoacid-generator screening
**Track:** Mitsubishi Chemical & AIST — Quantum Materials Discovery: Scaling the Generative Quantum Eigensolver (GQE) using NVIDIA CUDA-Q



---

## The idea

Standard GQE hands the generative model one number back: the ground-state energy. That works for most chemistry. It does not work for EUV photoacid generators, because what decides whether a PAG is any good is excited-state and ionization structure, not whether the molecule sits in a deep well. So QSIG returns a *fingerprint* instead — Schmidt probabilities, orbital occupations, diagonal QFI, QSE gaps, and particle-number leakage — and lets the generator optimize against that.

Phase 3 is where I stopped proposing and started testing. The result I can defend is a circuit-resource advantage: fingerprint-guided selection reaches the same noiseless energy with **half the entangling gates** and **30.8% fewer native gates**, at a cost of 0.0117 mHa. Then I put it on a real QPU and it lost. That failure is in here too, with numbers, because it tells you more about the algorithm than the simulator result did.

I am not claiming computational quantum advantage. At eight qubits exact diagonalization wins on both speed and accuracy, and I say so in the write-up.

---

## Setup

Everything installs from Section 0 of the notebook:

```
numpy<2.5          numba>=0.61        scipy   matplotlib   pandas
torch>=2.2         torch-geometric>=2.6
pyscf>=2.7         openfermion>=1.7   openfermionpyscf>=0.5   rdkit>=2025.3
qiskit             qiskit-aer
qbraid>=0.9        qbraid-qir[qasm3]  openqasm3
```

The `numpy<2.5` pin is load-bearing, not cosmetic — numba refuses anything newer and the qBraid import chain dies without it. Any Python 3.10–3.12 kernel is fine. If qBraid asks you to restart the kernel after Section 0, do it before going further.

---

## Running it on qBraid

`TeamQSIG_Phase3_STANDALONE_qBraid.ipynb` is genuinely standalone. Upload that one file to qBraid Lab and run it. There is no `source_code/` folder to unpack and nothing else to fetch.

1. **Section 0** — install the environment, restart the kernel if prompted.
2. **Sections 1–14** — run in order. Free, deterministic (seed 11), and they reproduce the whole local result set: chemistry, exact reference, the GQE expert, the fingerprint, QSE gaps, the three ablations, shot audits, the CUDA-Q cross-check, and the resource ladder.
3. **Sections 15 and 24 cost credits, and they are locked.** Nothing paid runs unless you deliberately unlock it:

   ```python
   RUN_QBRAID_FREE_SIMULATOR      = False
   SUBMIT_QBRAID_HARDWARE         = False
   SUBMIT_20Q_HARDWARE_VALIDATION = False
   I_CONFIRM_QBRAID_CREDIT_USE    = "NO"     # must be "YES" before anything submits
   ```

   **Leave these alone.** Every number I report is already serialized in `results/`, so the defaults reproduce the full submission without spending a credit. That is the intended path for judging.
4. **Sections 16–23** — reproducibility record, honest-interpretation audit, quantum-benefit audit, the TD-DFT / EOM-CCSD validation, the multi-PAG panel, QM9 pretraining, and the 32-pair batch.

`REGENERATE_PAG_HAMILTONIAN` defaults to `False`, so the notebook loads the embedded Hamiltonian rather than rebuilding it. I did that on purpose: it keeps the run deterministic no matter which PySCF or RDKit point release you happen to have. Flip it to `True` if you want the chemistry regenerated from scratch.

---

## Inputs and outputs

**Inputs:** none. The molecule (trimethylsulfonium, `C[S+](C)C`), its geometry, the (4e,4o) active space and the 381-term Hamiltonian are all embedded.

**Outputs:** everything lands in `results/` —

| File | What's in it |
|---|---|
| `qsig_phase3_results.json` | main record: energies, QSE gaps, ablations, resource ladder |
| `qpu_campaign_12job_pilot_audit.json` | the matched 12-job hardware campaign |
| `qpu_campaign_12job_postselected_bootstrap.json` | postselection plus 5,000-replicate bootstrap CIs |
| `qpu_campaign_60_specs.json` | compiled gate counts per method |
| `batch32_molecule_ansatz.json` | 32 molecule/ansatz pairs |
| `qm9_pretraining_metrics.json` | QM9 graph-Transformer training curve |
| `external_validation_results.json` | TD-DFT, EOM-EE-CCSD, EOM-IP-CCSD |
| `pag_panel_results.json` | multi-PAG Hamiltonian panel |
| `qsig_selection_audit.json` | selection vs exhaustive across 8 molecules |
| `quantum_benefit_audit.json` | what I claim and what I don't |
| `qbraid_hardware.json`, `qbraid_simulator.json` | job records with IDs |

### Numbers to check against the write-up

| | |
|---|---|
| Active space | (4e,4o) → 8 qubits, 381 Pauli terms, 52-operator pool |
| Exact diagonalization | −511.8778317089 Ha |
| GQE expert (12 of 52 generators) | −511.8743948749 Ha, 3.437 mHa error |
| Ablation: energy / no-QFI / full QSIG | 3.437 / 10.570 / 17.575 mHa; fingerprint distance 1.591 → 1.489 |
| Selection vs exhaustive | picks the true best pair in **8 of 8** molecules |
| QSE gap MAE (internal) | 0.236 eV, meets the Phase 2 <0.3 eV target |
| Circuit compression | CZ 16 → 8, native 104 → 72, depth 17 → 12 |
| Cost of that compression | **0.0117 mHa** in ideal energy |
| Hardware campaign | 12 jobs × 1,024 shots = 12,288 shots, Rigetti Cepheus-1-108Q |
| Hardware outcome | QSIG **worse**: +35.6 mHa raw (p = 0.057), +105.6 mHa mitigated (p = 0.000) |
| CUDA-Q cross-check | −511.8743948748502 Ha, Δ from NumPy = −1.71 × 10⁻¹³ Ha |

---

## What this does not show

**The hardware hypothesis failed.** I expected the shallower circuit to measure better. It didn't. After applying identical four-electron postselection to both methods, QSIG came out 105.56 mHa *worse* than the fixed-depth baseline, 95% CI [54.6, 156.2], with probability 0.000 that it's actually lower. Mitigation helped both, but it helped the baseline more. The mechanism shows up in the retention: 30.86% of QSIG shots survived in the correct particle-number sector against 42.77% for the baseline. Fewer gates did not buy a better-conditioned measurement on this device.

**No computational quantum advantage.** Exact diagonalization beats this at eight qubits and I'm not going to pretend otherwise. What I have is a compilation-level resource saving plus a symmetry-based way to diagnose hardware error using a quantity the chemistry already gives you for free.

**The 0.236 eV QSE number does not transfer.** It's an internal comparison against exact diagonalization *within one (4e,4o) active space*. Measured against full-molecule STO-3G TD-DFT and EOM-EE-CCSD spectra, the same gaps are off by 3.606 eV and 4.973 eV. Different active space, different reference theory. I ran that check rather than quoting only the flattering number.

**QM9 transfer is out of domain.** QM9 has no sulfur in it. Every transfer prediction in the artifacts carries that warning and none of them is used as a physical claim.

**One molecule, one device.** The hardware campaign can't establish significance across molecules or platforms.

**The 20- and 40-qubit ladder rows are estimates**, not executions. The 16 TiB statevector figure at 40 qubits is there to motivate measurement-level fingerprints, not to claim a speedup.

**I asked for 60 jobs and completed 12.** The 60-job campaign was a resource request; it's reported as one.

**One run failed outright.** My first attempt at the full 12-generator state preparation hit a 120-second compiler timeout on Rigetti and returned nothing at zero credits. Rather than burn credits retrying, I cut scope to the optimized single-excitation block. That failure is in the write-up because hiding it would have been the wrong call.

---

## Layout

```
TeamQSIG_Phase3_STANDALONE_qBraid.ipynb    the whole thing, Sections 0-24
results/                                    every serialized metric and job record
```
