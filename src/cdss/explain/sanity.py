"""Clinical expectation direction sanity & concordance auditor (`cdss.explain.sanity`, §2.1 #2, §6 P7.6, P7).

Purpose:
    Tests adapter-defined clinical expectations against observed TreeSHAP value-vs-feature Spearman
    directionality. Reports concordance % honestly and flags mismatches (`REVIEW_NEEDED`) for clinician
    review without censoring or auto-'fixing' them.
"""

from typing import Any, Dict, Sequence

import numpy as np

from src.core.adapter import ClinicalExpectation
from src.core.disease_module import run_clinical_expectation_audit


def evaluate_expectation_concordance(
    fitted_clf: Any,
    X_trans: np.ndarray,
    feature_names: Sequence[str],
    expectations: Sequence[ClinicalExpectation],
) -> Dict[str, Any]:
    """Execute clinical expectation audit and expose explicit `concordance_pct` & flagged reviews."""
    res = run_clinical_expectation_audit(
        fitted_clf=fitted_clf,
        X_trans=X_trans,
        feature_names=list(feature_names),
        expectations=list(expectations),
    )
    concordance_pct = round(100.0 * float(res.get("pass_rate", 0.0)), 2)
    flagged = [
        c["feature"] for c in res.get("checks", []) if c.get("status") != "PASS_MATCHES_CLINICAL_DIRECTION"
    ]
    res["concordance_pct"] = concordance_pct
    res["flagged_for_clinician_review"] = flagged
    return res


__all__ = ["evaluate_expectation_concordance", "run_clinical_expectation_audit"]
