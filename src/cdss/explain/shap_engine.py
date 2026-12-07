"""Deterministic TreeSHAP attribution engine (`cdss.explain.shap_engine`, L2, §4).

Purpose:
    Re-exports global & instance-level deterministic TreeSHAP attributions cleanly.
Why:
    Serves exact, fast polynomial-time TreeSHAP on GBDT pipelines as primary explainer (L2).
"""

from src.models.explain import compute_global_shap, explain_patient_instance, save_shap_beeswarm_plot

__all__ = ["compute_global_shap", "explain_patient_instance", "save_shap_beeswarm_plot"]
