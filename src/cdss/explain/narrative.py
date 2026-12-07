"""Role-projected non-prescriptive explanation narratives (`cdss.explain.narrative`, L7, §9, §4).

Purpose:
    Tailors prediction outputs cleanly for `clinician`, `nurse_chw`, and `patient` audiences.
Why:
    Satisfies L7 stakeholder-appropriate explanation views (Nazar 2026) and §9 no-prescribing rules.
"""

from src.audit.privacy_aspect import project_explanation_by_role

__all__ = ["project_explanation_by_role"]
