"""
Missingness Audit, Leak-Free Feature Filter, and Data-Compliance Gate (L3).
Literature trace: Li 2025 (high-missingness noise) & Nazar 2026 (data-compliance collapse 0.87 -> 0.50).
"""

import os
import json
import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, TransformerMixin

from src.config import CONFIG

PLAUSIBILITY_RANGES = {
    "age": (0.0, 120.0),
    "sys": (40.0, 260.0),
    "sbp": (40.0, 260.0),
    "dia": (20.0, 160.0),
    "dbp": (20.0, 160.0),
    "bp": (20.0, 220.0),
    "hr": (20.0, 240.0),
    "heartrate": (20.0, 240.0),
    "spo2": (40.0, 100.0),
    "o2sat": (40.0, 100.0),
    "rr": (4.0, 60.0),
    "resprate": (4.0, 60.0),
    "creatinine": (0.1, 35.0),
    "sc": (0.1, 35.0),
    "serum_creatinine": (0.1, 35.0),
    "lvef": (5.0, 85.0),
    "ejection_fraction": (5.0, 85.0),
    "fbg": (20.0, 900.0),
    "bgr": (20.0, 900.0),
    "hba1c": (3.0, 20.0),
    "uacr": (0.0, 5000.0),
    "na": (90.0, 180.0),
    "sod": (90.0, 180.0),
    "serum_sodium": (90.0, 180.0),
    "k": (1.5, 10.0),
    "pot": (1.5, 10.0),
    "platelets": (5.0, 1500.0),
    "temp": (90.0, 109.0),
    "temperature": (90.0, 109.0),
}


class MissingnessThresholdFilter(BaseEstimator, TransformerMixin):
    """
    Leak-free feature filter dropping columns whose missingness fraction
    in the training fold exceeds `max_missing_fraction`.
    Fitted strictly inside an sklearn Pipeline on training folds only.
    """

    def __init__(self, max_missing_fraction: float = 0.25):
        self.max_missing_fraction = max_missing_fraction

    def fit(self, X, y=None):
        arr = np.asarray(X, dtype=float)
        missing_frac = np.mean(np.isnan(arr), axis=0)
        self.keep_mask_ = missing_frac <= self.max_missing_fraction
        # Safety: always retain at least 1 feature even under extreme inputs
        if not np.any(self.keep_mask_):
            best_idx = int(np.argmin(missing_frac))
            self.keep_mask_[best_idx] = True
        self.missing_fractions_ = missing_frac
        self.n_features_in_ = arr.shape[1]
        self.n_features_out_ = int(np.sum(self.keep_mask_))
        return self

    def transform(self, X):
        arr = np.asarray(X, dtype=float)
        return arr[:, self.keep_mask_]

    def get_support(self):
        return self.keep_mask_


def check_data_compliance(patient_record: dict, required_fields=None, max_missing_fraction=None):
    """
    Data-Compliance Gate (L3 / L8):
    Verifies minimum clinical telemetry completeness and biological plausibility ranges
    prior to running ML inference.
    """
    if required_fields is None:
        required_fields = ["age", "sys", "dia", "hr", "spo2", "creatinine", "hba1c", "fbg", "lvef"]
    if max_missing_fraction is None:
        max_missing_fraction = CONFIG["missingness_and_compliance"]["max_patient_missing_fraction"]

    missing_fields = []
    out_of_range = []
    warnings = []

    for field in required_fields:
        val = patient_record.get(field)
        if val is None or val == "" or (isinstance(val, float) and np.isnan(val)):
            missing_fields.append(field)

    for key, (low, high) in PLAUSIBILITY_RANGES.items():
        if key in patient_record and patient_record[key] not in (None, ""):
            try:
                fval = float(patient_record[key])
                if np.isnan(fval) or fval < low or fval > high:
                    out_of_range.append({
                        "field": key,
                        "value": fval,
                        "valid_range": [low, high],
                    })
            except (TypeError, ValueError):
                out_of_range.append({
                    "field": key,
                    "value": str(patient_record[key]),
                    "valid_range": [low, high],
                })

    missing_fraction = len(missing_fields) / max(len(required_fields), 1)
    if missing_fields:
        warnings.append(f"Missing {len(missing_fields)}/{len(required_fields)} core clinical fields: {', '.join(missing_fields)}")
    if out_of_range:
        warnings.append(f"Out-of-plausibility values detected for: {', '.join(str(x['field']) for x in out_of_range)}")

    if missing_fraction > max_missing_fraction or len(out_of_range) > 0:
        status = "NON_COMPLIANT_BLOCKED"
        compliant = False
    elif missing_fraction > 0.0:
        status = "PARTIAL_DATA_WARNING"
        compliant = True
    else:
        status = "COMPLIANT"
        compliant = True

    return {
        "compliant": compliant,
        "status": status,
        "missing_fraction": round(float(missing_fraction), 4),
        "missing_fields": missing_fields,
        "out_of_range": out_of_range,
        "warnings": warnings,
    }


