"""FHIR R4 research RiskAssessment Bundle exporter (`cdss.interop.fhir`, §3.5, §4).

Purpose:
    Generates de-identified HL7 FHIR R4 JSON `Bundle` exports from CDSS predictions.
Why:
    Demonstrates realistic primary-care EHR exchange without exposing direct patient PII (`Rule #10`).
"""

from datetime import datetime, timezone
from typing import Any, Dict, List


def build_fhir_risk_bundle(patient_id: str, sex: str, diseases: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Build a de-identified FHIR R4 `Bundle` containing `Patient` and `RiskAssessment` resources.

    Purpose:
        Provides backend-parity FHIR R4 Bundle generation for unit tests and CLI/export pipelines.
    Why:
        Supports §3.5 FHIR realism testing while carrying mandatory §9 `NOT-A-MEDICAL-DEVICE` metadata tags.

    Args:
        patient_id: Non-identifying simulation or EHR encounter key.
        sex: Patient gender string (`"male"`/`"female"`).
        diseases: List of disease prediction dictionaries (`name`, `prob`, optional `icd10_reference`).

    Returns:
        HL7 FHIR R4 Bundle dictionary (`resourceType == "Bundle"`).

    Raises:
        ValueError: If `patient_id` is empty.

    Example:
        >>> b = build_fhir_risk_bundle("SIM-001", "male", [{"name": "CKD", "prob": 82, "icd10_reference": "N18.9"}])
    """
    if not patient_id.strip():
        raise ValueError("patient_id must be non-empty.")

    gender_norm = "female" if str(sex).strip().lower() in {"female", "f"} else "male"
    return {
        "resourceType": "Bundle",
        "id": f"cdss-research-{patient_id}",
        "type": "document",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "meta": {"tag": [{"system": "urn:cdss:research", "code": "NOT-A-MEDICAL-DEVICE"}]},
        "entry": [
            {"resource": {"resourceType": "Patient", "id": patient_id, "gender": gender_norm}},
            {
                "resource": {
                    "resourceType": "RiskAssessment",
                    "status": "final",
                    "subject": {"reference": f"Patient/{patient_id}"},
                    "prediction": [
                        {
                            "outcome": {
                                "text": d.get("name", "Unknown"),
                                "coding": (
                                    [{"display": d["icd10_reference"]}] if d.get("icd10_reference") else []
                                ),
                            },
                            "probabilityDecimal": round(float(d.get("prob", 0)) / 100.0, 4),
                        }
                        for d in diseases
                    ],
                }
            },
        ],
    }
