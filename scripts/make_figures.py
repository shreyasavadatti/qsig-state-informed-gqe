"""Regenerate every figure in figures/ from the serialized records in results/.

Reads only results/*.json. Writes only figures/*.png. No network, no QPU calls.

    python scripts/make_figures.py
"""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"
FIGURES = ROOT / "figures"

# Categorical slots 1-3 of a palette validated for colour-vision deficiency
# separation and for normal-vision separation across all pairs.
BASELINE = "#2a78d6"
QSIG = "#eb6834"
THIRD = "#1baf7a"
INK = "#0b0b0b"
INK_SOFT = "#52514e"
GRID = "#d8d7d2"


def load(name: str):
    with open(RESULTS / name) as handle:
        return json.load(handle)


def style() -> None:
    plt.rcParams.update(
        {
            "figure.dpi": 160,
            "savefig.dpi": 160,
            "savefig.bbox": "tight",
            "figure.facecolor": "#ffffff",
            "axes.facecolor": "#ffffff",
            "font.size": 9,
            "axes.titlesize": 10,
            "axes.titleweight": "bold",
            "axes.labelsize": 9,
            "axes.labelcolor": INK_SOFT,
            "axes.edgecolor": GRID,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "xtick.color": INK_SOFT,
            "ytick.color": INK_SOFT,
            "xtick.labelsize": 8.5,
            "ytick.labelsize": 8.5,
            "legend.frameon": False,
            "legend.fontsize": 8.5,
            "grid.color": GRID,
            "grid.linewidth": 0.6,
        }
    )


def soft_grid(axis, which: str = "y") -> None:
    axis.grid(True, axis=which, linewidth=0.6, color=GRID, zorder=0)
    axis.set_axisbelow(True)


def figure_resources() -> None:
    """Compiled circuit cost of the fixed-depth baseline against QSIG selection."""
    specs = load("qpu_campaign_60_specs.json")["specifications"]
    picked = {}
    for spec in specs:
        if spec["molecule_name"] == "triethylsulfonium" and spec["measurement_basis_index"] == 0:
            counts = spec["compiled_gate_counts"]
            picked[spec["method"]] = {
                "CZ (entangling)": counts["cz"],
                "Native gates": counts["rz"] + counts["rx"] + counts["cz"],
                "Compiled depth": spec["compiled_depth"],
            }

    base = picked["fixed_depth_baseline"]
    opt = picked["qsig_selected"]
    labels = list(base)
    positions = range(len(labels))
    width = 0.36

    fig, axis = plt.subplots(figsize=(6.2, 3.3))
    soft_grid(axis)
    left = axis.bar(
        [p - width / 2 for p in positions],
        [base[k] for k in labels],
        width,
        label="Fixed-depth baseline (2 layers)",
        color=BASELINE,
        zorder=3,
    )
    right = axis.bar(
        [p + width / 2 for p in positions],
        [opt[k] for k in labels],
        width,
        label="QSIG-selected (1 layer)",
        color=QSIG,
        zorder=3,
    )
    for bars in (left, right):
        axis.bar_label(bars, padding=3, fontsize=8.5, color=INK)

    for index, key in enumerate(labels):
        drop = 100 * (base[key] - opt[key]) / base[key]
        axis.annotate(
            f"−{drop:.1f}%",
            xy=(index, max(base[key], opt[key])),
            xytext=(0, 20),
            textcoords="offset points",
            ha="center",
            fontsize=8.5,
            color=INK_SOFT,
        )

    axis.set_xticks(list(positions), labels)
    axis.set_ylim(0, max(base["Native gates"], opt["Native gates"]) * 1.34)
    axis.set_ylabel("Count after compilation to Rigetti native gates")
    axis.set_title("Compiled gate counts for the baseline and QSIG-selected circuits")
    axis.legend(loc="upper left", ncols=1)
    fig.text(
        0.012,
        -0.05,
        "Triethylsulfonium, 8 qubits, measurement basis 0. The ideal truncated energies of the two "
        "circuits agree to within\n0.0117 mHa, so the reduction in gates does not come at a cost in accuracy.",
        fontsize=7.8,
        color=INK_SOFT,
    )
    fig.savefig(FIGURES / "fig1_circuit_resources.png")
    plt.close(fig)


