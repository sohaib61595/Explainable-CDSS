"""Subgroup performance & statistical-power fairness auditing (`cdss.eval.fairness`, L8, §4, P6).

Purpose:
    Evaluates OOF predictions across sex and age strata (`<45`, `45-64`, `>=65`) reporting exact
    sample size `n`, event counts, AUC + widened bootstrap CIs, Brier, and sensitivity, while
    explicitly reporting `'INSUFFICIENT_EVIDENCE'` when `n < 30` or class support `< 10`.
Why:
    Prevents spurious fairness conclusions from small subgroup cell counts (`§6 P6`).
"""

from typing import Any, Dict

import numpy as np
import pandas as pd
from sklearn.metrics import brier_score_loss, recall_score, roc_auc_score

from cdss.eval.bootstrap import bootstrap_percentile_ci
from src.audit.robustness_and_bias import run_subgroup_bias_audit


def _eval_slice(
    name: str, mask: np.ndarray, y: np.ndarray, probs: np.ndarray, n_boot: int, seed: int
) -> Dict[str, Any]:
    y_sub = np.asarray(y[mask], dtype=int)
    p_sub = np.asarray(probs[mask], dtype=float)
    n = int(len(y_sub))
    n_pos = int(np.sum(y_sub == 1))
    n_neg = int(np.sum(y_sub == 0))

    if n < 30 or n_pos < 10 or n_neg < 10:
        auc_val = (
            round(float(roc_auc_score(y_sub, p_sub)), 4) if (n >= 4 and n_pos >= 1 and n_neg >= 1) else None
        )
        return {
            "subgroup": name,
            "n_samples": n,
            "n_positives": n_pos,
            "n_negatives": n_neg,
            "roc_auc": auc_val,
            "status": "INSUFFICIENT_EVIDENCE",
            "note": f"n={n} (<30) or minority class count={min(n_pos, n_neg)} (<10): insufficient power to claim parity or disparity.",
        }

    ci = bootstrap_percentile_ci(
        y_sub, p_sub, lambda yt, yp: float(roc_auc_score(yt, yp)), n_boot=n_boot, seed=seed
    )
    preds = (p_sub >= 0.5).astype(int)
    return {
        "subgroup": name,
        "n_samples": n,
        "n_positives": n_pos,
        "n_negatives": n_neg,
        "roc_auc": ci["estimate"],
        "roc_auc_95ci": [ci["ci_low"], ci["ci_high"]],
        "brier_score": round(float(brier_score_loss(y_sub, p_sub)), 4),
        "sensitivity": round(float(recall_score(y_sub, preds, zero_division=0)), 4),
        "status": "SUFFICIENT_POWER_FOR_REPORT",
    }


def evaluate_subgroups_honestly(
    dataset_key: str,
    X_df: pd.DataFrame,
    y: np.ndarray,
    oof_probs: np.ndarray,
    n_boot: int = 500,
    seed: int = 42,
) -> Dict[str, Any]:
    """Evaluate sex and age-band subgroups cleanly, flagging low-N cells as insufficient evidence."""
    cols = {str(c).lower(): c for c in X_df.columns}
    subgroups: Dict[str, Any] = {}

    sex_col = cols.get("sex") or cols.get("gender")
    if sex_col is not None:
        raw_sex = X_df[sex_col].astype(str).str.strip().str.lower()
        # Support 1/0 (Heart Failure UCI: 1=Male, 0=Female) and string representations
        is_female = raw_sex.isin({"0", "0.0", "female", "f"})
        is_male = raw_sex.isin({"1", "1.0", "male", "m"})
        subgroups["sex_female"] = _eval_slice("sex=Female", is_female.to_numpy(), y, oof_probs, n_boot, seed)
        subgroups["sex_male"] = _eval_slice("sex=Male", is_male.to_numpy(), y, oof_probs, n_boot, seed)
    else:
        subgroups["sex_unavailable"] = {
            "status": "INSUFFICIENT_EVIDENCE",
            "note": f"No biological sex column exists in '{dataset_key}' (§3.3e/§3.4).",
        }

    age_col = cols.get("age")
    if age_col is not None:
        ages = pd.to_numeric(X_df[age_col], errors="coerce")
        subgroups["age_lt_45"] = _eval_slice("age<45", (ages < 45).to_numpy(), y, oof_probs, n_boot, seed)
        subgroups["age_45_64"] = _eval_slice(
            "45<=age<65", ((ages >= 45) & (ages < 65)).to_numpy(), y, oof_probs, n_boot, seed
        )
        subgroups["age_ge_65"] = _eval_slice("age>=65", (ages >= 65).to_numpy(), y, oof_probs, n_boot, seed)
    else:
        subgroups["age_unavailable"] = {
            "status": "INSUFFICIENT_EVIDENCE",
            "note": f"No age column exists in '{dataset_key}' triage extract.",
        }

    return {
        "dataset_key": dataset_key,
        "total_n": int(len(y)),
        "subgroups": subgroups,
    }


__all__ = ["evaluate_subgroups_honestly", "run_subgroup_bias_audit"]