def run_missingness_and_correlation_audit(datasets_loaders: dict, out_dir=None):
    """
    Audits exact column-level missingness rates, missingness-target correlations,
    and pairwise Spearman feature correlations (|r| >= 0.70) for L2 and L3.
    """
    if out_dir is None:
        out_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "reports", "metrics"))
    os.makedirs(out_dir, exist_ok=True)

    missing_audit = {}
    corr_audit = {}

    for name, loader_fn in datasets_loaders.items():
        X_clean_df, y, feat_cols = loader_fn()
        n_rows = len(X_clean_df)
        col_report = {}
        high_missing_cols = []

        for col in feat_cols:
            s = pd.to_numeric(X_clean_df[col], errors="coerce")
            null_cnt = int(s.isna().sum())
            null_pct = round(100.0 * null_cnt / n_rows, 2) if n_rows > 0 else 0.0

            # Point-biserial / Pearson correlation of missingness indicator with target
            miss_ind = s.isna().astype(float)
            if miss_ind.std() > 0 and np.std(y) > 0:
                miss_y_corr = round(float(np.corrcoef(miss_ind, y)[0, 1]), 4)
            else:
                miss_y_corr = 0.0

            above_thresh = (null_pct / 100.0) > CONFIG["missingness_and_compliance"]["high_missingness_threshold"]
            if above_thresh:
                high_missing_cols.append(col)

            col_report[col] = {
                "null_count": null_cnt,
                "null_percent": null_pct,
                "missing_target_corr": miss_y_corr,
                "exceeds_25pct_threshold": above_thresh,
            }

        missing_audit[name] = {
            "n_rows": n_rows,
            "n_features": len(feat_cols),
            "threshold_fraction": CONFIG["missingness_and_compliance"]["high_missingness_threshold"],
            "high_missingness_features": high_missing_cols,
            "columns": col_report,
        }

        # L2: Spearman correlation audit across predictors (using pairwise complete obs, no imputation leakage)
        num_df = X_clean_df[feat_cols].apply(pd.to_numeric, errors="coerce")
        corr_matrix = num_df.corr(method="spearman")
        high_corr_pairs = []
        cols = list(corr_matrix.columns)
        for i in range(len(cols)):
            for j in range(i + 1, len(cols)):
                r_val = corr_matrix.iloc[i, j]
                if pd.notna(r_val) and abs(r_val) >= 0.65:
                    high_corr_pairs.append({
                        "feature_a": cols[i],
                        "feature_b": cols[j],
                        "spearman_r": round(float(r_val), 4),
                    })
        high_corr_pairs.sort(key=lambda x: abs(x["spearman_r"]), reverse=True)

        corr_audit[name] = {
            "threshold_abs_r": 0.65,
            "correlated_pairs_count": len(high_corr_pairs),
            "correlated_pairs": high_corr_pairs,
            "implication_note": (
                "Ortigossa 2024 & Chadaga 2024: TreeSHAP (tree_path_dependent) allocates credit along "
                "observed split paths, whereas permutation SHAP assumes feature independence and can "
                "synthesize clinically implausible combinations when features exhibit |r| >= 0.65."
            ),
        }

    with open(os.path.join(out_dir, "missingness_audit.json"), "w", encoding="utf-8") as f:
        json.dump(missing_audit, f, indent=2)
    with open(os.path.join(out_dir, "correlation_audit.json"), "w", encoding="utf-8") as f:
        json.dump(corr_audit, f, indent=2)

    return missing_audit, corr_audit
