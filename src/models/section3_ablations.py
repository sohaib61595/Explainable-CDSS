"""
§3 Dataset Trap Audits, Documented Ablations & Deterministic Cleaning Logs.
Implements every requirement of §3.1 (heart_failure), §3.2 (diabetes_early), §3.3 (ckd),
plus geographic provenance caveat & SHA-256 verification.
"""

import hashlib
import json
import os
import re
import sys
from typing import Any, Dict, List

import numpy as np
import pandas as pd
import shap
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.impute import SimpleImputer
from sklearn.metrics import accuracy_score, brier_score_loss, recall_score, roc_auc_score
from sklearn.model_selection import GroupKFold
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from catboost import CatBoostClassifier
from lightgbm import LGBMClassifier
from xgboost import XGBClassifier

from src.config import CONFIG, SEED
from src.data.preprocessing import CKDFeatureCleaner, DiabetesFeatureEncoder, clean_str
from src.models.calibration_and_dca import calibration_slope_intercept, expected_calibration_error
from src.models.evaluate import evaluate_repeated_cv
from src.models.explain import _extract_positive_shap_matrix

RAW_PATHS = {
    "heart_failure": os.path.join(BASE_DIR, "data", "raw", "heart_failure", "pakistan_heart_failure.csv"),
    "diabetes_early": os.path.join(BASE_DIR, "data", "raw", "diabetes_early", "early_stage_diabetes.csv"),
    "ckd": os.path.join(BASE_DIR, "data", "raw", "ckd", "chronic_kidney_disease.csv"),
    "triage_acuity": os.path.join(BASE_DIR, "data", "raw", "triage_acuity", "triage.csv"),
}

METRICS_DIR = os.path.join(BASE_DIR, "reports", "metrics")

PROVENANCE_CAVEAT = (
    "GEOGRAPHIC PROVENANCE CAVEAT (§3): Only the Heart Failure cohort "
    "(Faisalabad Institute of Cardiology & Allied Hospital, Punjab, Pakistan; Chicco & Jurman 2020) "
    "contains locally collected Pakistani data. Early-Stage Diabetes is from Sylhet Diabetes Hospital, "
    "Bangladesh; Chronic Kidney Disease is from Apollo Hospitals, Tamil Nadu, India; ED Triage is from "
    "MIMIC-IV ED (USA). Applicability to Pakistani primary care is therefore framed strictly as "
    "regional/South-Asian relevance (plus cross-hospital triage mechanics) pending prospective local validation "
    "(e.g., HAAZIQ or multi-BHU cohort collection)."
)


class LogCPKTransformer(BaseEstimator, TransformerMixin):
    """Applies np.log1p safely to right-skewed creatinine_phosphokinase inside CV folds."""

    def __init__(self, col_idx: int = 0):
        self.col_idx = col_idx

    def fit(self, X, y=None):
        return self

    def transform(self, X):
        df_c = X.copy() if hasattr(X, "copy") else pd.DataFrame(X).copy()
        if isinstance(df_c, pd.DataFrame):
            if "creatinine_phosphokinase" in df_c.columns:
                vals = pd.to_numeric(df_c["creatinine_phosphokinase"], errors="coerce").clip(lower=0.0)
                df_c["creatinine_phosphokinase"] = np.log1p(vals)
            return df_c
        arr = np.asarray(df_c, dtype=float)
        arr[:, self.col_idx] = np.log1p(np.clip(arr[:, self.col_idx], 0.0, None))
        return arr


def _compact_metrics(m: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "n_samples": m["n_samples"],
        "roc_auc": m["roc_auc"],
        "roc_auc_95ci": m["roc_auc_95ci"],
        "brier_score": m["brier_score"],
        "ece": m["ece"],
        "calibration_slope": m["calibration_slope"],
        "accuracy": m["accuracy"],
        "sensitivity_recall": m["sensitivity_recall"],
        "specificity": m["specificity"],
    }


def _compute_raw_sha256_manifest() -> Dict[str, Dict[str, Any]]:
    manifest: Dict[str, Dict[str, Any]] = {}
    for key, p in RAW_PATHS.items():
        if os.path.exists(p):
            with open(p, "rb") as f:
                digest = hashlib.sha256(f.read()).hexdigest()
            manifest[key] = {
                "raw_path": os.path.relpath(p, BASE_DIR).replace("\\", "/"),
                "size_bytes": os.path.getsize(p),
                "sha256": digest,
            }
    return manifest


