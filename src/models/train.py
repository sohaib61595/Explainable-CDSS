"""
Production Training, Multi-Model Benchmarking, XAI & Governance Pipeline (L1-L8, L11).
Executes:
  - L3 Missingness Audit & L2 Correlation Audit
  - L1 Benchmarking: LightGBM, XGBoost, CatBoost vs RandomForest & CPU MLP Sanity Baseline
  - L4 Repeated Stratified CV (5x3 = 15 folds) + 1,000-Bootstrap 95% CIs + ECE/Slope/DCA
  - L3 High-Missingness Filter & MissingIndicator Ablation + MCAR Stress Tests
  - L2 TreeSHAP + LIME + EBM-native Explainer Cross-Check
  - L6 Shallow Surrogate Rule Tree Distillation & Formal Completeness/Consistency/Fidelity Verification
  - L8 Gaussian Noise Robustness & Subgroup Bias Audit
  - L7 Project-defined ER / SR Governance Proxies
  - L11 Beeswarm & Calibration/DCA Figures
"""

import json
import os
import sys
from typing import Any, Dict, List
import joblib
import warnings
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

# Silence harmless sklearn/lightgbm verbose messages cleanly
warnings.filterwarnings("ignore", category=UserWarning)

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from sklearn.ensemble import RandomForestClassifier
from sklearn.neural_network import MLPClassifier
from sklearn.calibration import CalibratedClassifierCV
from sklearn.model_selection import StratifiedShuffleSplit
from lightgbm import LGBMClassifier
from xgboost import XGBClassifier
from catboost import CatBoostClassifier

from src.config import CONFIG, SEED
from src.data.preprocessing import (
    get_ckd_data_and_pipeline,
    get_diabetes_data_and_pipeline,
    get_heart_failure_data_and_pipeline,
    get_triage_data_and_pipeline,
    get_transformed_feature_names,
    load_stateless_numeric_for_audit,
)
from src.data.missingness import run_missingness_and_correlation_audit
from src.models.evaluate import evaluate_repeated_cv
from src.models.explain import (
    compute_global_shap,
    save_shap_beeswarm_plot,
    cross_check_explainers,
)
from src.models.surrogate_rules import distill_and_verify_surrogate
from src.audit.stress_tests import run_missingness_stress_test
from src.audit.robustness_and_bias import run_gaussian_noise_audit, run_subgroup_bias_audit
from src.audit.governance_metrics import compute_er_sr_proxies

DATA_DIR = os.path.join(BASE_DIR, "datasets")
MODELS_DIR = os.path.join(BASE_DIR, "models")
METRICS_DIR = os.path.join(BASE_DIR, "reports", "metrics")
FIGURES_DIR = os.path.join(BASE_DIR, "reports", "figures")

os.makedirs(MODELS_DIR, exist_ok=True)
os.makedirs(METRICS_DIR, exist_ok=True)
os.makedirs(FIGURES_DIR, exist_ok=True)


