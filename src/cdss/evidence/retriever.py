"""Offline hybrid BM25 + TF-IDF evidence retriever wrapper (`cdss.evidence.retriever`, L5, §4).

Purpose:
    Re-exports `OfflineEvidenceRetriever` over curated local evidence cards.
Why:
    Maps SHAP drivers to non-prescriptive guideline citations completely offline (`D-007`).
"""

from src.evidence.retriever import OfflineEvidenceRetriever

__all__ = ["OfflineEvidenceRetriever"]
