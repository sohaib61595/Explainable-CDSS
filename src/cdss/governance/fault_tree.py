"""Fault Tree Analysis (FTA) hazard registry & PNG renderer (`cdss.governance.fault_tree`, L7, L8, P9).

Purpose:
    Formalizes top clinical hazard paths leading to `"Clinician Misled / Harmed by Unsafe CDSS Output"`
    across 8 leaf hazards (`missing_data_error`, `unit_mismatch_error`, `prevalence_shift`,
    `stale_or_corrupted_model`, `explanation_instability`, `ui_misreading`,
    `out_of_distribution_input`, `audit_tampering_or_pii_leak`), mapping each leaf to concrete
    code mitigations and automated tests, and rendering `reports/figures/p9_fault_tree.png`.
Why:
    Operationalizes SecRE-XAI fault-tree hazard engineering visually and programmably (`P9`, `Gate G6`).
"""

from pathlib import Path
from typing import Dict, List, Optional

import matplotlib

matplotlib.use("Agg")
import matplotlib.patches as patches
import matplotlib.pyplot as plt

from cdss.config import PROJECT_ROOT

FAULT_TREE_LEAVES: List[Dict[str, str]] = [
    {
        "leaf_id": "FTA-L1",
        "branch": "Input & Schema Failures",
        "hazard": "Missing-Data Error\n(>50% nulls or unrecorded labs)",
        "mitigation": "check_data_compliance() + FoldMissingnessIndicator + Kill-Switch fallback",
        "test": "tests/test_xai_and_governance.py::test_l3_data_compliance_gate",
    },
    {
        "leaf_id": "FTA-L2",
        "branch": "Input & Schema Failures",
        "hazard": "Unit Mismatch Error\n(mg/dL vs umol/L, C vs F, missing sex)",
        "mitigation": "FeatureSpec unit contract + VitalPlausibility (°C->°F) + CKD urea guard",
        "test": "tests/test_p0_p3_gates.py; tests/test_p4_to_p6_gates.py",
    },
    {
        "leaf_id": "FTA-L3",
        "branch": "Model & Calibration Failures",
        "hazard": "Prevalence / Cohort Shift\n(Sylhet 61.5% -> BHU community rate)",
        "mitigation": "Bayes log-odds prior-shift slider + regional provenance disclosure banner",
        "test": "tests/test_adapters_and_audits.py::test_api_predict_honors_diabetes_prior_shift_slider",
    },
    {
        "leaf_id": "FTA-L4",
        "branch": "Model & Calibration Failures",
        "hazard": "Stale or Corrupted Model\n(artifact drift or binary tamper)",
        "mitigation": "GovernanceKillSwitch SHA-256 verification + manual module kill-switch flag",
        "test": "tests/test_p8_p9_governance.py::test_p9_killswitch_ood_hash_and_feature_flags",
    },
    {
        "leaf_id": "FTA-L5",
        "branch": "Model & Calibration Failures",
        "hazard": "Out-of-Distribution Input\n(unseen covariate space)",
        "mitigation": "TrainingDistributionGuard (range + Mahalanobis + IsolationForest) fallback",
        "test": "tests/test_p8_p9_governance.py::test_p9_killswitch_ood_hash_and_feature_flags",
    },
    {
        "leaf_id": "FTA-L6",
        "branch": "Explanation & UX Failures",
        "hazard": "Explanation Instability\n(noise/LIME/cluster variance)",
        "mitigation": "Exact TreeSHAP (err<=1e-6) + |rho|>0.80 cluster caveat + CART depth<=4 rules",
        "test": "tests/test_p7_explainability.py::test_p7_treeshap_dual_additivity_and_correlation_clusters",
    },
    {
        "leaf_id": "FTA-L7",
        "branch": "Explanation & UX Failures",
        "hazard": "UI / Citation Misreading\n(jargon, % confusion, unvetted guideline)",
        "mitigation": "Role filter (patient hides labs) + 10x10 natural freq + 'pending clinician review' badge",
        "test": "tests/test_p7_explainability.py; tests/test_p8_p9_governance.py",
    },
    {
        "leaf_id": "FTA-L8",
        "branch": "Security & Audit Failures",
        "hazard": "PII Leakage / Log Tamper\n(post-hoc audit edit or exposed CNIC)",
        "mitigation": "@enforce_pii_redaction + CanonicalAuditLedger SHA256(prev||json) verify_chain()",
        "test": "tests/test_p8_p9_governance.py::test_p9_canonical_audit_ledger_and_tamper_detection",
    },
]


