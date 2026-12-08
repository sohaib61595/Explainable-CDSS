"""P5 Multi-seed CV modeling, Optuna log-loss tuning, OOF calibration & 1-SE selection (`cdss.models.p5_trainer`, §6 P5).

Purpose:
    Trains and evaluates every P5 candidate model (`dummy`, `lr_l1`, `cart`, `ebm`, `rf`, `lgbm`,
    `xgb`, `catboost`, `mlp`, plus `hf_parsimony` on heart failure) over multi-seed CV folds, applies
    inner-CV Platt calibration, computes 2000-bootstrap percentile CIs, selects the winning model via
    the pre-registered 1-SE rule on log-loss, writes `<dataset>_<model>_run.json` reports, and exports
    reproducible versioned bundles into `models/<disease>/v2.5.0/`.
"""

import json
from pathlib import Path
import time
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
from sklearn.metrics import log_loss, roc_auc_score
from sklearn.model_selection import StratifiedGroupKFold, StratifiedKFold

from cdss.config import PROJECT_ROOT, get_dataset_config, get_global_config
from cdss.data.provenance import compute_file_sha256
from cdss.data.registry import CANONICAL_ALIAS_MAP, load
from cdss.data.splits import compute_dataset_groups
from cdss.eval.bootstrap import bootstrap_percentile_ci
from cdss.eval.comparison import nadeau_bengio_corrected_ttest
from cdss.eval.metrics import compute_comprehensive_predictive_metrics
from cdss.features.pipelines import build_feature_pipeline
from cdss.models.bundle import save_versioned_p5_bundle
from cdss.models.calibration import OutOfFoldCalibrator
from cdss.models.thresholds import compute_operating_thresholds
from cdss.models.tuning import build_estimator_with_params, run_optuna_study

CANONICAL_DATASET_KEYS = ("heart_failure", "diabetes_early", "ckd", "ed_triage")

# Pre-registered simplicity ranking (lowest index wins 1-SE ties; dummy excluded from selection unless no beat)
SIMPLICITY_RANK: Dict[str, int] = {
    "hf_parsimony": 1,
    "lr_l1": 2,
    "cart": 3,
    "ebm": 4,
    "rf": 5,
    "lgbm": 6,
    "xgb": 6,
    "catboost": 6,
    "mlp": 7,
    "dummy": 99,
}


def _needs_scaling(model_key: str) -> bool:
    return model_key in {"lr_l1", "mlp"}


def _candidate_models_for_dataset(dataset_key: str) -> List[str]:
    models = ["dummy", "lr_l1", "cart", "ebm", "rf", "lgbm", "xgb", "catboost", "mlp"]
    if dataset_key == "heart_failure":
        models.insert(1, "hf_parsimony")
    return models


def _fit_fold_predict(
    dataset_key: str,
    model_key: str,
    best_params: Dict[str, Any],
    X_train: pd.DataFrame,
    y_train: np.ndarray,
    X_test: pd.DataFrame,
    groups_train: Optional[np.ndarray],
    seed: int,
    calibrate: bool = True,
) -> Tuple[np.ndarray, Any]:
    """Fit inner-CV Platt sigmoid calibrator cleanly inside `X_train`, then predict calibrated `X_test`."""
    scale = _needs_scaling(model_key)

    def _make_pipe(s: int) -> Any:
        est = build_estimator_with_params(model_key, best_params, seed=s)
        if model_key == "ebm" and len(X_train) > 1000:
            est.set_params(interactions=0)
        return build_feature_pipeline(
            dataset_key,
            estimator=est,
            winsorize=True,
            impute_mode="median",
            scale_numeric=scale,
        )

    if not calibrate or model_key == "dummy":
        pipe = _make_pipe(seed)
        pipe.fit(X_train, y_train)
        probs = np.clip(pipe.predict_proba(X_test)[:, 1], 1e-6, 1.0 - 1e-6)
        return probs, pipe

    inner_splits = 3
    if groups_train is not None and len(np.unique(groups_train)) >= inner_splits:
        inner = StratifiedGroupKFold(n_splits=inner_splits, shuffle=True, random_state=seed)
        inner_folds = list(inner.split(X_train, y_train, groups=groups_train))
    else:
        inner = StratifiedKFold(n_splits=inner_splits, shuffle=True, random_state=seed)
        inner_folds = list(inner.split(X_train, y_train))

    oof_raw = np.zeros(len(y_train), dtype=float)
    oof_cnt = np.zeros(len(y_train), dtype=float)
    for idx_i, (itr, ival) in enumerate(inner_folds):
        if len(np.unique(y_train[itr])) < 2:
            oof_raw[ival] += float(np.mean(y_train[itr]))
            oof_cnt[ival] += 1.0
            continue
        p_in = _make_pipe(seed + idx_i + 1)
        p_in.fit(X_train.iloc[itr], y_train[itr])
        oof_raw[ival] += p_in.predict_proba(X_train.iloc[ival])[:, 1]
        oof_cnt[ival] += 1.0

    cal_probs = np.clip(oof_raw / np.maximum(oof_cnt, 1.0), 1e-6, 1.0 - 1e-6)
    calibrator = OutOfFoldCalibrator(method="sigmoid", min_isotonic_samples=1000).fit(y_train, cal_probs)

    final_pipe = _make_pipe(seed)
    final_pipe.fit(X_train, y_train)
    raw_test = final_pipe.predict_proba(X_test)[:, 1]
    return calibrator.transform(raw_test), (final_pipe, calibrator)


