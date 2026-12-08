"""P7 Complete Explainability Audit Orchestrator & GATE G5 Worked Examples (`cdss.explain.p7_runner`, §6 P7).

Purpose:
    Executes the full P7 explainability pipeline across all 4 cohorts (`heart_failure`, `diabetes_early`,
    `ckd`, `ed_triage [SYNTHETIC]`):
      - Path-dependent & Interventional TreeSHAP + additivity verification (tol <= 1e-6)
      - Correlated feature clustering (`|rho| > 0.80`) & Ortigossa (2024) cautions
      - Global Bar, Beeswarm & Dependence plots saved to `reports/figures/`
      - LIME 20-repeat stability + EBM native + Multi-explainer Spearman/Kendall/Top-3 agreement
      - Clinical expectation direction concordance % (explicitly preserving disagreements)
      - Scoped Khan (2024) depth <= 4 CART surrogate verification (accuracy, AUROC, coverage, NOT CP-Net)
      - Faithfulness deletion/insertion AUC & ablation faithfulness margin
      - Physiologic-bounded perturbation & binary-flip explanation stability (Schwarz 2025)
      - Sparsity Index (features to reach 80% cumulative |SHAP| mass) distribution vs 3-5 target
      - 1,000-patient single-instance Prediction + TreeSHAP + Narrative latency (p50/p95/p99)
      - GATE G5: 3 worked patient examples per disease (12 total) with Clinician, Patient & Auditor views.
"""

import json
from pathlib import Path
from typing import Any, Dict, List, Optional

import joblib
import numpy as np
from sklearn.model_selection import train_test_split

from cdss.config import PROJECT_ROOT, get_dataset_config
from cdss.data.registry import CANONICAL_ALIAS_MAP, load
from cdss.eval.latency import benchmark_p7_end_to_end_latency
from cdss.explain.agreement import compute_tri_explainer_agreement
from cdss.explain.ebm_native import extract_ebm_global_and_local, fit_labeled_ebm
from cdss.explain.faithfulness import evaluate_deletion_insertion_curves
from cdss.explain.lime_engine import explain_instance_lime_with_stability
from cdss.explain.narrative import build_three_role_views, generate_bilingual_narrative
from cdss.explain.sanity import evaluate_expectation_concordance
from cdss.explain.shap_engine import (
    compute_treeshap_dual,
    format_local_top_k_table,
    save_p7_global_shap_plots,
)
from cdss.explain.sparsity import summarize_sparsity_distribution
from cdss.explain.stability import evaluate_physiologic_perturbation_stability
from cdss.explain.surrogate_rules import explain_instance_surrogate_rule, verify_surrogate_rules_p7
from cdss.models.bundle import load_versioned_artifact_dir
from cdss.models.thresholds import assign_risk_band
from cdss.seeds import get_global_seed
from src.core.adapter import ClinicalExpectation
from src.data.preprocessing import (
    get_ckd_data_and_pipeline,
    get_diabetes_data_and_pipeline,
    get_heart_failure_data_and_pipeline,
    get_transformed_feature_names,
    get_triage_data_and_pipeline,
)

CANONICAL_KEYS = ("heart_failure", "diabetes_early", "ckd", "ed_triage")


def _load_production_dataset(ds_key: str, clf: Any):
    """Load raw DataFrame compatible with fitted `models/*_pipeline.joblib` preprocessing steps."""
    d_dir = PROJECT_ROOT / "datasets"
    if ds_key == "heart_failure":
        return get_heart_failure_data_and_pipeline(str(d_dir / "pakistan_heart_failure.csv"), clf)
    if ds_key == "diabetes_early":
        return get_diabetes_data_and_pipeline(str(d_dir / "early_stage_diabetes.csv"), clf)
    if ds_key == "ckd":
        return get_ckd_data_and_pipeline(str(d_dir / "chronic_kidney_disease.csv"), clf)
    if ds_key == "ed_triage":
        return get_triage_data_and_pipeline(str(d_dir / "triage.csv"), clf)
    raise ValueError(f"Unsupported canonical key: {ds_key}")


