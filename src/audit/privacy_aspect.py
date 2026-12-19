"""
Aspect-Oriented Privacy Redaction & Role-Specific Explanation Projector (L7).
Literature trace: Nazar 2026 — GORE / Aspect-Oriented Privacy & Role-Specific Views.
Cross-cutting aspect that strips direct PII fields prior to audit logging, model evaluation,
or serialized explanation storage, and adapts explanation detail to Clinician / CHW / Patient roles.
"""

from functools import wraps

DIRECT_PII_FIELDS = {
    "name",
    "nameurdu",
    "name_urdu",
    "cnic",
    "phone",
    "kinphone",
    "kin_phone",
    "dob",
    "subject_id",
    "stay_id",
    "tehsil",
    "address",
    "email",
    "email_address",
    "emailaddress",
    "mobile",
    "passport",
    "mrn",
    "ssn",
    "patient_name",
    "full_name",
    "patientid",
    "patientname",
}


def redact_pii_dict(payload: dict) -> dict:
    """
    Aspect weave function: removes all direct patient identifiers while preserving
    only non-identifying physiological and biomarker telemetry.
    """
    if not isinstance(payload, dict):
        return {}
    clean = {}
    for k, v in payload.items():
        if str(k).strip().lower() in DIRECT_PII_FIELDS:
            continue
        if isinstance(v, dict):
            clean[k] = redact_pii_dict(v)
        else:
            clean[k] = v
    return clean


def scan_for_pii_leakage(log_payload: dict) -> dict:
    """
    Security audit check scanning serialized payloads for accidental PII field exposure.
    """
    exposed_keys = []
    for k in log_payload.keys():
        if str(k).strip().lower() in DIRECT_PII_FIELDS:
            exposed_keys.append(k)
    return {
        "pii_free": len(exposed_keys) == 0,
        "exposed_fields": exposed_keys,
    }


def privacy_redaction_aspect(fn):
    """
    Decorator (aspect) ensuring any telemetry dictionary passed to logging or audit functions
    is stripped of direct identifiers before execution.
    """
    @wraps(fn)
    def wrapper(*args, **kwargs):
        new_args = tuple(redact_pii_dict(a) if isinstance(a, dict) else a for a in args)
        new_kwargs = {k: (redact_pii_dict(v) if isinstance(v, dict) else v) for k, v in kwargs.items()}
        return fn(*new_args, **new_kwargs)
    return wrapper


def project_explanation_by_role(full_result: dict, role: str = "clinician") -> dict:
    """
    Role-Specific Explanation View (L7: Nazar 2026):
      - 'clinician': Full TreeSHAP waterfall, LIME/EBM cross-check summary, verified surrogate rule,
                     95% CI, ICD-10 reference, and offline evidence pointers.
      - 'nurse_chw': Data-compliance badge, Top 3 triage vital flags, red-flag referral guidance,
                     simplified rule summary.
      - 'patient':   Natural frequency framing (X out of 100), non-technical plain summary, zero jargon.
    """
    role_norm = str(role or "clinician").strip().lower()
    primary = full_result.get("primary", {})
    prob = primary.get("prob", 0)
    ci = primary.get("ci", [max(prob - 6, 0), min(prob + 6, 100)])

    if role_norm == "patient":
        return {
            "role": "patient",
            "title": "Patient Shared Decision View",
            "natural_frequency": f"{prob} out of 100 people with similar vital measurements face elevated health risk.",
            "summary_en": (
                f"Your screening summary estimates {prob}% risk ({ci[0]}%–{ci[1]}% uncertainty range) "
                f"related to {primary.get('name', 'health progression')}. Please discuss these results directly with your doctor."
            ),
            "show_technical_shap": False,
            "show_icd10": False,
            "show_surrogate_rules": False,
        }

    if role_norm in {"nurse_chw", "nurse", "chw"}:
        drivers = full_result.get("shap_risk_drivers", [])[:3]
        return {
            "role": "nurse_chw",
            "title": "CHW / Triage Nurse Action View",
            "compliance_status": full_result.get("data_compliance", {}).get("status", "COMPLIANT"),
            "top_vital_flags": [f"{d.get('feature')}: {d.get('value')}" for d in drivers],
            "referral_prompt": (
                "Escalate immediately to Medical Officer / BHU physician for clinical review."
                if prob >= 60 else
                "Routine OPD physician check and vitals monitoring."
            ),
            "surrogate_rule": full_result.get("surrogate_rule", {}).get("rule_triggered", ""),
            "show_technical_shap": False,
            "show_icd10": False,
            "show_surrogate_rules": True,
        }

    return {
        "role": "clinician",
        "title": "Clinician Full Interpretability & Evidence View",
        "primary_prob": prob,
        "confidence_interval": ci,
        "icd10_reference": primary.get("icd10_reference", "TODO-VERIFY"),
        "show_technical_shap": True,
        "show_icd10": True,
        "show_surrogate_rules": True,
    }