def evaluate_single_model_multiseed(
    dataset_key: str,
    model_key: str,
    X_df: pd.DataFrame,
    y: np.ndarray,
    groups: Optional[np.ndarray],
    seeds: List[int],
    n_splits: int,
    n_trials: int,
    n_boot: int,
    metrics_dir: Path,
) -> Dict[str, Any]:
    """Run inner-CV Optuna log-loss tuning + 5-seed outer CV + 2000-bootstrap CIs for one `(dataset, model)`."""
    tuning_groups = groups
    tuning_res = run_optuna_study(
        model_key=model_key,
        pipeline_factory=lambda est: build_feature_pipeline(
            dataset_key,
            estimator=est,
            winsorize=True,
            impute_mode="median",
            scale_numeric=_needs_scaling(model_key),
        ),
        X_train=X_df,
        y_train=y,
        groups_train=tuning_groups,
        n_trials=n_trials,
        inner_splits=3,
        seed=seeds[0],
    )
    best_params = dict(tuning_res.get("best_params", {}))

    fold_log_losses: List[float] = []
    fold_aucs: List[float] = []
    seed_log_losses: List[float] = []
    seed_aucs: List[float] = []
    pooled_probs = np.zeros(len(y), dtype=float)
    pooled_counts = np.zeros(len(y), dtype=float)
    n_train_ref = max(len(y) - len(y) // n_splits, 1)
    n_test_ref = max(len(y) // n_splits, 1)

    for seed in seeds:
        if groups is not None:
            splitter = StratifiedGroupKFold(n_splits=n_splits, shuffle=True, random_state=seed)
            folds = list(splitter.split(X_df, y, groups=groups))
        else:
            splitter = StratifiedKFold(n_splits=n_splits, shuffle=True, random_state=seed)
            folds = list(splitter.split(X_df, y))

        seed_oof = np.zeros(len(y), dtype=float)
        seed_cnt = np.zeros(len(y), dtype=float)
        for f_i, (tr_i, val_i) in enumerate(folds):
            n_train_ref = int(len(tr_i))
            n_test_ref = int(len(val_i))
            grp_tr = groups[tr_i] if groups is not None else None
            probs, _ = _fit_fold_predict(
                dataset_key,
                model_key,
                best_params,
                X_df.iloc[tr_i],
                y[tr_i],
                X_df.iloc[val_i],
                groups_train=grp_tr,
                seed=seed + f_i * 10,
                calibrate=True,
            )
            seed_oof[val_i] += probs
            seed_cnt[val_i] += 1.0
            pooled_probs[val_i] += probs
            pooled_counts[val_i] += 1.0
            if len(np.unique(y[val_i])) == 2:
                fold_log_losses.append(float(log_loss(y[val_i], np.clip(probs, 1e-6, 1.0 - 1e-6))))
                fold_aucs.append(float(roc_auc_score(y[val_i], probs)))

        s_oof_avg = seed_oof / np.maximum(seed_cnt, 1.0)
        seed_log_losses.append(float(log_loss(y, np.clip(s_oof_avg, 1e-6, 1.0 - 1e-6))))
        seed_aucs.append(float(roc_auc_score(y, s_oof_avg)))

    oof_mean_probs = np.clip(pooled_probs / np.maximum(pooled_counts, 1.0), 1e-6, 1.0 - 1e-6)
    thresholds = compute_operating_thresholds(y, oof_mean_probs)
    f2_thr = float(thresholds["f2_optimal"]["threshold"])
    comp_metrics = compute_comprehensive_predictive_metrics(y, oof_mean_probs, threshold=f2_thr, ece_bins=10)

    auc_ci = bootstrap_percentile_ci(
        y, oof_mean_probs, lambda yt, yp: float(roc_auc_score(yt, yp)), n_boot=n_boot, seed=seeds[0]
    )
    ll_ci = bootstrap_percentile_ci(
        y,
        oof_mean_probs,
        lambda yt, yp: float(log_loss(yt, np.clip(yp, 1e-6, 1.0 - 1e-6))),
        n_boot=n_boot,
        seed=seeds[0],
    )

    ll_mean = float(np.mean(fold_log_losses))
    ll_se = float(np.std(fold_log_losses, ddof=1) / np.sqrt(max(len(fold_log_losses), 1)))
    auc_mean = float(np.mean(fold_aucs))

    run_id = f"{dataset_key}_{model_key}_run"
    run_payload = {
        "run_id": run_id,
        "dataset_key": dataset_key,
        "synthetic_cohort": dataset_key == "ed_triage",
        "model_key": model_key,
        "simplicity_rank": SIMPLICITY_RANK.get(model_key, 50),
        "seeds": seeds,
        "n_folds_total": len(fold_log_losses),
        "n_train_per_fold_ref": n_train_ref,
        "n_test_per_fold_ref": n_test_ref,
        "tuning": tuning_res,
        "calibration_method": "sigmoid_oof",
        "nested_cv_log_loss_mean": round(ll_mean, 4),
        "nested_cv_log_loss_se": round(ll_se, 4),
        "nested_cv_roc_auc_mean": round(auc_mean, 4),
        "pooled_metrics": comp_metrics,
        "bootstrap_95ci": {
            "n_boot": n_boot,
            "roc_auc": [auc_ci["ci_low"], auc_ci["ci_high"]],
            "log_loss": [ll_ci["ci_low"], ll_ci["ci_high"]],
        },
        "operating_thresholds": thresholds,
        "per_seed_log_losses": [round(x, 4) for x in seed_log_losses],
        "per_seed_roc_aucs": [round(x, 4) for x in seed_aucs],
        "per_fold_log_losses": [round(x, 6) for x in fold_log_losses],
        "per_fold_roc_aucs": [round(x, 6) for x in fold_aucs],
    }
    metrics_dir.mkdir(parents=True, exist_ok=True)
    (metrics_dir / f"{run_id}.json").write_text(json.dumps(run_payload, indent=2), encoding="utf-8")

    return {
        "summary": run_payload,
        "oof_probs": oof_mean_probs,
    }


def apply_one_se_selection(candidates: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Pre-registered 1-SE selection rule: simplest candidate within 1 SE of minimum nested-CV log-loss."""
    eligible = [c for c in candidates if c["model_key"] != "dummy"]
    best_by_loss = min(eligible, key=lambda c: c["nested_cv_log_loss_mean"])
    cutoff = float(best_by_loss["nested_cv_log_loss_mean"]) + float(best_by_loss["nested_cv_log_loss_se"])

    within_one_se = [c for c in eligible if float(c["nested_cv_log_loss_mean"]) <= cutoff + 1e-12]
    chosen = min(
        within_one_se,
        key=lambda c: (
            c["simplicity_rank"],
            c["nested_cv_log_loss_mean"],
            -c["nested_cv_roc_auc_mean"],
        ),
    )
    return {
        "rule": "Simplest model whose nested-CV log-loss <= min_log_loss + 1*SE(min_model); ties prefer interpretable (hf_parsimony/lr_l1/cart/ebm) > shallow trees > others.",
        "best_raw_log_loss_model": best_by_loss["model_key"],
        "best_raw_log_loss": best_by_loss["nested_cv_log_loss_mean"],
        "one_se_cutoff": round(cutoff, 4),
        "candidates_within_one_se": [c["model_key"] for c in within_one_se],
        "selected_model_key": chosen["model_key"],
        "selected_log_loss": chosen["nested_cv_log_loss_mean"],
        "selected_roc_auc": chosen["nested_cv_roc_auc_mean"],
    }


def run_p5_training(
    datasets: Tuple[str, ...] = CANONICAL_DATASET_KEYS,
    n_trials_override: Optional[int] = None,
    seeds_override: Optional[List[int]] = None,
    n_boot_override: Optional[int] = None,
) -> Dict[str, Any]:
    """Execute full P5 modeling, calibration, 1-SE selection & versioned bundling across all datasets."""
    g_cfg = get_global_config()
    metrics_dir = PROJECT_ROOT / "reports" / "metrics"
    metrics_dir.mkdir(parents=True, exist_ok=True)

    n_splits = int(g_cfg["cross_validation"]["n_splits"])
    n_boot = (
        int(g_cfg["cross_validation"]["bootstrap_iterations"])
        if n_boot_override is None
        else int(n_boot_override)
    )
    seeds = (
        list(g_cfg.get("training", {}).get("seeds", [42, 101, 202, 303, 404]))
        if seeds_override is None
        else list(seeds_override)
    )
    n_trials = (
        int(g_cfg.get("tuning", {}).get("n_trials", 40))
        if n_trials_override is None
        else int(n_trials_override)
    )

    master_selection: Dict[str, Any] = {}
    paired_tests: Dict[str, Any] = {}

    for dataset_key in datasets:
        X_df, y, specs = load(dataset_key)
        ds_cfg = get_dataset_config(dataset_key)
        groups = compute_dataset_groups(dataset_key, X_df)

        # Resolve immutable raw file SHA-256 hash cleanly
        raw_map = {
            "heart_failure": PROJECT_ROOT / "data" / "raw" / "heart_failure" / "pakistan_heart_failure.csv",
            "diabetes_early": PROJECT_ROOT / "data" / "raw" / "diabetes_early" / "early_stage_diabetes.csv",
            "ckd": PROJECT_ROOT / "data" / "raw" / "ckd" / "chronic_kidney_disease.csv",
            "ed_triage": PROJECT_ROOT / "data" / "raw" / "triage_acuity" / "triage.csv",
        }
        raw_p = raw_map.get(dataset_key)
        data_hash = compute_file_sha256(raw_p) if (raw_p and raw_p.exists()) else "unavailable"

        # Fast bounded CPU safety cap only for synthetic 4000-row MLP/CatBoost tuning if default large
        runs: List[Dict[str, Any]] = []
        oofs: Dict[str, np.ndarray] = {}
        for m_key in _candidate_models_for_dataset(dataset_key):
            eff_trials = (
                min(n_trials, 15)
                if (dataset_key == "ed_triage" and m_key in {"catboost", "mlp"})
                else n_trials
            )
            t_m0 = time.perf_counter()
            print(
                f"[P5] Training {dataset_key} :: {m_key} (trials={eff_trials}, seeds={len(seeds)})...",
                flush=True,
            )
            out = evaluate_single_model_multiseed(
                dataset_key=dataset_key,
                model_key=m_key,
                X_df=X_df,
                y=y,
                groups=groups,
                seeds=seeds,
                n_splits=n_splits,
                n_trials=eff_trials,
                n_boot=n_boot,
                metrics_dir=metrics_dir,
            )
            print(
                f"[P5] Done {dataset_key} :: {m_key} in {time.perf_counter() - t_m0:.1f}s "
                f"(loss={out['summary']['nested_cv_log_loss_mean']}, auc={out['summary']['nested_cv_roc_auc_mean']})",
                flush=True,
            )
            runs.append(out["summary"])
            oofs[m_key] = out["oof_probs"]

        selection = apply_one_se_selection(runs)
        win_key = selection["selected_model_key"]
        win_summary = next(r for r in runs if r["model_key"] == win_key)

        # Pairwise Nadeau-Bengio test: Selected vs Best GBDT (or MLP vs Selected) for L1 evidence
        trees_only = [r for r in runs if r["model_key"] in {"lgbm", "xgb", "catboost"}]
        best_tree = min(trees_only, key=lambda r: r["nested_cv_log_loss_mean"])
        mlp_run = next((r for r in runs if r["model_key"] == "mlp"), None)
        if mlp_run is not None:
            diffs = np.array(best_tree["per_fold_log_losses"]) - np.array(mlp_run["per_fold_log_losses"])
            paired_tests[dataset_key] = {
                "comparison": f"{best_tree['model_key']}_vs_mlp (negative mean_diff = tree lower log-loss)",
                "result": nadeau_bengio_corrected_ttest(
                    diffs.tolist(),
                    n_train=best_tree["n_train_per_fold_ref"],
                    n_test=best_tree["n_test_per_fold_ref"],
                ),
            }

        # Fit final calibrated reproducible bundle on full cohort cleanly (zero test leak at deployment fit)
        win_params = win_summary["tuning"].get("best_params", {})
        _, (final_pipe, final_cal) = _fit_fold_predict(
            dataset_key,
            win_key,
            win_params,
            X_df,
            y,
            X_df.iloc[:5],
            groups_train=groups,
            seed=seeds[0],
            calibrate=True,
        )
        from cdss.models.calibration import CalibratedPipelineWrapper

        bundle_model = CalibratedPipelineWrapper(base_pipeline=final_pipe, calibrator=final_cal)

        # Extract SHAP background (<= 50 transformed rows) safely
        upstream = final_pipe[:-1]
        X_bg_df = upstream.transform(X_df)
        X_bg_arr = np.asarray(X_bg_df, dtype=float)[: min(50, len(X_df))]

        card_meta = {
            "disease_id": ds_cfg.get("disease_id", CANONICAL_ALIAS_MAP.get(dataset_key, dataset_key)),
            "dataset_key": dataset_key,
            "model_family": win_key,
            "synthetic_cohort": dataset_key == "ed_triage",
            "one_se_selection": selection,
            "seeds": seeds,
        }
        save_versioned_p5_bundle(
            disease_key=dataset_key,
            version="v2.5.1",
            fitted_bundle_model=bundle_model,
            thresholds=win_summary["operating_thresholds"],
            shap_background=X_bg_arr,
            feature_specs=specs,
            card_metadata=card_meta,
            metrics={
                "metrics": win_summary["pooled_metrics"],
                "bootstrap_95ci": win_summary["bootstrap_95ci"],
            },
            data_hash=data_hash,
            root_dir=PROJECT_ROOT,
        )

        master_selection[dataset_key] = {
            "dataset_key": dataset_key,
            "selection": selection,
            "models": {
                r["model_key"]: {
                    "nested_cv_log_loss_mean": r["nested_cv_log_loss_mean"],
                    "nested_cv_log_loss_se": r["nested_cv_log_loss_se"],
                    "nested_cv_roc_auc_mean": r["nested_cv_roc_auc_mean"],
                    "pooled_auprc": r["pooled_metrics"]["auprc"],
                    "pooled_brier": r["pooled_metrics"]["brier_score"],
                    "pooled_ece": r["pooled_metrics"]["ece"],
                    "roc_auc_95ci": r["bootstrap_95ci"]["roc_auc"],
                    "f2_threshold": r["operating_thresholds"]["f2_optimal"]["threshold"],
                    "f2_score": r["operating_thresholds"]["f2_optimal"]["f2_score"],
                    "sens90_threshold": r["operating_thresholds"]["fixed_sensitivity_90"]["threshold"],
                    "sens90_spec": r["operating_thresholds"]["fixed_sensitivity_90"]["specificity"],
                    "dca_range": [
                        r["operating_thresholds"]["dca_optimal_range"]["optimal_range_min"],
                        r["operating_thresholds"]["dca_optimal_range"]["optimal_range_max"],
                    ],
                }
                for r in runs
            },
        }

    (metrics_dir / "p5_model_selection.json").write_text(
        json.dumps(master_selection, indent=2), encoding="utf-8"
    )
    (metrics_dir / "p6_model_comparisons.json").write_text(
        json.dumps(paired_tests, indent=2), encoding="utf-8"
    )
    return {"selection": master_selection, "comparisons": paired_tests}
