"""Recompute every headline number in README.md from results/*.json.

Each check recomputes a claim from the serialized record rather than reading it
back from a summary field, then compares against the value printed in the
README. Run it before citing this repository anywhere.

    python scripts/verify_claims.py

Exit status is 0 only if every check passes.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"

checks: list[tuple[str, bool, str]] = []


def load(name: str):
    with open(RESULTS / name) as handle:
        return json.load(handle)


def check(label: str, passed: bool, detail: str) -> None:
    checks.append((label, bool(passed), detail))


def close(a: float, b: float, tol: float) -> bool:
    return abs(a - b) <= tol


def main() -> int:
    main_results = load("qsig_phase3_results.json")
    specs = load("qpu_campaign_60_specs.json")
    bootstrap = load("qpu_campaign_12job_postselected_bootstrap.json")
    pilot = load("qpu_campaign_12job_pilot_audit.json")
    audit = load("qsig_selection_audit.json")
    external = load("external_validation_results.json")
    batch = load("batch32_molecule_ansatz.json")

    # --- Chemistry instance -------------------------------------------------
    instance = main_results["pag_instance"]
    check(
        "Active space is (4e,4o) on 8 qubits with 381 Pauli terms",
        instance["active_space"] == [4, 4]
        and instance["qubits"] == 8
        and instance["hamiltonian_terms"] == 381
        and instance["generator_pool"] == 52,
        f"{instance['active_space']}, {instance['qubits']}q, "
        f"{instance['hamiltonian_terms']} terms, pool {instance['generator_pool']}",
    )

    # --- Energies -----------------------------------------------------------
    exact = main_results["exact_energy_hartree"]
    expert = main_results["expert_energy_hartree"]
    recomputed_error = (expert - exact) * 1000.0
    check(
        "GQE expert energy error recomputes to 3.437 mHa",
        close(recomputed_error, main_results["expert_energy_error_mHa"], 1e-6)
        and close(recomputed_error, 3.437, 5e-4),
        f"{recomputed_error:.6f} mHa from {expert:.10f} - {exact:.10f}",
    )

    # --- Circuit resources --------------------------------------------------
    picked = {
        spec["method"]: spec
        for spec in specs["specifications"]
        if spec["molecule_name"] == "triethylsulfonium" and spec["measurement_basis_index"] == 0
    }
    base_counts = picked["fixed_depth_baseline"]["compiled_gate_counts"]
    qsig_counts = picked["qsig_selected"]["compiled_gate_counts"]
    base_native = base_counts["rz"] + base_counts["rx"] + base_counts["cz"]
    qsig_native = qsig_counts["rz"] + qsig_counts["rx"] + qsig_counts["cz"]
    native_drop = 100.0 * (base_native - qsig_native) / base_native

    check(
        "Entangling gates halve, 16 -> 8",
        base_counts["cz"] == 16 and qsig_counts["cz"] == 8,
        f"cz {base_counts['cz']} -> {qsig_counts['cz']}",
    )
    check(
        "Native gate count falls 104 -> 72, a 30.8% reduction",
        base_native == 104 and qsig_native == 72 and close(native_drop, 30.8, 0.05),
        f"{base_native} -> {qsig_native} ({native_drop:.2f}%)",
    )
    check(
        "Compiled depth falls 17 -> 12",
        picked["fixed_depth_baseline"]["compiled_depth"] == 17
        and picked["qsig_selected"]["compiled_depth"] == 12,
        f"depth {picked['fixed_depth_baseline']['compiled_depth']} -> "
        f"{picked['qsig_selected']['compiled_depth']}",
    )

    # --- Cost of that compression, with its sign ----------------------------
    rows = {row["method"]: row for row in pilot["circuit_rows"]}
    ideal_base = rows["fixed_depth_baseline"]["ideal_truncated_energy_hartree"]
    ideal_qsig = rows["qsig_selected"]["ideal_truncated_energy_hartree"]
    gap_mha = abs(ideal_qsig - ideal_base) * 1000.0
    check(
        "Ideal truncated energies agree to 0.0117 mHa",
        close(gap_mha, 0.0117, 5e-4),
        f"|{ideal_qsig:.10f} - {ideal_base:.10f}| = {gap_mha:.5f} mHa",
    )
    check(
        "The shallower circuit is not the higher-energy one "
        "(the saving costs no ideal accuracy)",
        ideal_qsig <= ideal_base,
        f"qsig {ideal_qsig:.10f} Ha vs baseline {ideal_base:.10f} Ha",
    )

    batch_rows = {
        row["pair_id"]: row
        for row in batch["pairs"]
        if row["molecule_name"] == "triethylsulfonium"
    }
    check(
        "Full-Hamiltonian batch agrees: depth-1 error is not worse than depth-2",
        batch_rows["triethylsulfonium__depth_1"]["energy_error_mHa"]
        <= batch_rows["triethylsulfonium__depth_2"]["energy_error_mHa"],
        f"depth1 {batch_rows['triethylsulfonium__depth_1']['energy_error_mHa']:.4f} mHa vs "
        f"depth2 {batch_rows['triethylsulfonium__depth_2']['energy_error_mHa']:.4f} mHa",
    )

    # --- Hardware campaign --------------------------------------------------
    check(
        "Campaign is 12 jobs x 1,024 shots = 12,288 shots",
        bootstrap["jobs_reanalyzed"] * bootstrap["shots_per_job"]
        == bootstrap["total_hardware_shots_reanalyzed"] == 12288,
        f"{bootstrap['jobs_reanalyzed']} x {bootstrap['shots_per_job']}",
    )

    comparison = bootstrap["comparison"]
    methods = bootstrap["methods"]
    raw_delta = (
        methods["qsig_selected"]["raw_absolute_error_mHa"]
        - methods["fixed_depth_baseline"]["raw_absolute_error_mHa"]
    )
    mitigated_delta = (
        methods["qsig_selected"]["mitigated_absolute_error_mHa"]
        - methods["fixed_depth_baseline"]["mitigated_absolute_error_mHa"]
    )
    check(
        "QSIG is worse on raw counts by 35.6 mHa",
        close(raw_delta, comparison["raw_qsig_minus_fixed_error_mHa"], 1e-6)
        and close(raw_delta, 35.6, 0.05)
        and raw_delta > 0,
        f"{raw_delta:.3f} mHa, p = {comparison['raw_probability_qsig_lower_error']}",
    )
    check(
        "QSIG is worse after mitigation by 105.6 mHa, CI excludes zero",
        close(mitigated_delta, comparison["mitigated_qsig_minus_fixed_error_mHa"], 1e-6)
        and close(mitigated_delta, 105.6, 0.05)
        and comparison["mitigated_difference_95ci_mHa"][0] > 0,
        f"{mitigated_delta:.3f} mHa, CI {comparison['mitigated_difference_95ci_mHa']}, "
        f"p = {comparison['mitigated_probability_qsig_lower_error']}",
    )
    check(
        "Particle-number retention is lower for QSIG, 30.86% vs 42.77%",
        close(rows["qsig_selected"]["particle_number_survival"] * 100, 30.86, 0.01)
        and close(rows["fixed_depth_baseline"]["particle_number_survival"] * 100, 42.77, 0.01),
        f"qsig {rows['qsig_selected']['particle_number_survival']:.5f} vs "
        f"baseline {rows['fixed_depth_baseline']['particle_number_survival']:.5f}",
    )

    # --- Selection audit ----------------------------------------------------
    hits = sum(1 for row in audit if row["stored_qsig_pair"] == row["true_best_pair"])
    check(
        "Selection picks the true best ansatz in 8 of 8 molecules",
        hits == len(audit) == 8,
        f"{hits}/{len(audit)} molecules",
    )

    # --- Spectroscopy scope -------------------------------------------------
    comparison_block = external["comparison_to_qsig_4e4o_qse"]
    check(
        "Internal QSE MAE is 0.236 eV and meets the <0.3 eV Phase 2 target",
        close(main_results["qse_gap_mae_eV"], 0.236, 5e-4)
        and main_results["qse_gap_mae_eV"] < 0.3
        and main_results["phase2_gap_target_met"],
        f"{main_results['qse_gap_mae_eV']:.5f} eV",
    )
    check(
        "The same gaps miss full-molecule TD-DFT by 3.606 eV and EOM-EE-CCSD by 4.973 eV",
        close(comparison_block["mae_vs_full_tddft_eV"], 3.606, 5e-4)
        and close(comparison_block["mae_vs_full_eom_ee_ccsd_eV"], 4.973, 5e-4),
        f"TD-DFT {comparison_block['mae_vs_full_tddft_eV']:.4f} eV, "
        f"EOM-EE-CCSD {comparison_block['mae_vs_full_eom_ee_ccsd_eV']:.4f} eV",
    )

    # --- CUDA-Q cross-check -------------------------------------------------
    cudaq = main_results["cudaq"]
    check(
        "CUDA-Q reproduces the NumPy energy to 2e-13 Ha",
        abs(cudaq["difference_from_numpy"]) < 2e-13,
        f"delta {cudaq['difference_from_numpy']:.3e} Ha on target {cudaq['target']}",
    )

    # --- Negative claims stay negative --------------------------------------
    benefit = load("quantum_benefit_audit.json")
    check(
        "No computational quantum advantage is claimed anywhere in the records",
        benefit["computational_quantum_advantage_demonstrated"] is False
        and bootstrap["computational_quantum_advantage_demonstrated"] is False
        and specs["computational_quantum_advantage_claimed"] is False,
        "all three audit flags are false",
    )

    width = max(len(label) for label, _, _ in checks)
    failures = 0
    for label, passed, detail in checks:
        mark = "PASS" if passed else "FAIL"
        if not passed:
            failures += 1
        print(f"[{mark}] {label.ljust(width)}  {detail}")

    print()
    print(f"{len(checks) - failures}/{len(checks)} checks passed")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
