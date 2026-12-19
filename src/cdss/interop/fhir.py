"""FHIR R4 research RiskAssessment & Bundle serializer + structural validator (`cdss.interop.fhir`, §3.5, P11).

Purpose:
    Serializes de-identified HL7 FHIR R4 `RiskAssessment` resources and document `Bundle` containers
    complete with contained `Observation` key clinical inputs, `basis` references, `probabilityDecimal`,
    HL7 `qualitativeRisk`, SHAP driver extensions, `modelVersion`, and mandatory §9 disclaimer.
Why:
    Demonstrates lightweight offline FHIR R4 interoperability without a live FHIR server; official
    HL7 JSON Schema bundle validation against `data/external/` is marked `TODO-VERIFY` offline.
"""

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Sequence

HL7_RISK_CODE_SYSTEM = "http://terminology.hl7.org/CodeSystem/risk-probability"


def _map_qualitative_risk(prob_0_1: float) -> Dict[str, Any]:
    """Map calibrated probability [0, 1] onto HL7 FHIR R4 `risk-probability` codes."""
    if prob_0_1 >= 0.70:
        code, display = "high", "High likelihood (Critical Band >= 0.70)"
    elif prob_0_1 >= 0.50:
        code, display = "high", "High likelihood (>= 0.50)"
    elif prob_0_1 >= 0.25:
        code, display = "moderate", "Moderate likelihood (0.25-0.49)"
    else:
        code, display = "low", "Low likelihood (< 0.25)"
    return {"coding": [{"system": HL7_RISK_CODE_SYSTEM, "code": code, "display": display}]}


def build_fhir_risk_assessment(
    *,
    patient_id: str,
    diseases: Sequence[Dict[str, Any]],
    key_inputs: Optional[Sequence[Dict[str, Any]]] = None,
    top_shap_drivers: Optional[Sequence[Dict[str, Any]]] = None,
    model_version: str = "v2.5.1",
    disclaimer: str = (
        "Research prototype for educational and decision-support research purposes. Not a medical device. "
        "Not validated for clinical use. It does not diagnose, treat, or replace clinical judgement. "
        "Predictions come from models trained on small, non-Pakistani-primary-care datasets "
        "(see each module's training population) and may be inaccurate for your patient. "
        "Explanations show how the model reached a score, not why the patient is ill."
    ),
) -> Dict[str, Any]:
    """Serialize an offline HL7 FHIR R4 `RiskAssessment` with contained Observations & SHAP extensions."""
    if not str(patient_id).strip():
        raise ValueError("patient_id must be non-empty.")

    contained_obs: List[Dict[str, Any]] = []
    basis_refs: List[Dict[str, str]] = []
    for idx, obs_in in enumerate(key_inputs or [], start=1):
        obs_id = f"obs-{idx}"
        val = obs_in.get("value")
        unit = str(obs_in.get("unit", "unitless"))
        obs_res: Dict[str, Any] = {
            "resourceType": "Observation",
            "id": obs_id,
            "status": "final",
            "code": {"text": str(obs_in.get("feature", f"input_{idx}"))},
            "subject": {"reference": f"Patient/{patient_id}"},
        }
        if isinstance(val, (int, float)):
            obs_res["valueQuantity"] = {"value": round(float(val), 4), "unit": unit}
        else:
            obs_res["valueString"] = str(val)
        contained_obs.append(obs_res)
        basis_refs.append({"reference": f"#{obs_id}"})

    predictions: List[Dict[str, Any]] = []
    for d in diseases:
        raw_p = float(d.get("prob", 0.0))
        prob_dec = round(raw_p / 100.0 if raw_p > 1.0 else raw_p, 4)
        prob_dec = min(max(prob_dec, 0.0), 1.0)
        predictions.append(
            {
                "outcome": {
                    "text": str(d.get("name", "Unknown")),
                    "coding": ([{"display": str(d["icd10_reference"])}] if d.get("icd10_reference") else []),
                },
                "probabilityDecimal": prob_dec,
                "qualitativeRisk": _map_qualitative_risk(prob_dec),
            }
        )

    shap_ext_items = [
        {
            "url": str(drv.get("feature", "driver")),
            "valueDecimal": round(float(drv.get("log_odds_phi", drv.get("shap_attribution", 0.0))), 4),
        }
        for drv in list(top_shap_drivers or [])[:5]
    ]

    resource: Dict[str, Any] = {
        "resourceType": "RiskAssessment",
        "id": f"risk-{patient_id}",
        "status": "final",
        "subject": {"reference": f"Patient/{patient_id}"},
        "occurrenceDateTime": datetime.now(timezone.utc).isoformat(),
        "contained": contained_obs,
        "basis": basis_refs,
        "prediction": predictions,
        "note": [{"text": disclaimer}],
        "extension": [
            {
                "url": "https://cdss.research.local/fhir/StructureDefinition/model-version",
                "valueString": str(model_version),
            },
            {
                "url": "https://cdss.research.local/fhir/StructureDefinition/research-disclaimer",
                "valueString": str(disclaimer),
            },
            {
                "url": "https://cdss.research.local/fhir/StructureDefinition/top-shap-drivers",
                "extension": shap_ext_items,
            },
        ],
    }
    return resource


