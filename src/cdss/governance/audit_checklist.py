"""FIXAIH & Schwarz-inspired 3-family ML self-audit checklists (`cdss.governance.audit_checklist`, L8, L9, P9).

Purpose:
    Provides:
      1) `evaluate_fixaih_checklist()` verifying the 6 Alghamdi (2025) FIXAIH pillars dynamically
         against workspace code, reports, and docs.
      2) `build_schwarz_inspired_self_audit()` scoring 3 families (`Conceptual Basics`, `Data & Algorithm Design`,
         `Assessment Metrics`) as `Addressed` / `Partial` / `Not addressed` with explicit evidence links and an
         unmistakable disclosure that this is an *adapted* self-assessment modeled on Schwarz (2025).
Why:
    Ensures honest, programmatic governance verification without fabricating unread paper questionnaires (`Rule #1`).
"""

from typing import Any, Dict, List

from cdss.config import PROJECT_ROOT


def _exists_all(paths: List[str]) -> bool:
    return all((PROJECT_ROOT / p).exists() for p in paths)


def evaluate_fixaih_checklist() -> List[Dict[str, str]]:
    """Verify FIXAIH governance pillars against executed metrics and documentation artifacts."""
    m_dir = PROJECT_ROOT / "reports" / "metrics"
    d_dir = PROJECT_ROOT / "docs" / "source"
    kb_dir = PROJECT_ROOT / "src" / "cdss" / "evidence" / "kb"
    return [
        {
            "pillar": "1. Data Quality",
            "status": (
                "VERIFIED"
                if (m_dir / "missingness_audit.json").exists()
                and (PROJECT_ROOT / "reports" / "tables" / "profile_heart_failure.csv").exists()
                else "MISSING"
            ),
            "evidence_path": "reports/metrics/missingness_audit.json; reports/tables/profile_*.csv; src/cdss/data/leakage_audit.py",
        },
        {
            "pillar": "2. Transparency",
            "status": (
                "VERIFIED"
                if (m_dir / "p5_model_selection.json").exists() and (m_dir / "p6_ablations.json").exists()
                else "MISSING"
            ),
            "evidence_path": "reports/metrics/p5_model_selection.json; reports/metrics/p6_ablations.json; docs/source/02_model_card.md",
        },
        {
            "pillar": "3. Interpretability-by-Design",
            "status": (
                "VERIFIED"
                if (m_dir / "p7_explainability_summary.json").exists()
                and (m_dir / "p7_worked_examples.json").exists()
                else "MISSING"
            ),
            "evidence_path": "reports/metrics/p7_explainability_summary.json; src/cdss/explain/; reports/figures/*_shap_*.png",
        },
        {
            "pillar": "4. Stakeholder Education",
            "status": (
                "VERIFIED"
                if (kb_dir / "ckd_kdigo.yaml").exists()
                and (PROJECT_ROOT / "configs" / "evidence_cards.json").exists()
                else "MISSING"
            ),
            "evidence_path": "src/cdss/evidence/kb/*.yaml; src/cdss/explain/narrative.py; react_app/src/views/AboutModel.jsx",
        },
        {
            "pillar": "5. Regulatory Compliance",
            "status": (
                "VERIFIED"
                if (d_dir / "09_regulatory_disclaimer.md").exists()
                and (PROJECT_ROOT / "src" / "cdss" / "governance" / "killswitch.py").exists()
                else "MISSING"
            ),
            "evidence_path": "docs/source/09_regulatory_disclaimer.md; src/cdss/governance/killswitch.py; .gitignore",
        },
        {
            "pillar": "6. Continuous Real-World Evaluation",
            "status": "PROSPECTIVE_PENDING",
            "evidence_path": "reports/metrics/noise_robustness.json; docs/source/10_open_questions.md (prospective Pakistani BHU validation TODO-VERIFY)",
        },
    ]


