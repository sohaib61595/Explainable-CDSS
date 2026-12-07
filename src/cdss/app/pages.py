"""Inference page controller shared between UI backends (`cdss.app.pages`, §4).

Purpose:
    Invokes the verified local CDSS prediction engine cleanly with disclaimer metadata attached.
Why:
    Decouples business inference logic from UI rendering (`react_app` or optional `streamlit`).
"""

from typing import Any, Dict

from cdss.app.components import load_i18n_bundle
from ml_pipeline.cdss_engine import predict_patient


def run_patient_assessment(patient_payload: Dict[str, Any], lang: str = "en") -> Dict[str, Any]:
    """Run leak-free multi-disease inference and attach localized §9 regulatory metadata.

    Purpose:
        Provides a UI-agnostic assessment entry point returning risk bands, SHAP drivers, rules, and evidence.
    Why:
        Shared cleanly across FastAPI desktop mode (`D-008`) and optional Streamlit fallback (`D-016`).

    Args:
        patient_payload: Clinical vitals, labs, symptom flags, and role settings.
        lang: Localization bundle key (`"en"` or `"ur"`).

    Returns:
        Prediction dictionary augmented with `i18n_bundle`.

    Raises:
        ValueError: If `lang` is invalid.

    Example:
        >>> # out = run_patient_assessment({"age": 58, "creatinine": 1.8, "lvef": 35})
        >>> pass
    """
    i18n = load_i18n_bundle(lang)
    result = predict_patient(patient_payload)
    result["i18n_bundle"] = i18n
    return result
