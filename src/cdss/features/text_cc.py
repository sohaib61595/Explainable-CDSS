"""Deterministic ED chief-complaint text normalization & train-fold vocabulary (`cdss.features.text_cc`, §3.4, §4).

Purpose:
    Re-exports `normalize_chief_complaint`, `ChiefComplaintTextExtractor`, and `CC_SYNONYM_MAP`.
Why:
    Provides offline, zero-LLM deterministic chief-complaint preprocessing fitted only on train folds (`D-012`).
"""

from src.models.ed_triage_audit import CC_SYNONYM_MAP, ChiefComplaintTextExtractor, normalize_chief_complaint

__all__ = ["CC_SYNONYM_MAP", "ChiefComplaintTextExtractor", "normalize_chief_complaint"]