def save_calibration_and_dca_plot(task_id: str, model_label: str, metrics: dict, out_dir: str):
    """
    Saves a 2-panel Reliability Diagram (Calibration) + Decision-Curve Analysis figure (L4).
    """
    os.makedirs(out_dir, exist_ok=True)
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.2))

    # Panel A: Calibration Curve
    ax0 = axes[0]
    bins = metrics.get("calibration_curve_bins", [])
    if bins:
        xs = [b["mean_predicted_prob"] for b in bins]
        ys = [b["fraction_positives"] for b in bins]
        ax0.plot([0, 1], [0, 1], "k--", lw=1, label="Perfect Calibration")
        ax0.plot(xs, ys, "o-", color="#005c55", lw=2, label=f"{model_label} (ECE={metrics['ece']:.3f}, Brier={metrics['brier_score']:.3f})")
    ax0.set_xlim(0, 1)
    ax0.set_ylim(0, 1)
    ax0.set_xlabel("Mean Predicted Probability")
    ax0.set_ylabel("Observed Event Fraction")
    ax0.set_title(f"Calibration Curve — {task_id}")
    ax0.legend(loc="upper left", fontsize=8)
    ax0.grid(alpha=0.25)

    # Panel B: Decision-Curve Analysis
    ax1 = axes[1]
    dca = metrics.get("decision_curve_analysis", {})
    curve = dca.get("curve", [])
    if curve:
        ts = [c["threshold"] for c in curve]
        nb_m = [c["net_benefit_model"] for c in curve]
        nb_a = [c["net_benefit_treat_all"] for c in curve]
        nb_n = [c["net_benefit_treat_none"] for c in curve]
        ax1.plot(ts, nb_m, "o-", color="#005c55", lw=2, label=f"{model_label}")
        ax1.plot(ts, nb_a, "--", color="#ba1a1a", lw=1.3, label="Treat All")
        ax1.plot(ts, nb_n, ":", color="#6e7977", lw=1.3, label="Treat None")
        ax1.set_ylim(max(-0.25, min(nb_m + nb_a) - 0.05), max(nb_m + nb_a + [0.1]) + 0.05)
    ax1.set_xlabel("Risk Threshold Probability (p_t)")
    ax1.set_ylabel("Net Benefit")
    ax1.set_title(f"Decision-Curve Analysis (DCA) — {task_id}")
    ax1.legend(loc="upper right", fontsize=8)
    ax1.grid(alpha=0.25)

    plt.tight_layout()
    out_path = os.path.join(out_dir, f"{task_id}_calibration_dca.png")
    plt.savefig(out_path, dpi=150, bbox_inches="tight")
    plt.close()
    return out_path


def get_model_candidates(task_id: str):
    """
    L1 Candidate Zoo:
      Primary gradient-boosted tree ensembles (LightGBM, XGBoost, CatBoost) +
      RandomForest baseline + lightweight CPU MLPClassifier sanity baseline.
      v1.6.0 anti-overfitting regularization applied to HF (CatBoost) & Diabetes (XGBoost).
    """
    xgb_kwargs = (
        {
            "n_estimators": 130, "max_depth": 2, "learning_rate": 0.05,
            "min_child_weight": 5, "reg_alpha": 0.5, "reg_lambda": 6.0,
            "subsample": 0.8, "colsample_bytree": 0.75,
            "eval_metric": "logloss", "n_jobs": 1, "verbosity": 0,
        }
        if task_id == "early_stage_diabetes"
        else {
            "n_estimators": 100, "max_depth": 4, "learning_rate": 0.05,
            "eval_metric": "logloss", "n_jobs": 1, "verbosity": 0,
        }
    )
    cb_kwargs = (
        {
            "iterations": 140, "depth": 2, "learning_rate": 0.05,
            "l2_leaf_reg": 20, "random_strength": 2.0, "thread_count": 1, "verbose": 0,
        }
        if task_id == "pakistan_heart_failure"
        else {"iterations": 120, "depth": 4, "learning_rate": 0.05, "thread_count": 1, "verbose": 0}
    )
    return [
        {
            "family": "LightGBM",
            "is_primary_tree": True,
            "cls": LGBMClassifier,
            "kwargs": {"n_estimators": 100, "max_depth": 4, "num_leaves": 15, "learning_rate": 0.05, "subsample_for_bin": 500, "n_jobs": 1, "verbose": -1},
        },
        {
            "family": "XGBoost",
            "is_primary_tree": True,
            "cls": XGBClassifier,
            "kwargs": xgb_kwargs,
        },
        {
            "family": "CatBoost",
            "is_primary_tree": True,
            "cls": CatBoostClassifier,
            "kwargs": cb_kwargs,
        },
        {
            "family": "RandomForest",
            "is_primary_tree": False,
            "cls": RandomForestClassifier,
            "kwargs": {"n_estimators": 100, "max_depth": 5, "n_jobs": 1},
        },
        {
            "family": "MLPClassifier_CPU_Sanity",
            "is_primary_tree": False,
            "cls": MLPClassifier,
            "kwargs": {"hidden_layer_sizes": (64, 32), "max_iter": 350, "early_stopping": True},
        },
    ]


