"""Offline LIME & Multi-Explainer Cross-Check wrapper (`cdss.explain.lime_engine`, L2, §4).

Purpose:
    Provides LIME perturbation cross-check utilities alongside TreeSHAP agreement evaluation.
Why:
    Satisfies L2 cross-validation requirement (`Ortigossa 2024`) while documenting correlation sensitivity.
"""

from src.models.explain import cross_check_explainers

__all__ = ["cross_check_explainers"]
