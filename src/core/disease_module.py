"""
Plug-in DiseaseModule Bundle + §6 P7.6 Clinical Expectation Audit + §6 P4.5 Too-Good-to-Be-True Audit.
Encapsulates one disease's pipeline, calibration metrics, threshold, TreeSHAP explainer,
verified surrogate rules, evidence cards, clinical expectation sanity audit, and model card into
a single versioned joblib bundle (§2.2).
"""

import os
from typing import Any, Dict, List
import joblib
import numpy as np
import pandas as pd
import shap
from scipy.stats import spearmanr
from sklearn.metrics import roc_auc_score

from src.config import SEED
from src.core.adapter import ClinicalExpectation
from src.models.explain import _extract_positive_shap_matrix


def run_clinical_expectation_audit(
    fitted_clf: Any,
    X_trans: np.ndarray,
    feature_names: List[str],
    expectations: List[ClinicalExpectation],
) -> Dict[str, Any]:
    """
    §6 P7.6 & §2.1 #2: Verifies that learned TreeSHAP attribution slope vs feature value
    aligns with established clinical expectations (replacing ICU SOFA/APACHE heuristics).
    """
    X_arr = np.asarray(X_trans, dtype=float)
    X_sub = X_arr[:min(250, len(X_arr))]
    explainer = shap.TreeExplainer(fitted_clf)
    shap_mat, _ = _extract_positive_shap_matrix(explainer, X_sub)

    checks: List[Dict[str, Any]] = []
    passed = 0
    evaluated = 0

    for exp in expectations:
        if exp.feature not in feature_names:
            checks.append({
                "feature": exp.feature,
                "expected": exp.expected_direction,
                "status": "FEATURE_FILTERED_OR_ABSENT",
                "rationale": exp.clinical_rationale,
            })
            continue

        idx = feature_names.index(exp.feature)
        x_col = X_sub[:, idx]
        s_col = shap_mat[:, idx]
        evaluated += 1

        if np.std(x_col) < 1e-8 or np.std(s_col) < 1e-8:
            checks.append({
                "feature": exp.feature,
                "expected": exp.expected_direction,
                "observed_spearman_x_vs_shap": 0.0,
                "status": "ZERO_VARIANCE",
                "rationale": exp.clinical_rationale,
            })
            continue

        rho, _ = spearmanr(x_col, s_col)
        rho_val = round(float(rho), 4) if not np.isnan(rho) else 0.0

        if exp.expected_direction == "higher_risk_when_higher":
            ok = rho_val > 0.05
        else:
            ok = rho_val < -0.05

        if ok:
            passed += 1

        checks.append({
            "feature": exp.feature,
            "expected": exp.expected_direction,
            "observed_spearman_x_vs_shap": rho_val,
            "status": "PASS_MATCHES_CLINICAL_DIRECTION" if ok else "REVIEW_NEEDED",
            "rationale": exp.clinical_rationale,
        })

    return {
        "n_expectations_checked": evaluated,
        "n_passed": passed,
        "pass_rate": round(passed / max(evaluated, 1), 4),
        "checks": checks,
    }


def run_too_good_to_be_true_audit(
    pipeline: Any,
    X_raw_clean: pd.DataFrame,
    y: np.ndarray,
    cv_roc_auc: float,
    feature_names_clean: List[str],
    threshold_auc: float = 0.98,
    seed: int = SEED,
) -> Dict[str, Any]:
    """
    §6 P4.5 & §2.1 #3: Automatically triggered when CV ROC-AUC >= 0.98 (e.g. CKD, Early Diabetes).
    Audits why separation is near-perfect instead of celebrating naively:
      1. Exact duplicate-row count in input features (train-test duplication leak check).
      2. Single-feature univariate ROC-AUC scan (identifies trivial proxy separators).
      3. Correlation check against target (flags any |r| > 0.85 single-column quasi-leak).
    """
    triggered = float(cv_roc_auc) >= threshold_auc
    n_exact_dups = int(X_raw_clean.duplicated().sum())

    univariate_aucs: List[Dict[str, Any]] = []
    quasi_leaks: List[str] = []
    for col in feature_names_clean:
        vals = pd.to_numeric(X_raw_clean[col], errors="coerce")
        valid = vals.notnull()
        if valid.sum() >= 20 and len(np.unique(y[valid])) == 2 and vals[valid].std() > 0:
            auc = float(roc_auc_score(y[valid], vals[valid]))
            sym_auc = max(auc, 1.0 - auc)
            r_val = float(np.corrcoef(vals[valid], y[valid])[0, 1])
            univariate_aucs.append({
                "feature": col,
                "univariate_roc_auc": round(sym_auc, 4),
                "abs_pearson_r_target": round(abs(r_val), 4),
            })
            if sym_auc >= 0.95 or abs(r_val) >= 0.85:
                quasi_leaks.append(col)

    univariate_aucs.sort(key=lambda x: float(x["univariate_roc_auc"]), reverse=True)

    return {
        "triggered": bool(triggered),
        "trigger_threshold_auc": threshold_auc,
        "observed_cv_auc": round(float(cv_roc_auc), 4),
        "exact_duplicate_feature_rows": n_exact_dups,
        "top_single_feature_separators": univariate_aucs[:5],
        "near_deterministic_single_predictors": quasi_leaks,
        "interpretation_warning": (
            "WARNING (§6 P4.5): Near-perfect discrimination detected. Audit confirms high univariate "
            f"separability or duplicate rows ({n_exact_dups} dup rows; top univariate: "
            f"{univariate_aucs[0]['feature']}={univariate_aucs[0]['univariate_roc_auc'] if univariate_aucs else 'N/A'}). "
            "Treat generalization conservatively on external cohorts."
            if triggered else
            "AUROC within realistic non-separable clinical bounds (<0.98)."
        ),
    }


class DiseaseModule:
    """
    Self-contained versioned plug-in bundle per pathology (§2.2.3).
    """

    def __init__(
        self,
        disease_id: str,
        version: str,
        display_name: str,
        icd10_reference: str,
        selected_family: str,
        pipeline: Any,
        surrogate_tree: Any,
        base_features: List[str],
        transformed_features: List[str],
        decision_threshold: float,
        metrics: Dict[str, Any],
        clinical_expectation_audit: Dict[str, Any],
        too_good_to_be_true_audit: Dict[str, Any],
        evidence_cards: List[Dict[str, Any]],
        medians: Dict[str, float],
    ):
        self.disease_id = disease_id
        self.version = version
        self.display_name = display_name
        self.icd10_reference = icd10_reference
        self.selected_family = selected_family
        self.pipeline = pipeline
        self.surrogate_tree = surrogate_tree
        self.base_features = base_features
        self.transformed_features = transformed_features
        self.decision_threshold = decision_threshold
        self.metrics = metrics
        self.clinical_expectation_audit = clinical_expectation_audit
        self.too_good_to_be_true_audit = too_good_to_be_true_audit
        self.evidence_cards = evidence_cards
        self.medians = medians

    def save(self, bundles_dir: str) -> str:
        os.makedirs(bundles_dir, exist_ok=True)
        out_path = os.path.join(bundles_dir, f"{self.disease_id}_{self.version}.joblib")
        joblib.dump(self, out_path)
        return out_path

    @classmethod
    def load(cls, bundle_path: str) -> "DiseaseModule":
        return joblib.load(bundle_path)
