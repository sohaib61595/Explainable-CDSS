"""Privacy-by-aspect PII redaction & role projection (`cdss.governance.roles`, L7, §4).

Purpose:
    Re-exports `redact_pii_dict`, `scan_for_pii_leakage`, and `project_explanation_by_role`.
Why:
    Separates direct identifiers from clinical logs and projects clinician/CHW/patient views (`Nazar 2026`).
"""

from src.audit.privacy_aspect import project_explanation_by_role, redact_pii_dict, scan_for_pii_leakage

__all__ = ["redact_pii_dict", "scan_for_pii_leakage", "project_explanation_by_role"]
