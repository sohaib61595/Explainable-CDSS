"""Engineered Explainability Rate (ER) & Security Rate (SR) proxies (`cdss.governance.requirements`, L7, §4).

Purpose:
    Re-exports `compute_er_sr_proxies` operationalizing Nazar (2026) GORE metrics.
Why:
    Measures empirical ER/SR compliance programmatically from verified artifacts.
"""

from src.audit.governance_metrics import compute_er_sr_proxies

__all__ = ["compute_er_sr_proxies"]