def run_heart_failure_ablations() -> Dict[str, Any]:
    """§3.1: With-time leakage demo, log(CPK) transform ablation, and 2-feature parsimony baseline."""
    df = pd.read_csv(RAW_PATHS["heart_failure"])
    y = df["target"].astype(int).values
    n_splits = CONFIG["cross_validation"]["n_splits"]
    n_repeats = CONFIG["cross_validation"]["n_repeats"]

    deploy_cols = [c for c in df.columns if c not in ("target", "time")]
    leak_cols = [c for c in df.columns if c != "target"]
    parsimony_cols = ["serum_creatinine", "ejection_fraction"]

    cat_kwargs = {"iterations": 120, "depth": 4, "learning_rate": 0.05, "thread_count": 1, "verbose": 0}
    mlp_kwargs = {"hidden_layer_sizes": (64, 32), "max_iter": 500}

    def _make_hf_builder(X_sub: pd.DataFrame, use_log_cpk: bool = False):
        def _builder(clf):
            steps: List[Any] = []
            if use_log_cpk:
                steps.append(("log_cpk", LogCPKTransformer()))
            steps.extend([
                ("imputer", SimpleImputer(strategy="median")),
                ("scaler", StandardScaler()),
                ("classifier", clf),
            ])
            return X_sub, y, list(X_sub.columns), Pipeline(steps)

        return _builder

    res_deploy = evaluate_repeated_cv(
        _make_hf_builder(df[deploy_cols]), df[deploy_cols], y, CatBoostClassifier, cat_kwargs, n_splits, n_repeats, SEED
    )
    res_with_time = evaluate_repeated_cv(
        _make_hf_builder(df[leak_cols]), df[leak_cols], y, CatBoostClassifier, cat_kwargs, n_splits, n_repeats, SEED
    )
    res_log_cpk_cat = evaluate_repeated_cv(
        _make_hf_builder(df[deploy_cols], use_log_cpk=True),
        df[deploy_cols],
        y,
        CatBoostClassifier,
        cat_kwargs,
        n_splits,
        n_repeats,
        SEED,
    )
    res_raw_cpk_mlp = evaluate_repeated_cv(
        _make_hf_builder(df[deploy_cols], use_log_cpk=False),
        df[deploy_cols],
        y,
        MLPClassifier,
        mlp_kwargs,
        n_splits,
        n_repeats,
        SEED,
    )
    res_log_cpk_mlp = evaluate_repeated_cv(
        _make_hf_builder(df[deploy_cols], use_log_cpk=True),
        df[deploy_cols],
        y,
        MLPClassifier,
        mlp_kwargs,
        n_splits,
        n_repeats,
        SEED,
    )
    res_parsimony = evaluate_repeated_cv(
        _make_hf_builder(df[parsimony_cols]),
        df[parsimony_cols],
        y,
        CatBoostClassifier,
        cat_kwargs,
        n_splits,
        n_repeats,
        SEED,
    )

    auc_inflation = round(float(res_with_time["roc_auc"] - res_deploy["roc_auc"]), 4)
    return {
        "cohort_stats": {
            "n_rows": int(len(df)),
            "n_positive_death_events": int(np.sum(y)),
            "positive_rate": round(float(np.mean(y)), 4),
            "sex_counts": {str(k): int(v) for k, v in df["sex"].value_counts().to_dict().items()},
            "cpk_skewness": round(float(df["creatinine_phosphokinase"].skew()), 4),
        },
        "deployable_11_features_catboost": {
            "deployable": True,
            **_compact_metrics(res_deploy),
        },
        "not_deployable_with_time_leak_catboost": {
            "deployable": False,
            "label": "NOT DEPLOYABLE — TEMPORAL LEAKAGE SIMULATION",
            "auc_inflation_from_time_leak": auc_inflation,
            **_compact_metrics(res_with_time),
        },
        "cpk_log1p_ablation": {
            "catboost_raw_cpk_auc": res_deploy["roc_auc"],
            "catboost_log1p_cpk_auc": res_log_cpk_cat["roc_auc"],
            "mlp_raw_cpk_auc": res_raw_cpk_mlp["roc_auc"],
            "mlp_log1p_cpk_auc": res_log_cpk_mlp["roc_auc"],
            "conclusion": "Tree ensembles are invariant to monotonic log(CPK) transform; MLP changes slightly.",
        },
        "parsimony_2_feature_baseline": {
            "features": parsimony_cols,
            **_compact_metrics(res_parsimony),
        },
    }


