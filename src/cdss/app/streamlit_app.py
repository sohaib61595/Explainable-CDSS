"""Optional lightweight Streamlit entrypoint (`cdss.app.streamlit_app`, §2.3 vs `D-008`).

Purpose:
    Documents and exposes a minimal Streamlit bridge while noting the production desktop UI is
    the React + FastAPI + PyWebView standalone `.exe` built per User Request #3 (`D-008`).
Why:
    Preserves §4 path compatibility without duplicating UI components or importing heavy optional deps at import time.
"""

from typing import Any, Dict

from cdss.app.pages import run_patient_assessment


def build_streamlit_view_model(patient_payload: Dict[str, Any], lang: str = "en") -> Dict[str, Any]:
    """Construct pure serializable view-model dictionary for Streamlit or CLI consumers.

    Purpose:
        Validates assessment orchestration cleanly without requiring a live Streamlit server during tests.
    Why:
        Maintains headless unit testability (`>= 85%` coverage) with zero network dependencies.

    Args:
        patient_payload: Intake clinical dict.
        lang: `"en"` or `"ur"`.

    Returns:
        Full CDSS evaluation payload ready for display.

    Raises:
        ValueError: If `lang` is unsupported.

    Example:
        >>> # vm = build_streamlit_view_model({"age": 58, "creatinine": 1.8})
        >>> pass
    """
    return run_patient_assessment(patient_payload, lang=lang)
