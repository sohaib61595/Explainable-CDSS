"""P6 Ablation Grid, Subgroup Evaluation & Learning Curves Runner (`cdss.eval.ablations`, §6 P6, GATE G4).

Purpose:
    Executes the complete P6 empirical ablation matrix strictly inside CV folds (train-only fitting):
      1. Missingness indicators ON vs OFF (ckd, ed_triage)
      2. Median/mode imputed vs Native-NaN (LightGBM / XGBoost / CatBoost on ckd, ed_triage)
      3. IQR Winsorization (adapter-respecting) ON vs OFF (heart_failure, ckd, ed_triage)
      4. No-SMOTE vs SMOTE vs Borderline-SMOTE inside training folds (quantifying calibration cost)
      5. Small-sample calibration ablation: Platt sigmoid vs temperature vs small-n isotonic overfitting
      6. Li-2025 low-missingness filter ON vs OFF
      7. Heart Failure `time` temporal-leakage demo (NOT DEPLOYABLE) & 2-feature parsimony
      8. CKD drop direct renal markers (`sc`, `bu`, `sg`, `al`, `su`)
    Plus runs P6 subgroup fairness (`sex`, `age` bands with INSUFFICIENT_EVIDENCE guards) and learning curves.
"""

import json
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

from imblearn.over_sampling import SMOTE, BorderlineSMOTE
from imblearn.pipeline import Pipeline as ImbPipeline
import numpy as np
import pandas as pd
from sklearn.model_selection import StratifiedGroupKFold, StratifiedKFold

from cdss.config import PROJECT_ROOT
from cdss.data.registry import load
from cdss.data.splits import compute_dataset_groups
from cdss.eval.comparison import compute_learning_curve_data
from cdss.eval.fairness import evaluate_subgroups_honestly
from cdss.eval.metrics import compute_comprehensive_predictive_metrics
from cdss.features.pipelines import build_feature_pipeline
from cdss.models.baselines import build_baseline_estimator
from cdss.models.calibration import fit_oof_calibrated_pipeline
from cdss.models.trees import build_tree_estimator
from cdss.seeds import get_global_seed


def _build_clf(model_key: str, seed: int) -> Any:
    if model_key in {"lgbm", "xgb", "catboost"}:
        est = build_tree_estimator(model_key)
        est.set_params(random_seed=seed) if model_key == "catboost" else est.set_params(random_state=seed)
        return est
    return build_baseline_estimator(model_key, seed_override=seed)


def _eval_cv_config(
    dataset_key: str,
    X_df: pd.DataFrame,
    y: np.ndarray,
    groups: Optional[np.ndarray],
    model_key: str = "lgbm",
    *,
    add_indicators: bool = False,
    low_missing_filter: bool = False,
    winsorize: bool = True,
    impute_mode: str = "median",
    sampler_kind: Optional[str] = None,
    calibration_method: Optional[str] = None,
    allow_small_isotonic: bool = False,
    seed: int = 42,
    n_splits: int = 5,
) -> Dict[str, Any]:
    scale = model_key in {"lr_l1", "mlp"}
    if groups is not None:
        splitter = StratifiedGroupKFold(n_splits=n_splits, shuffle=True, random_state=seed)
        folds = list(splitter.split(X_df, y, groups=groups))
    else:
        splitter = StratifiedKFold(n_splits=n_splits, shuffle=True, random_state=seed)
        folds = list(splitter.split(X_df, y))

    oof = np.zeros(len(y), dtype=float)
    cnt = np.zeros(len(y), dtype=float)

    for f_i, (tr_i, val_i) in enumerate(folds):
        X_tr, y_tr = X_df.iloc[tr_i], y[tr_i]
        X_val = X_df.iloc[val_i]

        def _make_pipe(step_seed: int = seed + f_i) -> Any:
            est = _build_clf(model_key, step_seed)
            base_steps = list(
                build_feature_pipeline(
                    dataset_key,
                    estimator=None,
                    add_indicators=add_indicators,
                    low_missing_filter=low_missing_filter,
                    winsorize=winsorize,
                    impute_mode=impute_mode,
                    scale_numeric=scale,
                ).steps
            )
            if sampler_kind == "smote":
                k_nn = max(1, min(5, int(np.sum(y_tr == 1)) - 1))
                sampler = SMOTE(random_state=seed + f_i, k_neighbors=k_nn)
                return ImbPipeline(base_steps + [("smote", sampler), ("classifier", est)])
            if sampler_kind == "borderline_smote":
                k_nn = max(1, min(5, int(np.sum(y_tr == 1)) - 1))
                sampler = BorderlineSMOTE(random_state=seed + f_i, k_neighbors=k_nn)
                return ImbPipeline(base_steps + [("smote", sampler), ("classifier", est)])
            from sklearn.pipeline import Pipeline

            return Pipeline(base_steps + [("classifier", est)])

        if calibration_method is not None:
            inner = StratifiedKFold(n_splits=3, shuffle=True, random_state=seed + f_i)
            wrapped = fit_oof_calibrated_pipeline(
                lambda: _make_pipe(seed + f_i),
                X_tr,
                y_tr,
                inner_cv=inner,
                method=calibration_method,
                allow_small_isotonic_ablation=allow_small_isotonic,
            )
            probs = wrapped.predict_proba(X_val)[:, 1]
        else:
            pipe = _make_pipe(seed + f_i)
            pipe.fit(X_tr, y_tr)
            probs = pipe.predict_proba(X_val)[:, 1]

        oof[val_i] += np.clip(probs, 1e-6, 1.0 - 1e-6)
        cnt[val_i] += 1.0

    oof_avg = oof / np.maximum(cnt, 1.0)
    return compute_comprehensive_predictive_metrics(y, oof_avg, threshold=0.5, ece_bins=10)