def figure_ablation() -> None:
    """Energy accuracy and fingerprint agreement move in opposite directions."""
    rows = {row["method"]: row for row in load("qsig_phase3_results.json")["ablations"]}
    order = ["energy_only", "no_qfi", "full_qsig"]
    names = ["Energy only", "No QFI term", "Full QSIG\nfingerprint"]
    errors = [rows[k]["energy_error_mHa"] for k in order]
    distances = [rows[k]["target_fingerprint_distance"] for k in order]

    fig, (left, right) = plt.subplots(1, 2, figsize=(6.6, 3.2))

    soft_grid(left)
    bars = left.bar(names, errors, color=BASELINE, width=0.58, zorder=3)
    left.bar_label(bars, fmt="%.2f", padding=3, fontsize=8.5, color=INK)
    left.set_ylabel("Energy error vs exact CASCI (mHa)")
    left.set_title("Ground-state energy error")
    left.set_ylim(0, max(errors) * 1.22)

    soft_grid(right)
    bars = right.bar(names, distances, color=QSIG, width=0.58, zorder=3)
    right.bar_label(bars, fmt="%.3f", padding=3, fontsize=8.5, color=INK)
    right.set_ylabel("Distance to target fingerprint (lower is better)")
    right.set_title("Distance to the target fingerprint")
    right.set_ylim(0, max(distances) * 1.2)

    fig.suptitle(
        "Effect of the fingerprint terms on energy and on state structure",
        fontsize=10,
        fontweight="bold",
    )
    fig.text(
        0.012,
        -0.04,
        "Each arm uses twelve generators. The two quantities have different scales and are therefore "
        "shown on separate axes.",
        fontsize=7.8,
        color=INK_SOFT,
    )
    fig.tight_layout()
    fig.savefig(FIGURES / "fig2_ablation_tradeoff.png")
    plt.close(fig)


def figure_hardware() -> None:
    """The negative result: on hardware the shallower circuit measured worse."""
    data = load("qpu_campaign_12job_postselected_bootstrap.json")
    methods = data["methods"]
    groups = [("raw", "Raw counts"), ("mitigated", "Postselected + mitigated")]

    fig, axis = plt.subplots(figsize=(6.4, 3.4))
    soft_grid(axis, which="x")

    height = 0.34
    ticks, labels = [], []
    for group_index, (key, group_label) in enumerate(groups):
        for method_index, (method_key, colour, method_label) in enumerate(
            [
                ("fixed_depth_baseline", BASELINE, "Fixed-depth baseline"),
                ("qsig_selected", QSIG, "QSIG-selected"),
            ]
        ):
            record = methods[method_key]
            value = record[f"{key}_absolute_error_mHa"]
            low, high = record[f"{key}_absolute_error_95ci_mHa"]
            position = group_index * 1.0 + (0.5 - method_index) * height
            axis.barh(
                position,
                value,
                height=height * 0.92,
                color=colour,
                zorder=3,
                label=method_label if group_index == 0 else None,
            )
            axis.errorbar(
                value,
                position,
                xerr=[[value - low], [high - value]],
                fmt="none",
                ecolor=INK_SOFT,
                elinewidth=1.1,
                capsize=3,
                zorder=4,
            )
            axis.annotate(
                f"{value:.0f}",
                xy=(high, position),
                xytext=(6, 0),
                textcoords="offset points",
                va="center",
                fontsize=8.5,
                color=INK,
            )
        ticks.append(group_index * 1.0)
        labels.append(group_label)

    comparison = data["comparison"]
    axis.set_yticks(ticks, labels)
    axis.invert_yaxis()
    axis.set_xlabel("Absolute truncated-energy measurement error (mHa), 95% bootstrap CI")
    axis.set_xlim(0, 760)
    axis.set_title("Measurement error on Rigetti Cepheus-1-108Q")
    axis.legend(loc="lower right")
    fig.text(
        0.012,
        -0.13,
        "Twelve jobs of 1,024 shots each, with 5,000 bootstrap replicates. QSIG exceeded the baseline error by "
        f"{comparison['raw_qsig_minus_fixed_error_mHa']:.1f} mHa on raw counts\n"
        f"(p = {comparison['raw_probability_qsig_lower_error']:.3f}) and by "
        f"{comparison['mitigated_qsig_minus_fixed_error_mHa']:.1f} mHa after mitigation "
        f"(p = {comparison['mitigated_probability_qsig_lower_error']:.3f}), so the shallower circuit did not measure better.",
        fontsize=7.8,
        color=INK_SOFT,
    )
    fig.savefig(FIGURES / "fig3_hardware_outcome.png")
    plt.close(fig)