def run_p7_explainability_suite(
    keys: tuple[str, ...] = CANONICAL_KEYS,
    out_metrics_dir: Optional[Path] = None,
    out_figures_dir: Optional[Path] = None,
    lime_repeats: int = 20,
    latency_patients: int = 1000,
    seed: Optional[int] = None,
) -> Dict[str, Any]:
    """Execute full P7 explainability benchmarks & generate GATE G5 worked examples."""
    resolved_seed = get_global_seed() if seed is None else int(seed)
    metrics_dir = (PROJECT_ROOT / "reports" / "metrics") if out_metrics_dir is None else out_metrics_dir
    figs_dir = (PROJECT_ROOT / "reports" / "figures") if out_figures_dir is None else out_figures_dir
    metrics_dir.mkdir(parents=True, exist_ok=True)
    figs_dir.mkdir(parents=True, exist_ok=True)

    summary_out: Dict[str, Any] = {}
    worked_examples_out: Dict[str, Any] = {}

    for ds_key in keys:
        print(f"[P7] Running Explainability Engine on {ds_key}...", flush=True)
        task_id = CANONICAL_ALIAS_MAP[ds_key]
        pipe_path = PROJECT_ROOT / "models" / f"{task_id}_pipeline.joblib"
        pipeline = joblib.load(pipe_path)
        upstream = pipeline[:-1]
        clf = pipeline.named_steps["classifier"]

        X_raw_in, y_raw_obj, base_cols, _ = _load_production_dataset(ds_key, clf)
        y_raw = np.asarray(y_raw_obj, dtype=int)
        _, _, specs = load(ds_key)
        ds_cfg = get_dataset_config(ds_key)

        transformed_names = get_transformed_feature_names(pipeline, base_cols)
        X_trans = np.asarray(upstream.transform(X_raw_in), dtype=float)
        scaler = pipeline.named_steps.get("scaler")
        X_clean = (
            np.asarray(pipeline[:-2].transform(X_raw_in), dtype=float) if scaler is not None else X_trans
        )
        if X_trans.shape[1] != len(transformed_names):
            transformed_names = [f"f{i}" for i in range(X_trans.shape[1])]

        def _predict_clean(arr: np.ndarray) -> np.ndarray:
            arr_in = scaler.transform(arr) if scaler is not None else arr
            return np.asarray(clf.predict_proba(arr_in), dtype=float)

        n_total = len(X_trans)
        if n_total > 120:
            _, eval_idx = train_test_split(
                np.arange(n_total), test_size=120, stratify=y_raw, random_state=resolved_seed
            )
        else:
            eval_idx = np.arange(n_total)
        eval_idx = np.sort(eval_idx)
        X_eval_sub = X_trans[eval_idx]
        X_clean_sub = X_clean[eval_idx]
        y_eval_sub = y_raw[eval_idx]
        _, bg_idx = (
            train_test_split(
                np.arange(n_total),
                test_size=min(50, n_total),
                stratify=y_raw,
                random_state=resolved_seed,
            )
            if n_total > 50
            else (None, np.arange(n_total))
        )
        bg_sub = X_trans[np.sort(bg_idx)]
        median_baseline_clean = np.median(X_clean, axis=0)

        # 1. Dual TreeSHAP + Additivity + Correlated Clusters (|rho| > 0.80)
        dual_shap = compute_treeshap_dual(
            clf=clf,
            X_eval=X_eval_sub,
            feature_names=transformed_names,
            background_data=bg_sub,
            feature_specs=specs,
            correlation_threshold=0.80,
        )
        assert (
            dual_shap["additivity_max_abs_error"] <= 1e-6
        ), f"SHAP additivity exceeded 1e-6 on {ds_key}: {dual_shap['additivity_max_abs_error']}"

        # 2. Global plots (bar, beeswarm, dependence in real clinical units)
        save_p7_global_shap_plots(clf, X_eval_sub, transformed_names, ds_key, figs_dir, X_display=X_clean_sub)

        # 3. Faithfulness (deletion / insertion AUC & random ablation margin in clinical space)
        faith = evaluate_deletion_insertion_curves(
            _predict_clean,
            X_clean_sub[: min(40, len(X_clean_sub))],
            median_baseline_clean,
            dual_shap["shap_logodds"][: min(40, len(X_clean_sub))],
            n_random_orders=5,
            seed=resolved_seed,
        )

        # 4. Stability under physiologic-bounded perturbation & binary flips in clinical units
        from cdss.explain.shap_engine import _extract_positive_shap_matrix as _ext_mat
        import shap as _shap

        _fast_exp = _shap.TreeExplainer(clf, feature_perturbation="tree_path_dependent")

        def _explain_clean(arr: np.ndarray) -> np.ndarray:
            arr_in = scaler.transform(arr) if scaler is not None else arr
            return _ext_mat(_fast_exp, arr_in)[0]

        stab = evaluate_physiologic_perturbation_stability(
            _predict_clean,
            _explain_clean,
            X_clean_sub[: min(40, len(X_clean_sub))],
            X_clean,
            transformed_names,
            feature_specs=specs,
            noise_frac=0.05,
            binary_flip_prob=0.02,
            n_repeats=8,
            seed=resolved_seed,
        )

        # 5. Sparsity Index distribution (features for 80% cumulative |SHAP|)
        sparsity = summarize_sparsity_distribution(dual_shap["shap_logodds"], mass_target=0.80)

        # 6. Clinical expectation concordance % (Spearman invariant to positive scaling; TreeExplainer runs on clf + X_eval_sub)
        exps = [ClinicalExpectation(**e) for e in ds_cfg.get("clinical_expectations", [])]
        concordance = evaluate_expectation_concordance(clf, X_eval_sub, transformed_names, exps)

        # 7. Scoped Khan (2024) Surrogate Rule Verification (stratified 80/20 split, depth <= 4 CART in clinical units)
        y_teacher_probs = _predict_clean(X_clean)[:, 1]
        tr_idx, te_idx = train_test_split(
            np.arange(len(X_clean)), test_size=0.20, stratify=y_raw, random_state=resolved_seed
        )
        surr_tree, surr_rules, surr_verif = verify_surrogate_rules_p7(
            X_clean[tr_idx],
            y_teacher_probs[tr_idx],
            X_clean[te_idx],
            y_teacher_probs[te_idx],
            transformed_names,
            max_depth=4,
            min_samples_leaf=10,
            seed=resolved_seed,
        )

        # 8. EBM native + LIME 20-repeat stability + Tri-explainer Spearman/Kendall/Top-3 agreement
        ebm = fit_labeled_ebm(X_clean[tr_idx], y_raw[tr_idx], transformed_names)
        ag_n = min(10, len(X_clean_sub))
        _, ebm_local_mat = extract_ebm_global_and_local(ebm, X_clean_sub[:ag_n], transformed_names)

        from lime.lime_tabular import LimeTabularExplainer

        lime_mat = np.zeros((ag_n, len(transformed_names)), dtype=float)
        lime_exp = LimeTabularExplainer(
            training_data=X_clean,
            feature_names=transformed_names,
            class_names=["Negative", "Positive"],
            mode="classification",
            discretize_continuous=True,
            random_state=resolved_seed,
        )
        for i in range(ag_n):
            e_i = lime_exp.explain_instance(
                X_clean_sub[i], _predict_clean, num_features=len(transformed_names), num_samples=500
            )
            lm = dict(e_i.local_exp[1])
            lime_mat[i] = [abs(float(lm.get(j, 0.0))) for j in range(len(transformed_names))]

        tri_agr = compute_tri_explainer_agreement(
            dual_shap["shap_logodds"][:ag_n], lime_mat, ebm_local_mat, top_k=3
        )
        lime_stab = explain_instance_lime_with_stability(
            _predict_clean,
            X_clean,
            X_clean_sub[0],
            transformed_names,
            num_samples=1000,
            n_repeats=lime_repeats,
            seed=resolved_seed,
        )

        # 9. End-to-End 1,000-patient CPU Latency Benchmark (Prediction + TreeSHAP + Narrative)
        lat = benchmark_p7_end_to_end_latency(
            pipeline=pipeline, X_eval=X_raw_in, feature_names=transformed_names, n_patients=latency_patients
        )

        # 10. GATE G5: 3 Worked Patient Examples per Disease (Low, closest-to-0.50 Borderline, High risk)
        probs_sub = dual_shap["probs"]
        sorted_idx = np.argsort(probs_sub)
        low_i = int(sorted_idx[0])
        high_i = int(sorted_idx[-1])
        order_mid = np.argsort(np.abs(probs_sub - 0.50))
        mid_i = next(
            (int(i) for i in order_mid if int(i) not in {low_i, high_i}),
            int(sorted_idx[len(sorted_idx) // 2]),
        )
        picked_indices = [low_i, mid_i, high_i]
        labels_en = {s.name: s.label_en for s in specs}
        labels_ur = {s.name: s.label_ur for s in specs}
        _, v251_card, _, v251_dh = load_versioned_artifact_dir(ds_key, "v2.5.1")

        examples: List[Dict[str, Any]] = []
        for stratum_label, p_idx in zip(
            ["Low-Risk Example", "Borderline/Moderate Example", "High-Risk Example"], picked_indices
        ):
            p_val = float(probs_sub[p_idx])
            band_key, band_lbl = assign_risk_band(p_val)
            local_tbl = format_local_top_k_table(
                X_clean_sub[p_idx],
                dual_shap["shap_logodds"][p_idx],
                dual_shap["shap_prob_scaled"][p_idx],
                transformed_names,
                unit_map=dual_shap["unit_map"],
                clusters=dual_shap["correlation_clusters"],
                feat_to_cluster=dual_shap["cluster_feature_map"],
                top_k=5,
            )
            narr = generate_bilingual_narrative(
                local_tbl["top_k_table"],
                p_val,
                cluster_warnings=local_tbl["correlated_cluster_warnings"],
                feature_labels_en=labels_en,
                feature_labels_ur=labels_ur,
            )
            surr_rule = explain_instance_surrogate_rule(surr_tree, X_clean_sub[p_idx], transformed_names)
            role_views = build_three_role_views(
                prob=p_val,
                risk_band_key=band_key,
                risk_band_label=band_lbl,
                top_k_table=local_tbl["top_k_table"],
                narrative_bilingual=narr,
                surrogate_rule=surr_rule,
                expectation_concordance_pct=concordance["concordance_pct"],
                model_version="v2.5.1",
                model_family=type(clf).__name__,
                config_sha256=str(v251_card.get("config_sha256", "")),
                data_sha256=v251_dh,
                shap_additivity_error=dual_shap["additivity_max_abs_error"],
            )
            examples.append(
                {
                    "example_stratum": stratum_label,
                    "sample_index": int(eval_idx[p_idx]),
                    "true_label": int(y_eval_sub[p_idx]),
                    "predicted_probability": round(p_val, 4),
                    "role_views": role_views,
                    "correlated_clusters_grouped": local_tbl["cluster_grouped_shap"],
                }
            )

        worked_examples_out[ds_key] = {
            "dataset_key": ds_key,
            "synthetic_cohort": ds_key == "ed_triage",
            "worked_examples": examples,
        }

        summary_out[ds_key] = {
            "dataset_key": ds_key,
            "synthetic_cohort": ds_key == "ed_triage",
            "model_family_explained": type(clf).__name__,
            "treeshap": {
                "path_dependent_additivity_max_abs_err": dual_shap["additivity_max_abs_error"],
                "interventional_additivity_max_abs_err": dual_shap["interventional_additivity_max_abs_error"],
                "path_vs_interventional_global_spearman": dual_shap["path_vs_interventional_global_spearman"],
                "correlation_clusters_gt_080": dual_shap["correlation_clusters"],
            },
            "lime_20_repeat_stability": lime_stab,
            "tri_explainer_agreement": {
                "shap_vs_lime": {k: v for k, v in tri_agr["shap_vs_lime"].items() if k != "per_patient"},
                "shap_vs_ebm": {k: v for k, v in tri_agr["shap_vs_ebm"].items() if k != "per_patient"},
                "lime_vs_ebm": {k: v for k, v in tri_agr["lime_vs_ebm"].items() if k != "per_patient"},
            },
            "clinical_expectation_concordance": concordance,
            "surrogate_rule_verification": surr_verif,
            "faithfulness": faith,
            "perturbation_stability": stab,
            "sparsity_80pct": sparsity,
            "cpu_latency_1000_patients": lat,
        }

    (metrics_dir / "p7_explainability_summary.json").write_text(
        json.dumps(summary_out, indent=2), encoding="utf-8"
    )
    (metrics_dir / "p7_worked_examples.json").write_text(
        json.dumps(worked_examples_out, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    return {"summary": summary_out, "worked_examples": worked_examples_out}