def build_fhir_risk_bundle(
    patient_id: str,
    sex: str,
    diseases: List[Dict[str, Any]],
    key_inputs: Optional[Sequence[Dict[str, Any]]] = None,
    top_shap_drivers: Optional[Sequence[Dict[str, Any]]] = None,
    model_version: str = "v2.5.1",
) -> Dict[str, Any]:
    """Build a de-identified FHIR R4 `Bundle` containing `Patient` and full `RiskAssessment`."""
    if not patient_id.strip():
        raise ValueError("patient_id must be non-empty.")

    gender_norm = "female" if str(sex).strip().lower() in {"female", "f"} else "male"
    risk_assessment = build_fhir_risk_assessment(
        patient_id=patient_id,
        diseases=diseases,
        key_inputs=key_inputs,
        top_shap_drivers=top_shap_drivers,
        model_version=model_version,
    )
    return {
        "resourceType": "Bundle",
        "id": f"cdss-research-{patient_id}",
        "type": "document",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "meta": {"tag": [{"system": "urn:cdss:research", "code": "NOT-A-MEDICAL-DEVICE"}]},
        "entry": [
            {"resource": {"resourceType": "Patient", "id": patient_id, "gender": gender_norm}},
            {"resource": risk_assessment},
        ],
    }


def validate_fhir_risk_assessment_structure(resource: Dict[str, Any]) -> Dict[str, Any]:
    """Perform structural HL7 FHIR R4 validation checks (`schema file offline -> TODO-VERIFY`)."""
    errors: List[str] = []
    if resource.get("resourceType") != "RiskAssessment":
        errors.append("resourceType must equal 'RiskAssessment'.")
    if resource.get("status") not in {
        "registered",
        "preliminary",
        "final",
        "amended",
        "corrected",
        "cancelled",
        "entered-in-error",
        "unknown",
    }:
        errors.append("Invalid RiskAssessment.status code.")
    preds = resource.get("prediction", [])
    if not isinstance(preds, list) or not preds:
        errors.append("RiskAssessment.prediction must be a non-empty list.")
    else:
        for p in preds:
            pd_val = p.get("probabilityDecimal")
            if not isinstance(pd_val, (int, float)) or not (0.0 <= float(pd_val) <= 1.0):
                errors.append(f"Invalid probabilityDecimal: {pd_val}")
            qr = p.get("qualitativeRisk", {})
            if not qr.get("coding"):
                errors.append("Missing prediction.qualitativeRisk.coding.")
    contained_ids = {f"#{c.get('id')}" for c in resource.get("contained", []) if c.get("id")}
    for ref_obj in resource.get("basis", []):
        if ref_obj.get("reference") not in contained_ids:
            errors.append(f"Basis reference {ref_obj.get('reference')} missing from contained resources.")
    ext_urls = {e.get("url") for e in resource.get("extension", [])}
    for req_url in (
        "https://cdss.research.local/fhir/StructureDefinition/model-version",
        "https://cdss.research.local/fhir/StructureDefinition/research-disclaimer",
        "https://cdss.research.local/fhir/StructureDefinition/top-shap-drivers",
    ):
        if req_url not in ext_urls:
            errors.append(f"Missing required extension: {req_url}")
    return {
        "valid_structure": len(errors) == 0,
        "errors": errors,
        "official_hl7_schema_validation": "TODO-VERIFY (offline default prevents downloading HL7 R4 schema bundle)",
    }


__all__ = [
    "build_fhir_risk_assessment",
    "build_fhir_risk_bundle",
    "validate_fhir_risk_assessment_structure",
]
