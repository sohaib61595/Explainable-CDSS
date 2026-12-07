"""Subgroup bias & parity evaluation wrapper (`cdss.eval.fairness`, L8, §4).

Purpose:
    Re-exports `run_subgroup_bias_audit` quantifying AUC/FNR parity across sex and age strata.
Why:
    Implements L8 bias auditing (`Schwarz 2025`) and flags demographic data unavailability honestly.
"""

from src.audit.robustness_and_bias import run_subgroup_bias_audit

__all__ = ["run_subgroup_bias_audit"]
