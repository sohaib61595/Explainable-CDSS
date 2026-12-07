"""FIXAIH Six-Guideline self-audit checklist (`cdss.governance.audit_checklist`, L9, §4).

Purpose:
    Evaluates the six Alghamdi (2025) FIXAIH pillars dynamically from workspace artifacts.
Why:
    Makes regulatory governance status programmatically verifiable in tests and UI (`L9`).
"""

from typing import Dict, List

from cdss.config import PROJECT_ROOT


def evaluate_fixaih_checklist() -> List[Dict[str, str]]:
    """Verify FIXAIH governance pillars against generated metrics and documentation artifacts.

    Purpose:
        Produces structured audit entries for Data Quality, Transparency, Interpretability,
        Stakeholder Education, Regulatory Compliance, and Continuous Evaluation.
    Why:
        Operationalizes L9 (Alghamdi 2025) without static hard-coded pass flags.

    Args:
        None.

    Returns:
        List of checklist dictionaries containing `pillar`, `status`, and `evidence_path`.

    Raises:
        None.

    Example:
        >>> checks = evaluate_fixaih_checklist()
    """
    m_dir = PROJECT_ROOT / "reports" / "metrics"
    d_dir = PROJECT_ROOT / "docs" / "source"
    return [
        {
            "pillar": "1. Data Quality",
            "status": "VERIFIED" if (m_dir / "missingness_audit.json").exists() else "MISSING",
            "evidence_path": "reports/metrics/missingness_audit.json",
        },
        {
            "pillar": "2. Transparency",
            "status": "VERIFIED" if (m_dir / "calibration_ablation.json").exists() else "MISSING",
            "evidence_path": "reports/metrics/calibration_ablation.json",
        },
        {
            "pillar": "3. Interpretability-by-Design",
            "status": "VERIFIED" if (m_dir / "surrogate_verification.json").exists() else "MISSING",
            "evidence_path": "reports/metrics/surrogate_verification.json",
        },
        {
            "pillar": "4. Stakeholder Education",
            "status": (
                "VERIFIED" if (PROJECT_ROOT / "configs" / "evidence_cards.json").exists() else "MISSING"
            ),
            "evidence_path": "configs/evidence_cards.json",
        },
        {
            "pillar": "5. Regulatory Compliance",
            "status": "VERIFIED" if (d_dir / "09_regulatory_disclaimer.md").exists() else "MISSING",
            "evidence_path": "docs/source/09_regulatory_disclaimer.md",
        },
        {
            "pillar": "6. Continuous Real-World Evaluation",
            "status": "PROSPECTIVE_PENDING",
            "evidence_path": "docs/source/10_open_questions.md",
        },
    ]
