"""Clinical expectation direction sanity verifier (`cdss.explain.sanity`, §2.1 #2, §6 P7.6, §4).

Purpose:
    Re-exports `run_clinical_expectation_audit` verifying SHAP vs feature directionality.
Why:
    Replaces SOFA/APACHE heuristics with per-disease clinical expectation verification (`D-002`).
"""

from src.core.disease_module import run_clinical_expectation_audit

__all__ = ["run_clinical_expectation_audit"]
