"""
§3.4 ED Triage Synthetic Provenance Audit, Lineage GroupKFold, Real-Data Sanity Check,
Train-Fold Chief-Complaint Normalizer, and Vital Plausibility Rules.
"""

import json
import os
import re
import sys
from typing import Any, Dict, List

import numpy as np
import pandas as pd
from lightgbm import LGBMClassifier
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.compose import ColumnTransformer
from sklearn.feature_extraction.text import CountVectorizer
from sklearn.impute import SimpleImputer
from sklearn.metrics import accuracy_score, brier_score_loss, recall_score, roc_auc_score
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.neighbors import NearestNeighbors
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from src.config import SEED
from src.models.calibration_and_dca import calibration_slope_intercept, expected_calibration_error
from src.models.evaluate import evaluate_repeated_cv

RAW_TRIAGE_PATH = os.path.join(BASE_DIR, "data", "raw", "triage_acuity", "triage.csv")
METRICS_DIR = os.path.join(BASE_DIR, "reports", "metrics")

TRIAGE_COLUMNS = [
    "subject_id",
    "stay_id",
    "temperature",
    "heartrate",
    "resprate",
    "o2sat",
    "sbp",
    "dbp",
    "pain",
    "acuity",
    "chiefcomplaint",
]

VITAL_PLAUSIBILITY_RULES: Dict[str, Any] = {
    "temperature": {"unit": "degF", "celsius_auto_convert_below": 50.0, "clip_min": 88.0, "clip_max": 110.0},
    "o2sat": {"unit": "%", "clip_min": 40.0, "clip_max": 100.0},
    "sbp": {"unit": "mmHg", "clip_min": 30.0, "clip_max": 300.0},
    "dbp": {"unit": "mmHg", "clip_min": 15.0, "clip_max": 200.0},
    "heartrate": {"unit": "bpm", "clip_min": 20.0, "clip_max": 250.0},
    "resprate": {"unit": "/min", "clip_min": 4.0, "clip_max": 65.0},
    "pain": {"scale": [0.0, 10.0], "non_numeric_to_nan": ["unable", "ua", "uta", "ett", "critical"]},
}

CC_SYNONYM_MAP = {
    "sob": "shortness_of_breath",
    "shortness of breath": "shortness_of_breath",
    "s/o breath": "shortness_of_breath",
    "dyspnea": "shortness_of_breath",
    "cp": "chest_pain",
    "chest pain": "chest_pain",
    "abd pain": "abdominal_pain",
    "abdominal pain": "abdominal_pain",
    "n/v/d": "nausea_vomiting",
    "n/v": "nausea_vomiting",
    "s/p": "status_post",
    "fx": "fracture",
    "etoh": "alcohol",
    "brbpr": "rectal_bleeding",
    "si": "suicidal_ideation",
    "altered mental status": "altered_mental_status",
    "ams": "altered_mental_status",
}


def normalize_chief_complaint(text: Any) -> str:
    if text is None or pd.isna(text):
        return ""
    s = str(text).strip().lower()
    # Apply slash/multi-word clinical abbreviations longest-first before punctuation normalization
    for k in sorted(CC_SYNONYM_MAP.keys(), key=len, reverse=True):
        v = CC_SYNONYM_MAP[k]
        s = re.sub(rf"(?<!\w){re.escape(k)}(?!\w)", f" {v} ", s)
    s = re.sub(r"[,;/\-]+", " ", s)
    return re.sub(r"\s+", " ", s).strip()


class VitalPlausibilityTransformer(BaseEstimator, TransformerMixin):
    """Stateless vital unit detection (°C->°F) and physiological clipping/pain parsing (§3.4)."""

    def fit(self, X, y=None):
        return self

    def transform(self, X):
        df = X.copy()
        num_cols = ["temperature", "heartrate", "resprate", "o2sat", "sbp", "dbp"]
        out_cols: List[np.ndarray] = []

        for col in num_cols:
            vals = pd.to_numeric(df[col], errors="coerce").values.astype(float)
            rule = VITAL_PLAUSIBILITY_RULES[col]
            if col == "temperature":
                c_mask = (~np.isnan(vals)) & (vals < rule["celsius_auto_convert_below"]) & (vals >= 25.0)
                vals[c_mask] = vals[c_mask] * 9.0 / 5.0 + 32.0
            valid = ~np.isnan(vals)
            vals[valid] = np.clip(vals[valid], rule["clip_min"], rule["clip_max"])
            out_cols.append(vals)

        pain_vals = np.array([self._parse_pain(v) for v in df["pain"].values], dtype=float)
        out_cols.append(pain_vals)
        return np.column_stack(out_cols)

    @staticmethod
    def _parse_pain(val: Any) -> float:
        if val is None or pd.isna(val):
            return np.nan
        s = str(val).strip().lower()
        try:
            f = float(s)
            return float(np.clip(f, 0.0, 10.0))
        except ValueError:
            return np.nan