def _run_groupkfold_diabetes(df: pd.DataFrame, y: np.ndarray, groups: np.ndarray) -> Dict[str, Any]:
    gkf = GroupKFold(n_splits=5)
    oof_probs = np.zeros(len(y), dtype=float)
    xgb_kwargs = {
        "n_estimators": 100,
        "max_depth": 4,
        "learning_rate": 0.05,
        "eval_metric": "logloss",
        "n_jobs": 1,
        "verbosity": 0,
    }
    feat_cols = [c for c in df.columns if c != "target"]
    X = df[feat_cols].copy()

    for fold_idx, (tr_idx, val_idx) in enumerate(gkf.split(X, y, groups=groups)):
        clf = XGBClassifier(random_state=SEED + fold_idx, **xgb_kwargs)
        pipe = Pipeline([
            ("encoder", DiabetesFeatureEncoder()),
            ("imputer", SimpleImputer(strategy="median")),
            ("scaler", StandardScaler()),
            ("classifier", clf),
        ])
        pipe.fit(X.iloc[tr_idx], y[tr_idx])
        oof_probs[val_idx] = pipe.predict_proba(X.iloc[val_idx])[:, 1]

    preds = (oof_probs >= 0.5).astype(int)
    slope_int = calibration_slope_intercept(y, oof_probs)
    return {
        "n_samples_evaluated": int(len(y)),
        "n_unique_profile_groups": int(len(np.unique(groups))),
        "roc_auc": round(float(roc_auc_score(y, oof_probs)), 4),
        "brier_score": round(float(brier_score_loss(y, oof_probs)), 4),
        "ece": expected_calibration_error(y, oof_probs, n_bins=10),
        "calibration_slope": slope_int["slope"],
        "accuracy": round(float(accuracy_score(y, preds)), 4),
        "sensitivity_recall": round(float(recall_score(y, preds, zero_division=0)), 4),
    }


def run_diabetes_ablations() -> Dict[str, Any]:
    """§3.2: Duplicate-hash GroupKFold, deduplicated CV, gender fairness reliance, and prior shift."""
    df = pd.read_csv(RAW_PATHS["diabetes_early"])
    df.columns = [c.strip().lower() for c in df.columns]
    y = df["target"].apply(clean_str).map({"positive": 1, "negative": 0}).astype(int).values
    feat_cols = [c for c in df.columns if c != "target"]
    X = df[feat_cols].copy()

    # Exact duplicate-hash group array so identical symptom vectors never split train/test
    hashes = X.apply(lambda r: hashlib.sha256("|".join(map(str, r.values)).encode("utf-8")).hexdigest(), axis=1)
    _, group_ids = np.unique(hashes.values, return_inverse=True)
    n_exact_dups = int(X.duplicated().sum())
    n_unique_profiles = int(len(np.unique(group_ids)))

    # Standard 5x3 ungrouped CV vs GroupKFold on duplicate hashes vs Deduplicated 251-row 5x3 CV
    xgb_kwargs = {
        "n_estimators": 100,
        "max_depth": 4,
        "learning_rate": 0.05,
        "eval_metric": "logloss",
        "n_jobs": 1,
        "verbosity": 0,
    }

    def _dm_builder(X_sub: pd.DataFrame, y_sub: np.ndarray):
        def _b(clf):
            pipe = Pipeline([
                ("encoder", DiabetesFeatureEncoder()),
                ("imputer", SimpleImputer(strategy="median")),
                ("scaler", StandardScaler()),
                ("classifier", clf),
            ])
            return X_sub, y_sub, list(X_sub.columns), pipe

        return _b

    ungrouped_m = evaluate_repeated_cv(
        _dm_builder(X, y),
        X,
        y,
        XGBClassifier,
        xgb_kwargs,
        CONFIG["cross_validation"]["n_splits"],
        CONFIG["cross_validation"]["n_repeats"],
        SEED,
    )
    groupkfold_m = _run_groupkfold_diabetes(df, y, group_ids)

    dedup_mask = ~X.duplicated(keep="first")
    X_dedup = X.loc[dedup_mask].reset_index(drop=True)
    y_dedup = y[dedup_mask.values]
    dedup_m = evaluate_repeated_cv(
        _dm_builder(X_dedup, y_dedup),
        X_dedup,
        y_dedup,
        XGBClassifier,
        xgb_kwargs,
        CONFIG["cross_validation"]["n_splits"],
        CONFIG["cross_validation"]["n_repeats"],
        SEED,
    )

    # Quantify gender positivity skew & SHAP share
    gender_rates = {
        str(k): round(float(v), 4)
        for k, v in df.groupby("gender")["target"]
        .apply(lambda s: float((s.apply(clean_str) == "positive").mean()))
        .to_dict()
        .items()
    }
    clf_full = XGBClassifier(random_state=SEED, **xgb_kwargs)
    _, _, _, full_pipe = _dm_builder(X, y)(clf_full)
    full_pipe.fit(X, y)
    X_trans = full_pipe[:-1].transform(X)
    expl = shap.TreeExplainer(full_pipe.named_steps["classifier"])
    shap_mat, _ = _extract_positive_shap_matrix(expl, X_trans)
    mean_abs = np.mean(np.abs(shap_mat), axis=0)
    total_abs = float(np.sum(mean_abs)) or 1.0
    gender_idx = feat_cols.index("gender")
    gender_shap_share = round(float(mean_abs[gender_idx] / total_abs), 4)

    return {
        "cohort_stats": {
            "n_rows": int(len(df)),
            "n_positive": int(np.sum(y)),
            "hospital_training_prevalence": round(float(np.mean(y)), 4),
            "exact_duplicate_feature_rows": n_exact_dups,
            "unique_feature_profiles": n_unique_profiles,
            "gender_positive_rates": gender_rates,
        },
        "ungrouped_5x3_cv": _compact_metrics(ungrouped_m),
        "groupkfold_no_duplicate_straddling": groupkfold_m,
        "deduplicated_unique_rows_5x3_cv": _compact_metrics(dedup_m),
        "gender_fairness_flag": {
            "gender_mean_abs_shap": round(float(mean_abs[gender_idx]), 4),
            "gender_share_of_total_shap": gender_shap_share,
            "flagged_excessive_reliance": bool(gender_shap_share >= 0.08),
            "warning": (
                f"FAIRNESS FLAG (§3.2): In the Sylhet hospital sample, Female positivity is {gender_rates.get('Female')} "
                f"vs Male {gender_rates.get('Male')}, causing gender to carry {round(gender_shap_share * 100, 1)}% "
                "of global TreeSHAP magnitude. Do not interpret biological sex causally in community screening."
            ),
        },
    }


