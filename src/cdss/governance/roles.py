"""Role-based clinical use-cases, PII redaction & view projection (`cdss.governance.roles`, L7, §4, P9).

Purpose:
    Defines canonical role specifications and use-cases (`clinician`, `patient`, `developer_auditor`,
    plus `nurse_chw` compatibility alias) alongside aspect-oriented PII helpers.
Why:
    Separates direct identifiers from clinical logs and restricts explanation disclosures to each
    actor's clinical literacy and audit authorization (`Nazar 2026`).
"""

from typing import Any, Dict, List

from src.audit.privacy_aspect import project_explanation_by_role, redact_pii_dict, scan_for_pii_leakage

ROLE_USE_CASES: Dict[str, Dict[str, Any]] = {
    "clinician": {
        "role_id": "clinician",
        "primary_actors": ["Medical Officer", "Primary Care GP", "BHU Physician"],
        "use_cases": [
            "UC-CL-01: Inspect calibrated disease risk probability alongside 95% confidence bounds.",
            "UC-CL-02: Review top-k TreeSHAP clinical unit attributions and correlated cluster caveats.",
            "UC-CL-03: Verify depth <= 4 IF-THEN surrogate rules and expectation concordance flags.",
            "UC-CL-04: Read cited offline guideline cards marked 'pending clinician review' and record feedback override.",
        ],
        "allowed_fields": [
            "probability_pct",
            "risk_band",
            "top_k_shap_drivers",
            "surrogate_rule_triggered",
            "narrative_en",
            "narrative_ur",
            "evidence_cards",
        ],
    },
    "patient": {
        "role_id": "patient",
        "primary_actors": ["Patient", "Caregiver"],
        "use_cases": [
            "UC-PT-01: View plain-language EN/UR screening risk band without clinical jargon.",
            "UC-PT-02: View natural frequency framing (X out of 100) while hiding numeric lab/SHAP internals.",
        ],
        "allowed_fields": [
            "risk_band_key",
            "risk_band_plain",
            "summary_en",
            "summary_ur",
            "natural_frequency",
        ],
    },
    "developer_auditor": {
        "role_id": "developer_auditor",
        "primary_actors": ["Clinical AI Auditor", "Safety Engineer", "ML Developer"],
        "use_cases": [
            "UC-AU-01: Verify exact TreeSHAP additivity error (<= 1e-6) and surrogate leaf coverage.",
            "UC-AU-02: Verify model SHA-256 hash integrity, config/data provenance hashes, and OOD telemetry.",
            "UC-AU-03: Audit append-only SHA-256 JSONL chain integrity via `verify_chain()`.",
        ],
        "allowed_fields": [
            "model_version",
            "model_family",
            "model_hash",
            "config_sha256",
            "data_sha256",
            "shap_additivity_max_abs_err",
            "ood_status",
        ],
    },
}


def filter_payload_by_role(payload: Dict[str, Any], role: str = "clinician") -> Dict[str, Any]:
    """Enforce role-based explanation disclosure policy across structured CDSS outputs."""
    role_norm = str(role or "clinician").strip().lower()
    if "role_views" in payload and isinstance(payload["role_views"], dict):
        rv = payload["role_views"]
        if role_norm in rv:
            return {
                "role": role_norm,
                "view": dict(rv[role_norm]),
                "disclaimer": payload.get("disclaimer", "RESEARCH PROTOTYPE ONLY (§9)."),
            }
    if role_norm == "developer_auditor":
        return {
            "role": "developer_auditor",
            "model_version": payload.get("model_version", "v2.5.1"),
            "config_sha256": payload.get("config_sha256", ""),
            "data_sha256": payload.get("data_sha256", ""),
            "shap_additivity_max_abs_err": payload.get("shap_additivity_max_abs_err"),
            "audit_entry": payload.get("audit_entry"),
            "show_technical_shap": True,
        }
    return dict(project_explanation_by_role(payload, role=role_norm))


def list_role_use_cases() -> List[Dict[str, Any]]:
    """Return ordered list of formal actor use-cases for GORE traceability."""
    return [dict(ROLE_USE_CASES[k]) for k in ("clinician", "patient", "developer_auditor")]


__all__ = [
    "ROLE_USE_CASES",
    "filter_payload_by_role",
    "list_role_use_cases",
    "project_explanation_by_role",
    "redact_pii_dict",
    "scan_for_pii_leakage",
]