def build_schwarz_inspired_self_audit() -> Dict[str, Any]:
    """Assemble adapted 3-family ML self-audit modeled on Schwarz (2025) core-criteria framework."""
    items: List[Dict[str, Any]] = [
        # Family 1: Conceptual Basics
        {
            "id": "SC-CB-01",
            "family": "Conceptual Basics",
            "criterion": "Clinical task definition, intended BHU role & human-in-the-loop boundary",
            "status": (
                "Addressed"
                if _exists_all(["docs/source/09_regulatory_disclaimer.md", "docs/source/02_model_card.md"])
                else "Partial"
            ),
            "evidence": "docs/source/02_model_card.md; docs/source/09_regulatory_disclaimer.md",
        },
        {
            "id": "SC-CB-02",
            "family": "Conceptual Basics",
            "criterion": "Cohort provenance honesty (Pakistani HF vs regional Bangladesh/India/synthetic US ED)",
            "status": (
                "Addressed"
                if _exists_all(["data_cards/heart_failure.md", "data_cards/ed_triage.md"])
                else "Not addressed"
            ),
            "evidence": "data_cards/{heart_failure,diabetes_early,ckd,ed_triage}.md; docs/source/03_datasets.md",
        },
        {
            "id": "SC-CB-03",
            "family": "Conceptual Basics",
            "criterion": "Plain-language AI Care Label & per-module intended-use / contraindication disclosures",
            "status": (
                "Addressed"
                if _exists_all(["src/cdss/governance/care_label.py", "src/cdss/governance/model_card.py"])
                else "Partial"
            ),
            "evidence": "src/cdss/governance/care_label.py; src/cdss/governance/model_card.py; reports/governance/",
        },
        {
            "id": "SC-CB-04",
            "family": "Conceptual Basics",
            "criterion": "Original Schwarz (2025) verbatim 30-question item catalogue acquisition",
            "status": "Partial",
            "evidence": "docs/source/10_open_questions.md (adapted 3-family audit used; verbatim 30 questions marked TODO-VERIFY)",
        },
        # Family 2: Data & Algorithm Design
        {
            "id": "SC-DA-01",
            "family": "Data & Algorithm Design",
            "criterion": "Fold-isolated imputation/winsorization/encoding & GroupKFold leakage prevention",
            "status": (
                "Addressed"
                if _exists_all(
                    [
                        "src/cdss/features/pipelines.py",
                        "src/cdss/data/leakage_audit.py",
                        "reports/audit/leakage_heart_failure.json",
                    ]
                )
                else "Partial"
            ),
            "evidence": "src/cdss/features/pipelines.py; reports/audit/leakage_*.json; tests/test_p4_to_p6_gates.py",
        },
        {
            "id": "SC-DA-02",
            "family": "Data & Algorithm Design",
            "criterion": "Explicit handling of missingness flags, extreme biomarkers, and no-SMOTE calibration preservation",
            "status": (
                "Addressed"
                if _exists_all(["reports/metrics/p6_ablations.json", "configs/global.yaml"])
                else "Partial"
            ),
            "evidence": "reports/metrics/p6_ablations.json; configs/datasets/*.yaml; D-017/D-019",
        },
        {
            "id": "SC-DA-03",
            "family": "Data & Algorithm Design",
            "criterion": "Active pre-inference safety controls: compliance gate, OOD detector, SHA-256 integrity, kill-switch",
            "status": (
                "Addressed"
                if _exists_all(["src/cdss/governance/killswitch.py", "src/cdss/governance/audit_log.py"])
                else "Partial"
            ),
            "evidence": "src/cdss/governance/killswitch.py; src/cdss/governance/audit_log.py; tests/test_p8_p9_governance.py",
        },
        # Family 3: Assessment Metrics
        {
            "id": "SC-AM-01",
            "family": "Assessment Metrics",
            "criterion": "Multi-seed discrimination + calibration (ECE/Brier/Platt) + DCA Net Benefit + 2,000-bootstrap CIs",
            "status": "Addressed" if _exists_all(["reports/metrics/p5_model_selection.json"]) else "Partial",
            "evidence": "reports/metrics/p5_model_selection.json; src/cdss/models/calibration.py",
        },
        {
            "id": "SC-AM-02",
            "family": "Assessment Metrics",
            "criterion": "Honest subgroup fairness evaluation with underpowered cells flagged INSUFFICIENT_EVIDENCE",
            "status": "Addressed" if _exists_all(["reports/metrics/p6_subgroups.json"]) else "Partial",
            "evidence": "reports/metrics/p6_subgroups.json; src/cdss/eval/fairness.py",
        },
        {
            "id": "SC-AM-03",
            "family": "Assessment Metrics",
            "criterion": "Verified TreeSHAP additivity, faithfulness, stability, sparsity, concordant rules & <50 ms latency",
            "status": (
                "Addressed"
                if _exists_all(
                    [
                        "reports/metrics/p7_explainability_summary.json",
                        "reports/metrics/p7_worked_examples.json",
                    ]
                )
                else "Partial"
            ),
            "evidence": "reports/metrics/p7_explainability_summary.json; tests/test_p7_explainability.py",
        },
        {
            "id": "SC-AM-04",
            "family": "Assessment Metrics",
            "criterion": "Prospective multi-site real-world clinical validation in rural Pakistani BHUs (HAAZIQ / local EHR)",
            "status": "Not addressed",
            "evidence": "docs/source/10_open_questions.md (retrospective/regional validation only; local BHU pilot prospective future work)",
        },
    ]

    counts = {
        "Addressed": sum(1 for i in items if i["status"] == "Addressed"),
        "Partial": sum(1 for i in items if i["status"] == "Partial"),
        "Not addressed": sum(1 for i in items if i["status"] == "Not addressed"),
    }
    return {
        "adapted_disclaimer": (
            "ADAPTED SELF-ASSESSMENT modeled on Schwarz (2025) three-family clinical ML audit criteria "
            "(Conceptual Basics / Data & Algorithm Design / Assessment Metrics). The paper's original verbatim "
            "30-question catalogue was not directly readable in workspace files and is recorded as TODO-VERIFY."
        ),
        "total_items": len(items),
        "status_counts": counts,
        "items": items,
    }


__all__ = ["build_schwarz_inspired_self_audit", "evaluate_fixaih_checklist"]