def render_fault_tree_png(out_path: Optional[Path] = None) -> Path:
    """Render hierarchical Fault Tree Analysis (FTA) diagram to PNG offline cleanly."""
    target = (PROJECT_ROOT / "reports" / "figures" / "p9_fault_tree.png") if out_path is None else out_path
    target.parent.mkdir(parents=True, exist_ok=True)

    fig, ax = plt.subplots(figsize=(16, 9.5))
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 100)
    ax.axis("off")

    def _draw_box(
        cx: float,
        cy: float,
        w: float,
        h: float,
        text: str,
        fc: str,
        ec: str,
        fs: float = 8.2,
        bold: bool = False,
    ) -> None:
        rect = patches.FancyBboxPatch(
            (cx - w / 2, cy - h / 2),
            w,
            h,
            boxstyle="round,pad=0.35",
            facecolor=fc,
            edgecolor=ec,
            linewidth=1.4,
        )
        ax.add_patch(rect)
        ax.text(
            cx,
            cy,
            text,
            ha="center",
            va="center",
            fontsize=fs,
            fontweight="bold" if bold else "normal",
            color="#0f172a",
            wrap=True,
        )

    # Top hazard & OR gate
    _draw_box(
        50,
        92,
        42,
        7.5,
        "TOP HAZARD (OR): Clinician Misled / Harmed\nby Wrong or Unsafe CDSS Risk Output",
        "#fee2e2",
        "#991b1b",
        fs=10.5,
        bold=True,
    )

    branches = [
        ("Input & Schema Faults", 14.0),
        ("Model & OOD Faults", 38.0),
        ("Explanation & UX Faults", 63.0),
        ("Privacy & Audit Faults", 87.0),
    ]
    for b_title, bx in branches:
        ax.plot([50, bx], [88.0, 77.5], color="#475569", linewidth=1.4)
        _draw_box(bx, 73.5, 20.5, 6.5, b_title, "#ffedd5", "#9a3412", fs=9.0, bold=True)

    leaf_coords = [
        (7.5, 53.0, 14.0, FAULT_TREE_LEAVES[0]),
        (20.5, 36.0, 14.0, FAULT_TREE_LEAVES[1]),
        (33.5, 53.0, 14.0, FAULT_TREE_LEAVES[2]),
        (45.5, 36.0, 14.0, FAULT_TREE_LEAVES[3]),
        (39.5, 19.0, 14.0, FAULT_TREE_LEAVES[4]),
        (58.0, 53.0, 14.0, FAULT_TREE_LEAVES[5]),
        (70.0, 36.0, 14.0, FAULT_TREE_LEAVES[6]),
        (87.0, 53.0, 18.0, FAULT_TREE_LEAVES[7]),
    ]
    branch_x_lookup = {
        "Input & Schema Failures": 14.0,
        "Model & Calibration Failures": 38.0,
        "Explanation & UX Failures": 63.0,
        "Security & Audit Failures": 87.0,
    }
    for lx, ly, lw, leaf in leaf_coords:
        bx = branch_x_lookup[leaf["branch"]]
        ax.plot([bx, lx], [70.2, ly + 4.8], color="#64748b", linewidth=1.15, linestyle="--")
        _draw_box(
            lx,
            ly,
            lw,
            9.5,
            f"{leaf['leaf_id']}: {leaf['hazard']}\n[Mitigated: Verifiable Barrier]",
            "#ecfdf5",
            "#065f46",
            fs=7.6,
            bold=False,
        )

    ax.text(
        50,
        4.5,
        "Fault Tree Legend: Red = Top Hazard | Orange = Intermediate OR Gate Category | Green = Mitigated Leaf Hazard Mapped to Code & Automated Pytest (P9 Gate G6)",
        ha="center",
        va="center",
        fontsize=8.5,
        color="#334155",
        style="italic",
    )
    fig.tight_layout()
    fig.savefig(target, dpi=160, bbox_inches="tight")
    plt.close(fig)
    return target


__all__ = ["FAULT_TREE_LEAVES", "render_fault_tree_png"]