def figure_qse_transfer() -> None:
    """The internal gap agreement does not survive a change of active space."""
    main = load("qsig_phase3_results.json")
    external = load("external_validation_results.json")

    qse = main["qse_gaps_eV"]
    exact = main["exact_gaps_eV"]
    indices = list(range(1, len(qse) + 1))

    fig, (left, right) = plt.subplots(1, 2, figsize=(6.8, 3.2))

    soft_grid(left)
    width = 0.36
    bars_a = left.bar(
        [i - width / 2 for i in indices], exact, width, color=BASELINE, label="Exact (4e,4o)", zorder=3
    )
    bars_b = left.bar(
        [i + width / 2 for i in indices], qse, width, color=QSIG, label="QSIG QSE", zorder=3
    )
    for bars in (bars_a, bars_b):
        left.bar_label(bars, fmt="%.2f", padding=2, fontsize=7.4, color=INK)
    left.set_xticks(indices, [f"Gap {i}" for i in indices])
    left.set_ylabel("Excitation energy (eV)")
    left.set_ylim(0, max(qse + exact) * 1.22)
    left.set_title(f"Inside the active space: MAE {main['qse_gap_mae_eV']:.3f} eV")
    left.set_ylim(0, max(qse + exact) * 1.38)
    left.legend(loc="upper left", ncols=2)

    comparison = external["comparison_to_qsig_4e4o_qse"]
    reference_names = ["Exact\n(4e,4o)", "Full-molecule\nTD-DFT", "Full-molecule\nEOM-EE-CCSD"]
    reference_values = [
        main["qse_gap_mae_eV"],
        comparison["mae_vs_full_tddft_eV"],
        comparison["mae_vs_full_eom_ee_ccsd_eV"],
    ]
    soft_grid(right)
    bars = right.bar(reference_names, reference_values, color=THIRD, width=0.56, zorder=3)
    right.bar_label(bars, fmt="%.3f", padding=3, fontsize=8.5, color=INK)
    right.set_ylabel("MAE of the same four gaps (eV)")
    right.set_ylim(0, max(reference_values) * 1.2)
    right.set_title("Comparison with other reference theories")

    fig.suptitle(
        "Accuracy of the QSE gaps inside and outside the active space",
        fontsize=10,
        fontweight="bold",
    )
    fig.tight_layout()
    fig.savefig(FIGURES / "fig4_qse_transfer.png")
    plt.close(fig)


def figure_qm9() -> None:
    """Graph-Transformer pretraining curve, kept separate by unit."""
    metrics = load("qm9_pretraining_metrics.json")
    history = metrics["history"]
    epochs = [row["epoch"] for row in history]

    fig, (left, right) = plt.subplots(1, 2, figsize=(6.8, 3.1))

    soft_grid(left)
    for name, colour, label in [
        ("HOMO_eV", BASELINE, "HOMO"),
        ("LUMO_eV", QSIG, "LUMO"),
        ("HOMO_LUMO_gap_eV", THIRD, "HOMO-LUMO gap"),
    ]:
        series = [row["validation_mae"][name] for row in history]
        left.plot(epochs, series, linewidth=2.0, color=colour, label=label)
        left.annotate(
            f"{series[-1]:.3f}",
            xy=(epochs[-1], series[-1]),
            xytext=(5, 0),
            textcoords="offset points",
            fontsize=8,
            color=INK,
            va="center",
        )
    left.set_xlabel("Epoch")
    left.set_ylabel("Validation MAE (eV)")
    left.set_title("Orbital energies")
    left.set_xlim(1, max(epochs) + 2.4)
    left.legend(loc="upper right")

    soft_grid(right)
    dipole = [row["validation_mae"]["dipole_D"] for row in history]
    right.plot(epochs, dipole, linewidth=2.0, color=BASELINE)
    right.annotate(
        f"{dipole[-1]:.3f}",
        xy=(epochs[-1], dipole[-1]),
        xytext=(5, 0),
        textcoords="offset points",
        fontsize=8,
        color=INK,
        va="center",
    )
    right.set_xlabel("Epoch")
    right.set_ylabel("Validation MAE (Debye)")
    right.set_title("Dipole moment")
    right.set_xlim(1, max(epochs) + 2.4)

    fig.suptitle(
        f"Validation error during QM9 pretraining ({metrics['graphs_used']:,} graphs, {metrics['epochs']} epochs)",
        fontsize=10,
        fontweight="bold",
    )
    fig.text(
        0.012,
        -0.05,
        "Because QM9 contains no sulfur, the model is out of domain for the sulfonium PAGs. It is used "
        "for pretraining only\nand not as a source of physical predictions.",
        fontsize=7.8,
        color=INK_SOFT,
    )
    fig.tight_layout()
    fig.savefig(FIGURES / "fig5_qm9_pretraining.png")
    plt.close(fig)


def main() -> None:
    style()
    FIGURES.mkdir(exist_ok=True)
    figure_resources()
    figure_ablation()
    figure_hardware()
    figure_qse_transfer()
    figure_qm9()
    for path in sorted(FIGURES.glob("*.png")):
        print(f"wrote {path.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