def run_ckd_cleaning_log_and_ablations() -> Dict[str, Any]:
    """§3.3: Deterministic cleaning log + 'no direct renal markers' non-circularity ablation."""
    raw_str_df = pd.read_csv(RAW_PATHS["ckd"], dtype=str, keep_default_na=False)
    whitespace_tabs: List[Dict[str, Any]] = []
    question_marks: List[Dict[str, Any]] = []
    empty_to_nan = 0
    numeric_string_cleaned = 0

    for col in raw_str_df.columns:
        for row_idx, val in enumerate(raw_str_df[col].tolist()):
            if val == "":
                empty_to_nan += 1
            elif val in {"?", "nan", "NaN", "none", "None", "null"}:
                question_marks.append({"row": row_idx, "column": col, "raw_value": val})
            elif re.search(r"[\t\r\n]", val) or val != val.strip():
                whitespace_tabs.append({
                    "row": row_idx,
                    "column": col,
                    "raw_repr": repr(val),
                    "cleaned": re.sub(r"[\t\r\n]", "", val.strip().lower()),
                })
                if col in {"pcv", "wbcc", "rbcc", "rc", "wc"}:
                    numeric_string_cleaned += 1

    cleaning_log = {
        "raw_file": "data/raw/ckd/chronic_kidney_disease.csv",
        "shape": [int(raw_str_df.shape[0]), int(raw_str_df.shape[1])],
        "schema_reconciliation_note": (
            "Actual CSV columns use 'wbcc', 'rbcc', 'target' instead of UCI docs 'wc', 'rc', 'class'."
        ),
        "sex_column_present": bool(any(c.lower() in {"sex", "gender"} for c in raw_str_df.columns)),
        "ckd_epi_egfr_computable_on_csv": False,
        "substitutions_logged": {
            "whitespace_or_tab_trimmed": len(whitespace_tabs),
            "question_mark_or_na_tokens": len(question_marks),
            "empty_strings_coerced_to_nan": empty_to_nan,
            "numeric_text_strings_cleaned": numeric_string_cleaned,
            "exact_whitespace_examples": whitespace_tabs,
        },
    }

    with open(os.path.join(METRICS_DIR, "ckd_cleaning_log.json"), "w", encoding="utf-8") as f:
        json.dump(cleaning_log, f, indent=2)

    # Ablation: full vs dropping direct renal markers (sc, bu, sg, al, su) vs soft clinical signals only
    df = pd.read_csv(RAW_PATHS["ckd"])
    df.columns = [c.strip() for c in df.columns]
    y = df["target"].apply(clean_str).map({"ckd": 1, "notckd": 0}).astype(int).values
    all_feat_cols = [c for c in df.columns if c != "target"]
    direct_renal_cols = {"sc", "bu", "sg", "al", "su"}
    hemo_circular_cols = {"hemo", "pcv", "rbcc"}

    no_direct_cols = [c for c in all_feat_cols if c not in direct_renal_cols]
    soft_only_cols = [c for c in all_feat_cols if c not in direct_renal_cols.union(hemo_circular_cols)]

    lgbm_kwargs = {
        "n_estimators": 100,
        "max_depth": 4,
        "num_leaves": 15,
        "learning_rate": 0.05,
        "subsample_for_bin": 500,
        "n_jobs": 1,
        "verbose": -1,
    }

    def _ckd_sub_builder(cols: List[str]):
        X_sub = df[cols].copy()

        def _b(clf):
            pipe = Pipeline([
                ("cleaner", CKDFeatureCleaner()),
                ("imputer", SimpleImputer(strategy="median", add_indicator=True)),
                ("scaler", StandardScaler()),
                ("classifier", clf),
            ])
            return X_sub, y, cols, pipe

        return X_sub, _b

    X_full, b_full = _ckd_sub_builder(all_feat_cols)
    X_nodir, b_nodir = _ckd_sub_builder(no_direct_cols)
    X_soft, b_soft = _ckd_sub_builder(soft_only_cols)

    ns = CONFIG["cross_validation"]["n_splits"]
    nr = CONFIG["cross_validation"]["n_repeats"]

    m_full = evaluate_repeated_cv(b_full, X_full, y, LGBMClassifier, lgbm_kwargs, ns, nr, SEED)
    m_nodir = evaluate_repeated_cv(b_nodir, X_nodir, y, LGBMClassifier, lgbm_kwargs, ns, nr, SEED)
    m_soft = evaluate_repeated_cv(b_soft, X_soft, y, LGBMClassifier, lgbm_kwargs, ns, nr, SEED)

    return {
        "cleaning_summary": cleaning_log["substitutions_logged"],
        "sex_column_present": False,
        "ckd_epi_egfr_computable_on_csv": False,
        "ablations": {
            "full_24_features_lightgbm": {
                "n_features": len(all_feat_cols),
                **_compact_metrics(m_full),
            },
            "no_direct_renal_markers": {
                "dropped": sorted(direct_renal_cols),
                "n_features": len(no_direct_cols),
                **_compact_metrics(m_nodir),
            },
            "soft_non_circular_signals_only": {
                "dropped": sorted(direct_renal_cols.union(hemo_circular_cols)),
                "n_features": len(soft_only_cols),
                **_compact_metrics(m_soft),
            },
        },
    }