def run_all_p6_ablations(out_dir: Optional[Path] = None, seed: Optional[int] = None) -> Dict[str, Any]:
    """Execute complete P6 ablation grid, subgroup audit & learning curves cleanly."""
    resolved_seed = get_global_seed() if seed is None else int(seed)
    metrics_dir = (PROJECT_ROOT / "reports" / "metrics") if out_dir is None else out_dir
    metrics_dir.mkdir(parents=True, exist_ok=True)

    loaded: Dict[str, Tuple[pd.DataFrame, np.ndarray, Optional[np.ndarray]]] = {}
    for key in ("heart_failure", "diabetes_early", "ckd", "ed_triage"):
        X_df, y, _ = load(key)
        groups = compute_dataset_groups(key, X_df)
        loaded[key] = (X_df, y, groups)

    ablations: Dict[str, Any] = {}

    # 1. Missingness indicators ON vs OFF (ckd, ed_triage)
    print("[P6] Running Missingness Indicators ablation...", flush=True)
    ablations["missingness_indicators"] = {
        key: {
            "indicators_ON": _eval_cv_config(
                key,
                *loaded[key],
                model_key="lgbm",
                add_indicators=True,
                low_missing_filter=False,
                seed=resolved_seed,
            ),
            "indicators_OFF": _eval_cv_config(
                key,
                *loaded[key],
                model_key="lgbm",
                add_indicators=False,
                low_missing_filter=False,
                seed=resolved_seed,
            ),
        }
        for key in ("ckd", "ed_triage")
    }

    # 2. Imputed vs Native-NaN across GBDT families (ckd, ed_triage)
    ablations["imputed_vs_native_nan"] = {
        f"{key}_{fam}": {
            "median_imputed": _eval_cv_config(
                key, *loaded[key], model_key=fam, impute_mode="median", seed=resolved_seed
            ),
            "native_nan": _eval_cv_config(
                key, *loaded[key], model_key=fam, impute_mode="native_nan", seed=resolved_seed
            ),
        }
        for key in ("ckd", "ed_triage")
        for fam in ("lgbm", "xgb", "catboost")
    }

    # 3. IQR Winsorization ON vs OFF (lr_l1 and lgbm)
    ablations["winsorization"] = {
        f"{key}_{fam}": {
            "iqr_winsor_ON": _eval_cv_config(
                key, *loaded[key], model_key=fam, winsorize=True, seed=resolved_seed
            ),
            "iqr_winsor_OFF": _eval_cv_config(
                key, *loaded[key], model_key=fam, winsorize=False, seed=resolved_seed
            ),
        }
        for key in ("heart_failure", "ckd", "ed_triage")
        for fam in ("lr_l1", "lgbm")
    }

    # 4. SMOTE vs Borderline-SMOTE vs No-SMOTE calibration cost ablation (inside train folds only!)
    print("[P6] Running SMOTE / Borderline-SMOTE calibration cost ablation...", flush=True)
    ablations["smote_calibration_cost"] = {
        f"{key}_{fam}": {
            "no_smote_default": _eval_cv_config(
                key, *loaded[key], model_key=fam, sampler_kind=None, seed=resolved_seed
            ),
            "smote_train_fold": _eval_cv_config(
                key, *loaded[key], model_key=fam, sampler_kind="smote", seed=resolved_seed
            ),
            "borderline_smote_train_fold": _eval_cv_config(
                key, *loaded[key], model_key=fam, sampler_kind="borderline_smote", seed=resolved_seed
            ),
        }
        for key in ("heart_failure", "diabetes_early", "ed_triage")
        for fam in ("lr_l1", "lgbm")
    }

    # 5. Small-sample calibration ablation (Platt sigmoid vs Temperature vs Small-n Isotonic overfitting)
    ablations["calibration_method_small_n"] = {
        key: {
            "uncalibrated": _eval_cv_config(
                key, *loaded[key], model_key="lgbm", calibration_method=None, seed=resolved_seed
            ),
            "sigmoid_platt_oof": _eval_cv_config(
                key, *loaded[key], model_key="lgbm", calibration_method="sigmoid", seed=resolved_seed
            ),
            "temperature_oof": _eval_cv_config(
                key, *loaded[key], model_key="lgbm", calibration_method="temperature", seed=resolved_seed
            ),
            "isotonic_small_n_ablation": _eval_cv_config(
                key,
                *loaded[key],
                model_key="lgbm",
                calibration_method="isotonic",
                allow_small_isotonic=True,
                seed=resolved_seed,
            ),
        }
        for key in ("heart_failure", "ckd")
    }

    # 6. Li-2025 low-missingness filter ON vs OFF
    ablations["low_missingness_filter"] = {
        key: {
            "li_filter_ON": _eval_cv_config(
                key,
                *loaded[key],
                model_key="lgbm",
                add_indicators=True,
                low_missing_filter=True,
                seed=resolved_seed,
            ),
            "li_filter_OFF": _eval_cv_config(
                key,
                *loaded[key],
                model_key="lgbm",
                add_indicators=True,
                low_missing_filter=False,
                seed=resolved_seed,
            ),
        }
        for key in ("ckd", "ed_triage")
    }

    # 7. HF with `time` leakage (NOT DEPLOYABLE) + 2-feature parsimony + CKD drop direct renal markers
    raw_hf_df = pd.read_csv(PROJECT_ROOT / "data" / "raw" / "heart_failure" / "pakistan_heart_failure.csv")
    raw_hf_df.columns = [c.strip().lower() for c in raw_hf_df.columns]
    y_hf_raw = raw_hf_df["target"].astype(int).to_numpy()
    X_hf_with_time = raw_hf_df.drop(columns=["target"])
    ablations["hf_time_leak_and_parsimony"] = {
        "deployable_11_features_lgbm": _eval_cv_config(
            "heart_failure", *loaded["heart_failure"], model_key="lgbm", seed=resolved_seed
        ),
        "parsimony_2_features_ef_scr": _eval_cv_config(
            "heart_failure", *loaded["heart_failure"], model_key="hf_parsimony", seed=resolved_seed
        ),
        "NOT_DEPLOYABLE_with_time_leak": _eval_cv_config(
            "heart_failure",
            X_hf_with_time,
            y_hf_raw,
            None,
            model_key="lgbm",
            winsorize=False,
            seed=resolved_seed,
        ),
    }

    X_ckd, y_ckd, grp_ckd = loaded["ckd"]
    direct_renal = [c for c in ("sc", "bu", "sg", "al", "su") if c in X_ckd.columns]
    ablations["ckd_without_direct_renal_markers"] = {
        "full_24_features": _eval_cv_config(
            "ckd", X_ckd, y_ckd, grp_ckd, model_key="lgbm", winsorize=False, seed=resolved_seed
        ),
        "without_direct_renal_19_features": _eval_cv_config(
            "ckd",
            X_ckd.drop(columns=direct_renal),
            y_ckd,
            grp_ckd,
            model_key="lgbm",
            winsorize=False,
            seed=resolved_seed,
        ),
    }

    # 8. Subgroup fairness audits (with INSUFFICIENT_EVIDENCE guards) & Learning Curves
    print("[P6] Running Subgroup fairness & Learning Curves...", flush=True)
    subgroups: Dict[str, Any] = {}
    learning_curves: Dict[str, Any] = {}
    for key, (X_df, y_arr, grps) in loaded.items():
        # Compute clean OOF probabilities with regularized LightGBM
        splitter = (
            StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=resolved_seed)
            if grps is not None
            else StratifiedKFold(n_splits=5, shuffle=True, random_state=resolved_seed)
        )
        split_args = (X_df, y_arr, grps) if grps is not None else (X_df, y_arr)
        oof = np.zeros(len(y_arr), dtype=float)
        for f_i, (tr_i, val_i) in enumerate(splitter.split(*split_args)):
            est = _build_clf("lgbm", resolved_seed + f_i)
            pipe = build_feature_pipeline(key, estimator=est, winsorize=True, impute_mode="median")
            pipe.fit(X_df.iloc[tr_i], y_arr[tr_i])
            oof[val_i] = pipe.predict_proba(X_df.iloc[val_i])[:, 1]
        subgroups[key] = evaluate_subgroups_honestly(key, X_df, y_arr, oof, n_boot=500, seed=resolved_seed)
        learning_curves[key] = compute_learning_curve_data(
            key,
            pipeline_factory=lambda k=key: build_feature_pipeline(
                k, estimator=_build_clf("lgbm", resolved_seed)
            ),
            fractions=(0.30, 0.50, 0.70, 0.85, 1.0),
            n_splits=5,
            seed=resolved_seed,
        )

    (metrics_dir / "p6_ablations.json").write_text(json.dumps(ablations, indent=2), encoding="utf-8")
    (metrics_dir / "p6_subgroups.json").write_text(json.dumps(subgroups, indent=2), encoding="utf-8")
    (metrics_dir / "p6_learning_curves.json").write_text(
        json.dumps(learning_curves, indent=2), encoding="utf-8"
    )

    return {"ablations": ablations, "subgroups": subgroups, "learning_curves": learning_curves}