def train_all_models():
    print("=================================================================")
    print("CDSS Full L1-L11 Clinical ML Benchmarking, XAI & Audit Pipeline")
    print(f"Global Random Seed: {SEED} | Hardware: CPU-Only Deterministic")
    print("Validation: Repeated Stratified CV (5 Folds x 3 Repeats = 15 Folds)")
    print("=================================================================\n")

    # Step 0: Missingness & Correlation Audits (L2 & L3)
    print("--> Running Phase 1 Missingness & Correlation Audits...")
    audit_loaders = {
        tid: (lambda d=tid: load_stateless_numeric_for_audit(d, DATA_DIR))
        for tid in ["chronic_kidney_disease", "early_stage_diabetes", "pakistan_heart_failure", "triage_acuity"]
    }
    missing_audit, corr_audit = run_missingness_and_correlation_audit(audit_loaders, out_dir=METRICS_DIR)

    tasks: List[Dict[str, Any]] = [
        {
            "id": "chronic_kidney_disease",
            "name": "Chronic Kidney Disease Progression",
            "icd10_reference": "N18.9",
            "builder_fn": get_ckd_data_and_pipeline,
            "file": os.path.join(DATA_DIR, "chronic_kidney_disease.csv"),
            "has_missingness": True,
        },
        {
            "id": "early_stage_diabetes",
            "name": "Type 2 Diabetes Early-Stage Progression",
            "icd10_reference": "E11.9",
            "builder_fn": get_diabetes_data_and_pipeline,
            "file": os.path.join(DATA_DIR, "early_stage_diabetes.csv"),
            "has_missingness": False,
        },
        {
            "id": "pakistan_heart_failure",
            "name": "Heart Failure Decompensation & Survival",
            "icd10_reference": "I50.9",
            "builder_fn": get_heart_failure_data_and_pipeline,
            "file": os.path.join(DATA_DIR, "pakistan_heart_failure.csv"),
            "has_missingness": False,
        },
        {
            "id": "triage_acuity",
            "name": "Emergency Department Triage Acuity Flag",
            "icd10_reference": "R57.9",
            "builder_fn": get_triage_data_and_pipeline,
            "file": os.path.join(DATA_DIR, "triage.csv"),
            "has_missingness": True,
        },
    ]

    benchmark_report = {}
    missingness_ablation = {}
    calibration_ablation = {}
    surrogate_verifications = {}
    crosscheck_results = {}
    stress_results = {}
    noise_results = {}
    bias_results = {}
    summary_results = {}
    metadata_export = {}

    n_splits = CONFIG["cross_validation"]["n_splits"]
    n_repeats = CONFIG["cross_validation"]["n_repeats"]
    max_miss = CONFIG["missingness_and_compliance"]["high_missingness_threshold"]

    for task in tasks:
        tid = task["id"]
        tname = task["name"]
        fpath = task["file"]
        bfn = task["builder_fn"]

        print("\n=================================================================")
        print(f"TASK: {tname} ({tid})")
        print("=================================================================")

        # Clean pipeline wrapper helper
        def make_builder(filter_hm=False, add_ind=False, bf=bfn, fp=fpath, mm=max_miss):
            return lambda clf: bf(fp, clf, filter_high_missing=filter_hm, max_missing_fraction=mm, add_indicator=add_ind)

        # Obtain base raw X, y, cols
        X, y, base_cols, _ = make_builder(False, False)(LGBMClassifier(random_state=SEED, verbose=-1))

        # 1. L1 Model Family Benchmarking (All Features, No Oversampling)
        task_bench = {}
        oof_cache = {}
        best_primary: Dict[str, Any] = {}
        best_score = -1e9

        for cand in get_model_candidates(tid):
            fam = cand["family"]
            print(f"  [L1 Benchmark] Evaluating {fam}...")
            metrics, oof_probs = evaluate_repeated_cv(
                pipeline_builder=make_builder(False, False),
                X=X,
                y=y,
                classifier_cls=cand["cls"],
                clf_kwargs=cand["kwargs"],
                n_splits=n_splits,
                n_repeats=n_repeats,
                seed=SEED,
                return_oof=True,
            )
            task_bench[fam] = metrics
            oof_cache[fam] = oof_probs
            print(
                f"      AUC={metrics['roc_auc']} {metrics['roc_auc_95ci']} | "
                f"Brier={metrics['brier_score']} | ECE={metrics['ece']} | "
                f"Slope={metrics['calibration_slope']} | Latency={metrics['inference_latency_ms_per_patient']}ms"
            )

            if cand["is_primary_tree"]:
                composite = metrics["roc_auc"] - 0.15 * metrics["brier_score"]
                if composite > best_score:
                    best_score = composite
                    best_primary = cand

        benchmark_report[tid] = task_bench
        win_fam = best_primary["family"]
        print(f"  --> Selected Primary Tree Model for {tid}: {win_fam}")

        # 2. L3 Ablation: All Features vs Low-Missingness Filter + Missingness Indicator (datasets w/ missingness)
        use_filter = False
        use_indicator = False
        if task["has_missingness"]:
            print("  [L3 Ablation] Benchmarking Low-Missingness Filter (<=25%) + MissingIndicator...")
            filt_metrics, filt_oof = evaluate_repeated_cv(
                pipeline_builder=make_builder(True, True),
                X=X,
                y=y,
                classifier_cls=best_primary["cls"],
                clf_kwargs=best_primary["kwargs"],
                n_splits=n_splits,
                n_repeats=n_repeats,
                seed=SEED,
                return_oof=True,
            )
            base_m = task_bench[win_fam]
            missingness_ablation[tid] = {
                "all_features": {
                    "roc_auc": base_m["roc_auc"],
                    "brier_score": base_m["brier_score"],
                    "ece": base_m["ece"],
                    "accuracy": base_m["accuracy"],
                },
                "filtered_le25pct_plus_indicators": {
                    "roc_auc": filt_metrics["roc_auc"],
                    "brier_score": filt_metrics["brier_score"],
                    "ece": filt_metrics["ece"],
                    "accuracy": filt_metrics["accuracy"],
                },
            }
            print(f"      Filtered+Ind: AUC={filt_metrics['roc_auc']} vs All={base_m['roc_auc']} | Brier={filt_metrics['brier_score']} vs All={base_m['brier_score']}")
            # Adopt L3 filter + missingness indicator if within 0.005 AUC or better Brier (eliminating noisy >25% cols per Li 2025)
            if filt_metrics["roc_auc"] >= base_m["roc_auc"] - 0.005:
                use_filter = True
                use_indicator = True
                final_eval_metrics = filt_metrics
                final_oof_probs = filt_oof
            else:
                final_eval_metrics = base_m
                final_oof_probs = oof_cache[win_fam]
        else:
            final_eval_metrics = task_bench[win_fam]
            final_oof_probs = oof_cache[win_fam]

        # 3. L4 Ablation: Uncalibrated Natural GBDT vs Inner-CV Platt Sigmoid Calibration
        print("  [L4 Calibration] Comparing Native GBDT vs Train-Fold Sigmoid Calibrated GBDT...")
        class _DummyCalWrapper:
            def __init__(self, **kw):
                self.kw = kw

        def calibrated_builder(_unused, bp=best_primary, wf=win_fam, fp=fpath, bf=bfn, uf=use_filter, mm=max_miss, ui=use_indicator):
            kw = dict(bp["kwargs"])
            if "CatBoost" in wf:
                kw["random_seed"] = SEED
            else:
                kw["random_state"] = SEED
            base_c = bp["cls"](**kw)
            cal_c = CalibratedClassifierCV(estimator=base_c, method="sigmoid", cv=3)
            return bf(fp, cal_c, filter_high_missing=uf, max_missing_fraction=mm, add_indicator=ui)

        cal_metrics = evaluate_repeated_cv(
            pipeline_builder=calibrated_builder,
            X=X,
            y=y,
            classifier_cls=_DummyCalWrapper,
            clf_kwargs={},
            n_splits=n_splits,
            n_repeats=n_repeats,
            seed=SEED,
            return_oof=False,
        )
        calibration_ablation[tid] = {
            "native_gbdt": {
                "roc_auc": final_eval_metrics["roc_auc"],
                "brier_score": final_eval_metrics["brier_score"],
                "ece": final_eval_metrics["ece"],
                "calibration_slope": final_eval_metrics["calibration_slope"],
                "calibration_intercept": final_eval_metrics["calibration_intercept"],
            },
            "platt_sigmoid_calibrated_gbdt": {
                "roc_auc": cal_metrics["roc_auc"],
                "brier_score": cal_metrics["brier_score"],
                "ece": cal_metrics["ece"],
                "calibration_slope": cal_metrics["calibration_slope"],
                "calibration_intercept": cal_metrics["calibration_intercept"],
            },
        }
        print(f"      Native Brier={final_eval_metrics['brier_score']} ECE={final_eval_metrics['ece']} Slope={final_eval_metrics['calibration_slope']} | Platt Brier={cal_metrics['brier_score']} ECE={cal_metrics['ece']}")

        # 4. Fit Final Production Tree Pipeline (preserves exact native TreeSHAP fidelity)
        prod_builder = make_builder(use_filter, use_indicator)
        prod_kwargs = dict(best_primary["kwargs"])
        if "CatBoost" in win_fam:
            prod_kwargs["random_seed"] = SEED
        else:
            prod_kwargs["random_state"] = SEED

        final_clf = best_primary["cls"](**prod_kwargs)
        _, _, _, final_pipeline = prod_builder(final_clf)
        final_pipeline.fit(X, y)

        transformed_feature_names = get_transformed_feature_names(final_pipeline, base_cols)
        upstream = final_pipeline[:-1]
        fitted_clf = final_pipeline.named_steps["classifier"]
        X_trans = upstream.transform(X)

        pipeline_path = os.path.join(MODELS_DIR, f"{tid}_pipeline.joblib")
        joblib.dump(final_pipeline, pipeline_path)

        # 5. Global TreeSHAP + Beeswarm Plot (L2 & L11) + Calibration/DCA Figure (L4)
        print("  [L2 & L11] Computing TreeSHAP Rankings & Saving Beeswarm + DCA Plots...")
        shap_sample = X_trans[:min(250, len(X_trans))]
        shap_ranking, base_expected_val = compute_global_shap(
            model=fitted_clf,
            X_sample=shap_sample,
            feature_names=transformed_feature_names,
        )
        save_shap_beeswarm_plot(
            model=fitted_clf,
            X_sample=shap_sample,
            feature_names=transformed_feature_names,
            model_id=tid,
            out_dir=FIGURES_DIR,
        )
        save_calibration_and_dca_plot(tid, win_fam, final_eval_metrics, FIGURES_DIR)

        # 6. L2 & L6 on Clean 80/20 Split (strictly avoiding any fit leakage across surrogate & cross-check)
        sss = StratifiedShuffleSplit(n_splits=1, test_size=0.20, random_state=SEED)
        tr_idx, ev_idx = next(sss.split(X, y))
        split_clf = best_primary["cls"](**prod_kwargs)
        _, _, _, split_pipe = prod_builder(split_clf)
        split_pipe.fit(X.iloc[tr_idx], y[tr_idx])
        split_feat_names = get_transformed_feature_names(split_pipe, base_cols)
        split_up = split_pipe[:-1]
        split_tree = split_pipe.named_steps["classifier"]
        X_tr_t = split_up.transform(X.iloc[tr_idx])
        X_ev_t = split_up.transform(X.iloc[ev_idx])

        print("  [L2 Cross-Check] Running LIME + EBM-native vs TreeSHAP agreement...")
        cross_res = cross_check_explainers(
            tree_model=split_tree,
            predict_proba_fn=split_tree.predict_proba,
            X_train_trans=X_tr_t,
            y_train=y[tr_idx],
            X_eval_trans=X_ev_t,
            feature_names=split_feat_names,
            seed=SEED,
            max_eval_instances=12,
        )
        crosscheck_results[tid] = cross_res
        print(f"      LIME Top-3 Jaccard={cross_res['treeshap_vs_lime']['mean_top3_jaccard_overlap']} | EBM Top-3 Jaccard={cross_res['treeshap_vs_ebm_native']['mean_top3_jaccard_overlap']}")

        print("  [L6 Surrogate Rules] Distilling & Formally Verifying Shallow Rule Tree (Clinical Units)...")
        y_teacher_tr = (split_pipe.predict_proba(X.iloc[tr_idx])[:, 1] >= 0.5).astype(int)
        y_teacher_ev = (split_pipe.predict_proba(X.iloc[ev_idx])[:, 1] >= 0.5).astype(int)
        pre_scale_split = split_pipe[:-2] if "scaler" in split_pipe.named_steps else split_up
        X_tr_clin = pre_scale_split.transform(X.iloc[tr_idx])
        X_ev_clin = pre_scale_split.transform(X.iloc[ev_idx])

        surrogate_tree, _, surr_ver = distill_and_verify_surrogate(
            X_train=X_tr_clin,
            y_teacher_train=y_teacher_tr,
            X_eval=X_ev_clin,
            y_teacher_eval=y_teacher_ev,
            feature_names=split_feat_names,
            max_depth=CONFIG["surrogate_verification"]["max_depth"],
            min_samples_leaf=CONFIG["surrogate_verification"]["min_samples_leaf"],
            seed=SEED,
        )
        # Fit final production surrogate matching clinical pre-scaler units cleanly
        y_full_teacher = (final_pipeline.predict_proba(X)[:, 1] >= 0.5).astype(int)
        pre_scale_full = final_pipeline[:-2] if "scaler" in final_pipeline.named_steps else upstream
        X_clin_full = pre_scale_full.transform(X)
        prod_surrogate, _, _ = distill_and_verify_surrogate(
            X_train=X_clin_full,
            y_teacher_train=y_full_teacher,
            X_eval=X_clin_full,
            y_teacher_eval=y_full_teacher,
            feature_names=transformed_feature_names,
            max_depth=CONFIG["surrogate_verification"]["max_depth"],
            min_samples_leaf=CONFIG["surrogate_verification"]["min_samples_leaf"],
            seed=SEED,
        )
        surr_path = os.path.join(MODELS_DIR, f"{tid}_surrogate.joblib")
        joblib.dump(prod_surrogate, surr_path)
        surrogate_verifications[tid] = surr_ver
        print(f"      Status={surr_ver['formal_verification_status']} | Completeness={surr_ver['completeness_coverage']} | Conflicts={surr_ver['conflicting_rule_pairs']} | Fidelity={surr_ver['teacher_fidelity_accuracy']}")

        # 7. L3 MCAR Missingness Stress Tests
        print("  [L3 Stress Test] Running 10%/25%/50%/75% MCAR Dropout Stress Curves...")
        stress_res = run_missingness_stress_test(
            pipeline_builder=prod_builder,
            X=X,
            y=y,
            classifier_cls=best_primary["cls"],
            clf_kwargs=best_primary["kwargs"],
            feature_names=base_cols,
            seed=SEED,
        )
        stress_results[tid] = stress_res

        # 8. L8 Gaussian Noise Robustness & Subgroup Bias Audit
        print("  [L8 Robustness & Bias] Running Noise Perturbation & Subgroup Audits...")
        noise_res = run_gaussian_noise_audit(
            pipeline=final_pipeline,
            X_sample=X,
            feature_names=transformed_feature_names,
            sigmas=CONFIG["robustness_and_bias"]["noise_sigmas"],
            n_repeats=CONFIG["robustness_and_bias"]["noise_mc_repeats"],
            seed=SEED,
        )
        noise_results[tid] = noise_res

        X_clean_audit, _, _ = load_stateless_numeric_for_audit(tid, DATA_DIR)
        bias_res = run_subgroup_bias_audit(tid, X_clean_audit, y, final_oof_probs)
        bias_results[tid] = bias_res

        # Save per-task summary JSON
        task_metrics = {
            "model_id": tid,
            "model_name": tname,
            "icd10_reference": task["icd10_reference"],
            "selected_model_family": win_fam,
            "low_missingness_filter_applied": use_filter,
            "missingness_indicators_included": use_indicator,
            "base_input_features": base_cols,
            "transformed_features": transformed_feature_names,
            "validation_protocol": "Repeated Stratified K-Fold CV (5x3 = 15 Folds)",
            "metrics": final_eval_metrics,
            "shap_global_importances": shap_ranking,
            "shap_base_expected_value": base_expected_val,
            "artifact_path": pipeline_path,
            "surrogate_artifact_path": surr_path,
        }
        with open(os.path.join(METRICS_DIR, f"{tid}_metrics.json"), "w", encoding="utf-8") as f:
            json.dump(task_metrics, f, indent=2)
        summary_results[tid] = task_metrics

        # Medians metadata (stateless medians cleanly extracted for UI/API missing-field baseline defaults)
        medians = {}
        for col in base_cols:
            if col in X_clean_audit.columns:
                med = pd.to_numeric(X_clean_audit[col], errors="coerce").median()
                medians[col] = round(float(med), 4) if pd.notna(med) else 0.0
            else:
                medians[col] = 0.0

        metadata_export[tid] = {
            "model_name": tname,
            "selected_family": win_fam,
            "icd10_reference": task["icd10_reference"],
            "base_features": base_cols,
            "transformed_features": transformed_feature_names,
            "medians": medians,
        }

    # 9. L7 Explainability Rate & Security Rate Governance Proxies
    with open(os.path.join(BASE_DIR, "configs", "evidence_cards.json"), "r", encoding="utf-8") as f:
        evidence_cards = json.load(f)

    gov_proxies = compute_er_sr_proxies(
        summary_results=summary_results,
        surrogate_verifications=surrogate_verifications,
        crosscheck_results=crosscheck_results,
        evidence_cards_count=len(evidence_cards),
    )

    # Persist all artifact JSONs cleanly
    artifact_writes = {
        "all_models_summary.json": summary_results,
        "model_benchmark_comparison.json": benchmark_report,
        "missingness_ablation.json": missingness_ablation,
        "calibration_ablation.json": calibration_ablation,
        "explainer_crosscheck.json": crosscheck_results,
        "surrogate_verification.json": surrogate_verifications,
        "stress_test_results.json": stress_results,
        "noise_robustness.json": noise_results,
        "subgroup_bias_audit.json": bias_results,
        "governance_proxies.json": gov_proxies,
    }
    for fname, payload in artifact_writes.items():
        with open(os.path.join(METRICS_DIR, fname), "w", encoding="utf-8") as f:
            json.dump(payload, f, indent=2)

    with open(os.path.join(MODELS_DIR, "metadata.json"), "w", encoding="utf-8") as f:
        json.dump(metadata_export, f, indent=2)

    print("\n=================================================================")
    print("FULL L1-L11 TRAINING & GOVERNANCE VERIFICATION COMPLETE")
    print(f"Explainability Rate (ER) Proxy: {gov_proxies['explainability_rate_proxy']}")
    print(f"Security/Privacy Rate (SR) Proxy: {gov_proxies['security_rate_proxy']}")
    print("=================================================================")
    return summary_results


if __name__ == "__main__":
    train_all_models()