def run_all_section3_ablations() -> Dict[str, Any]:
    os.makedirs(METRICS_DIR, exist_ok=True)
    report = {
        "provenance_caveat": PROVENANCE_CAVEAT,
        "raw_sha256_manifest": _compute_raw_sha256_manifest(),
        "heart_failure_section_3_1": run_heart_failure_ablations(),
        "diabetes_early_section_3_2": run_diabetes_ablations(),
        "ckd_section_3_3": run_ckd_cleaning_log_and_ablations(),
    }
    out_path = os.path.join(METRICS_DIR, "section3_ablations.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)
    print(f"Saved {out_path}")
    return report


if __name__ == "__main__":
    res = run_all_section3_ablations()
    hf = res["heart_failure_section_3_1"]
    dm = res["diabetes_early_section_3_2"]
    ckd = res["ckd_section_3_3"]
    print(
        f"[HF §3.1] Deployable AUC={hf['deployable_11_features_catboost']['roc_auc']} | "
        f"With-Time(LEAK!)={hf['not_deployable_with_time_leak_catboost']['roc_auc']} "
        f"(+{hf['not_deployable_with_time_leak_catboost']['auc_inflation_from_time_leak']}) | "
        f"2-Feat={hf['parsimony_2_feature_baseline']['roc_auc']}"
    )
    print(
        f"[DM §3.2] Ungrouped AUC={dm['ungrouped_5x3_cv']['roc_auc']} | "
        f"GroupKFold AUC={dm['groupkfold_no_duplicate_straddling']['roc_auc']} | "
        f"Dedup AUC={dm['deduplicated_unique_rows_5x3_cv']['roc_auc']} | "
        f"Gender SHAP share={dm['gender_fairness_flag']['gender_share_of_total_shap']}"
    )
    print(
        f"[CKD §3.3] Full AUC={ckd['ablations']['full_24_features_lightgbm']['roc_auc']} | "
        f"No-Renal AUC={ckd['ablations']['no_direct_renal_markers']['roc_auc']} | "
        f"Soft-Only AUC={ckd['ablations']['soft_non_circular_signals_only']['roc_auc']}"
    )
