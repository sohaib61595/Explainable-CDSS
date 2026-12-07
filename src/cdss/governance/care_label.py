"""Standardized AI Care Label builder (`cdss.governance.care_label`, L8, §4).

Purpose:
    Generates structured Schwarz (2025) AI Care Label payloads enforcing compute/safety disclosures.
Why:
    Surfaces contraindications, CPU footprint, and known failure modes prominently to clinicians (`L8`).
"""

from typing import Any, Dict


def get_ai_care_label(disease_id: str, selected_family: str, is_synthetic: bool = False) -> Dict[str, Any]:
    """Return structured AI Model Care Label dictionary for a condition module.

    Purpose:
        Standardizes safety disclosures embedded inside UI `AboutModel.jsx` and exported JSONs.
    Why:
        Implements Schwarz (2025) model care-labeling recommendations (`L8`).

    Args:
        disease_id: Canonical module key (`"chronic_kidney_disease"`, etc.).
        selected_family: Primary tree family name.
        is_synthetic: Marks synthetic cohorts explicitly per §3.4.

    Returns:
        Care label dictionary covering compute, oversight, prohibited actions, and warnings.

    Raises:
        None.

    Example:
        >>> lbl = get_ai_care_label("pakistan_heart_failure", "CatBoost")
    """
    return {
        "disease_id": disease_id,
        "selected_family": selected_family,
        "hardware_requirement": "CPU-only commodity laptop (< 1 ms/patient; zero GPU/cloud API)",
        "is_synthetic_cohort": bool(is_synthetic),
        "oversampling_policy": "No default SMOTE (preserves probability calibration)",
        "human_in_the_loop": "Clinician weighs risk + SHAP + guideline cards (§9)",
        "prohibited_uses": [
            "Autonomous clinical diagnosis",
            "Medication prescribing or dosing",
            "Replacing emergency bedside triage examination",
        ],
    }