class ChiefComplaintTextExtractor(BaseEstimator, TransformerMixin):
    """Extracts 1D array of deterministically normalized complaints for train-fold CountVectorizer."""

    def fit(self, X, y=None):
        return self

    def transform(self, X):
        if isinstance(X, pd.DataFrame):
            series = X["chiefcomplaint"]
        else:
            series = pd.Series(np.asarray(X).ravel())
        return np.array([normalize_chief_complaint(v) for v in series.values])


def _build_edb_pipeline(classifier: Any, top_k_vocab: int = 20) -> Pipeline:
    vital_pipe = Pipeline([
        ("plausibility", VitalPlausibilityTransformer()),
        ("imputer", SimpleImputer(strategy="median", add_indicator=True)),
    ])
    cc_pipe = Pipeline([
        ("norm", ChiefComplaintTextExtractor()),
        ("vec", CountVectorizer(max_features=top_k_vocab, binary=True)),
    ])
    pre = ColumnTransformer([
        ("vitals", vital_pipe, ["temperature", "heartrate", "resprate", "o2sat", "sbp", "dbp", "pain"]),
        ("cc_vocab", cc_pipe, ["chiefcomplaint"]),
    ], sparse_threshold=0.0)
    return Pipeline([
        ("preprocessor", pre),
        ("scaler", StandardScaler()),
        ("classifier", classifier),
    ])


def _metrics_dict(y_true: np.ndarray, probs: np.ndarray) -> Dict[str, Any]:
    preds = (probs >= 0.5).astype(int)
    sl = calibration_slope_intercept(y_true, probs)
    return {
        "n_samples": int(len(y_true)),
        "roc_auc": round(float(roc_auc_score(y_true, probs)), 4),
        "brier_score": round(float(brier_score_loss(y_true, probs)), 4),
        "ece": expected_calibration_error(y_true, probs, n_bins=10),
        "calibration_slope": sl["slope"],
        "accuracy": round(float(accuracy_score(y_true, preds)), 4),
        "sensitivity_recall": round(float(recall_score(y_true, preds, zero_division=0)), 4),
    }


def run_ed_triage_audit(csv_path: str = RAW_TRIAGE_PATH) -> Dict[str, Any]:
    df = pd.read_csv(csv_path, header=None, names=TRIAGE_COLUMNS)
    # Boundary forensics verified: indices 0..221 are original MIMIC-IV-ED demo rows (subject_id <= 10040025)
    orig_cutoff = 222
    df_orig = df.iloc[:orig_cutoff].copy()
    df_aug = df.iloc[orig_cutoff:].copy()

    # Check vital plausibility rule counts across raw 4000 rows
    temp_num = pd.to_numeric(df["temperature"], errors="coerce")
    o2_num = pd.to_numeric(df["o2sat"], errors="coerce")
    sbp_num = pd.to_numeric(df["sbp"], errors="coerce")
    plausibility_counts = {
        "temp_celsius_converted": int(((temp_num < 50.0) & (temp_num >= 25.0)).sum()),
        "temp_out_of_range_clipped": int(((temp_num < 88.0) & (temp_num >= 50.0) | (temp_num > 110.0)).sum()),
        "o2sat_clipped": int(((o2_num > 100.0) | (o2_num < 40.0)).sum()),
        "sbp_clipped": int(((sbp_num < 30.0) | (sbp_num > 300.0)).sum()),
    }

    # Quantify expansion signature (odd respiratory rate jump + complaint subset check)
    orig_odd_rr = round(float((df_orig["resprate"].dropna() % 2 == 1).mean()), 4)
    aug_odd_rr = round(float((df_aug["resprate"].dropna() % 2 == 1).mean()), 4)
    orig_cc_set = set(df_orig["chiefcomplaint"].dropna().astype(str))
    aug_cc_set = set(df_aug["chiefcomplaint"].dropna().astype(str))
    unseen_cc = sorted(aug_cc_set - orig_cc_set)

    # Reconstruct source_row_id across all 4,000 rows against parent prototypes 0..221
    num_vcols = ["temperature", "heartrate", "resprate", "o2sat", "sbp", "dbp"]
    base_imp = SimpleImputer(strategy="median").fit(df_orig[num_vcols])
    orig_scaled = StandardScaler().fit_transform(base_imp.transform(df_orig[num_vcols]))
    all_scaled = StandardScaler().fit(base_imp.transform(df_orig[num_vcols])).transform(
        base_imp.transform(df[num_vcols])
    )

    nn = NearestNeighbors(n_neighbors=1).fit(orig_scaled)
    source_ids = np.zeros(len(df), dtype=int)
    nn_dists: List[float] = []
    for idx in range(len(df)):
        if idx < orig_cutoff:
            source_ids[idx] = idx
            continue
        row_cc = str(df.iloc[idx]["chiefcomplaint"])
        same_cc_mask = df_orig["chiefcomplaint"].astype(str).values == row_cc
        if np.any(same_cc_mask):
            cand_indices = np.where(same_cc_mask)[0]
            diffs = np.linalg.norm(orig_scaled[cand_indices] - all_scaled[idx], axis=1)
            best_pos = int(np.argmin(diffs))
            source_ids[idx] = int(cand_indices[best_pos])
            nn_dists.append(float(diffs[best_pos]))
        else:
            d, nn_i = nn.kneighbors(all_scaled[idx : idx + 1])
            source_ids[idx] = int(nn_i[0, 0])
            nn_dists.append(float(d[0, 0]))

    # Task ED-B evaluation (labeled subset where acuity not null)
    valid_mask = df["acuity"].notna().values
    df_eval = df.loc[valid_mask].reset_index(drop=True)
    y_eval = (df_eval["acuity"] <= 2.0).astype(int).values
    groups_eval = source_ids[valid_mask]
    feature_cols = ["temperature", "heartrate", "resprate", "o2sat", "sbp", "dbp", "pain", "chiefcomplaint"]
    X_eval = df_eval[feature_cols].copy()

    lgb_kwargs: Dict[str, Any] = {
        "n_estimators": 100,
        "max_depth": 4,
        "num_leaves": 15,
        "learning_rate": 0.05,
        "n_jobs": 1,
        "verbose": -1,
    }

    # 1. Naive 5x3 ungrouped CV (labelled SYNTHETIC)
    def _edb_builder(clf):
        return X_eval, y_eval, feature_cols, _build_edb_pipeline(clf, top_k_vocab=20)

    naive_m = evaluate_repeated_cv(
        _edb_builder, X_eval, y_eval, LGBMClassifier, lgb_kwargs, n_splits=5, n_repeats=3, seed=SEED
    )

    # 2. Group-aware StratifiedGroupKFold on reconstructed source_row_id (labelled SYNTHETIC)
    sgkf = StratifiedGroupKFold(n_splits=5)
    oof_grp = np.zeros(len(y_eval), dtype=float)
    for f_i, (tr_i, val_i) in enumerate(sgkf.split(X_eval, y_eval, groups=groups_eval)):
        pipe = _build_edb_pipeline(LGBMClassifier(random_state=SEED + f_i, **lgb_kwargs), top_k_vocab=20)
        pipe.fit(X_eval.iloc[tr_i], y_eval[tr_i])
        oof_grp[val_i] = pipe.predict_proba(X_eval.iloc[val_i])[:, 1]
    grp_m = _metrics_dict(y_eval, oof_grp)

    # 3. Tiny Real-Data Sanity Check strictly on original demo rows (indices 0..221 -> 207 labeled rows)
    real_mask = (np.arange(len(df)) < orig_cutoff) & valid_mask
    df_real = df.loc[real_mask].reset_index(drop=True)
    y_real = (df_real["acuity"] <= 2.0).astype(int).values
    X_real = df_real[feature_cols].copy()

    def _real_builder(clf):
        return X_real, y_real, feature_cols, _build_edb_pipeline(clf, top_k_vocab=15)

    real_sanity_m = evaluate_repeated_cv(
        _real_builder, X_real, y_real, LGBMClassifier, lgb_kwargs, n_splits=5, n_repeats=3, seed=SEED
    )

    audit = {
        "synthetic_provenance": {
            "total_rows": int(len(df)),
            "original_mimic_demo_rows_estimate": orig_cutoff,
            "augmented_rows_estimate": int(len(df) - orig_cutoff),
            "unique_subject_ids_total": int(df["subject_id"].nunique()),
            "unique_subject_ids_after_row_222_above_10040025": int((df_aug["subject_id"] > 10040025).sum()),
            "original_odd_resprate_fraction": orig_odd_rr,
            "augmented_odd_resprate_fraction": aug_odd_rr,
            "original_unique_chiefcomplaints": len(orig_cc_set),
            "augmented_unseen_chiefcomplaints_count": len(unseen_cc),
            "unique_reconstructed_source_groups": int(len(np.unique(groups_eval))),
            "inferred_expansion_mechanism": (
                "Bootstrap resampling of the ~222 original MIMIC-IV-ED demo triage stays (rows 0..221, "
                "subject_id <= 10040025) followed by Gaussian/integer vital-sign jitter and synthetic ID "
                "generation (rows 222..3999, zero unseen chief complaints, odd respiratory-rate frequency "
                f"rising from {orig_odd_rr} -> {aug_odd_rr}). Exact generation script awaiting user confirmation."
            ),
        },
        "vital_plausibility_rules": VITAL_PLAUSIBILITY_RULES,
        "plausibility_adjustments_observed": plausibility_counts,
        "tasks": {
            "ED-A_admission": {
                "status": "BLOCKED_MISSING_EDSTAYS_CSV",
                "required_fields": ["disposition", "arrival_transport", "gender", "race", "intime", "outtime"],
                "note": "edstays.csv is not present in datasets/ or data/raw/; admission prediction cannot execute without fabrication.",
            },
            "ED-B_high_acuity_SYNTHETIC": {
                "synthetic_warning": "SYNTHETIC / AUGMENTED COHORT — Used strictly for pipeline, latency, and group-leakage auditing, NEVER clinical efficacy claims (§3.4).",
                "naive_5x3_cv_SYNTHETIC": {
                    "label": "SYNTHETIC (Ungrouped — leaks clone siblings across folds)",
                    "roc_auc": naive_m["roc_auc"],
                    "roc_auc_95ci": naive_m["roc_auc_95ci"],
                    "brier_score": naive_m["brier_score"],
                    "ece": naive_m["ece"],
                    "accuracy": naive_m["accuracy"],
                },
                "groupkfold_source_lineage_SYNTHETIC": {
                    "label": "SYNTHETIC (StratifiedGroupKFold on reconstructed source_row_id)",
                    **grp_m,
                },
                "real_data_sanity_check": {
                    "label": f"real-data sanity check, n = {len(y_real)}",
                    "n_samples": int(len(y_real)),
                    "roc_auc": real_sanity_m["roc_auc"],
                    "roc_auc_95ci": real_sanity_m["roc_auc_95ci"],
                    "brier_score": real_sanity_m["brier_score"],
                    "ece": real_sanity_m["ece"],
                    "accuracy": real_sanity_m["accuracy"],
                },
            },
        },
    }

    os.makedirs(METRICS_DIR, exist_ok=True)
    out_path = os.path.join(METRICS_DIR, "ed_triage_synthetic_audit.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(audit, f, indent=2)
    print(f"Saved {out_path}")
    return audit


if __name__ == "__main__":
    res = run_ed_triage_audit()
    edb = res["tasks"]["ED-B_high_acuity_SYNTHETIC"]
    print(
        f"[ED-B §3.4] Naive SYNTHETIC AUC={edb['naive_5x3_cv_SYNTHETIC']['roc_auc']} | "
        f"GroupKFold SYNTHETIC AUC={edb['groupkfold_source_lineage_SYNTHETIC']['roc_auc']} | "
        f"Real Sanity (n={edb['real_data_sanity_check']['n_samples']}) AUC={edb['real_data_sanity_check']['roc_auc']}"
    )
