"""
Multi-Explainer Interpretability Module (L2 & L11).
Literature trace:
  - Ortigossa 2024; Chadaga 2024: TreeSHAP (exact & fast) primary + LIME + EBM-native cross-checks.
  - Aiosa 2023: Global SHAP beeswarm summary + local SHAP waterfall attribution.
"""

import os
import numpy as np
import pandas as pd
import shap
from scipy.stats import spearmanr

from src.config import SEED


def _extract_positive_shap_matrix(explainer, X_sample):
    shap_vals = explainer.shap_values(X_sample)
    if isinstance(shap_vals, list):
        vals = np.asarray(shap_vals[1], dtype=float)
    elif len(np.shape(shap_vals)) == 3:
        vals = np.asarray(shap_vals[:, :, 1], dtype=float)
    else:
        vals = np.asarray(shap_vals, dtype=float)

    exp_val = explainer.expected_value
    if isinstance(exp_val, (list, np.ndarray)):
        exp_scalar = float(exp_val[1] if len(exp_val) > 1 else exp_val[0])
    else:
        exp_scalar = float(exp_val)
    return vals, exp_scalar


def compute_global_shap(model, X_sample, feature_names):
    """
    Computes mean absolute TreeSHAP values for global ranking.
    """
    X_arr = np.asarray(X_sample, dtype=float)
    explainer = shap.TreeExplainer(model)
    vals, expected_value = _extract_positive_shap_matrix(explainer, X_arr)

    mean_abs = np.mean(np.abs(vals), axis=0)
    ranking = {}
    for feat, imp in sorted(zip(feature_names, mean_abs), key=lambda x: x[1], reverse=True):
        ranking[feat] = round(float(imp), 4)

    return ranking, round(expected_value, 4)


def save_shap_beeswarm_plot(model, X_sample, feature_names, model_id: str, out_dir: str):
    """
    Generates global SHAP Beeswarm summary plot (L11: Aiosa 2023) saved cleanly to disk.
    """
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    os.makedirs(out_dir, exist_ok=True)
    X_arr = np.asarray(X_sample, dtype=float)
    explainer = shap.TreeExplainer(model)
    vals, _ = _extract_positive_shap_matrix(explainer, X_arr)

    plt.figure(figsize=(8, 5))
    shap.summary_plot(vals, features=X_arr, feature_names=feature_names, max_display=12, show=False)
    plt.title(f"Global TreeSHAP Beeswarm — {model_id}", fontsize=11, pad=10)
    plt.tight_layout()
    out_path = os.path.join(out_dir, f"{model_id}_shap_beeswarm.png")
    plt.savefig(out_path, dpi=150, bbox_inches="tight")
    plt.close()
    return out_path


def explain_patient_instance(model, x_row, feature_names, raw_values=None):
    """
    Computes local TreeSHAP waterfall attributions for a single transformed patient row.
    """
    x_arr = np.asarray(x_row, dtype=float).reshape(1, -1)
    explainer = shap.TreeExplainer(model)
    vals, expected_value = _extract_positive_shap_matrix(explainer, x_arr)
    row_vals = vals[0]

    raw_vec = raw_values if raw_values is not None else x_arr[0]

    risk_drivers = []
    protective_factors = []
    waterfall_steps = []

    for name, sval, rval in zip(feature_names, row_vals, raw_vec):
        s_float = float(sval)
        val_display = "N/A" if (isinstance(rval, float) and np.isnan(rval)) else round(float(rval), 3)
        item = {
            "feature": name,
            "raw_feature": name,
            "value": val_display,
            "shap_attribution": round(s_float, 4),
            "weight": f"{s_float:+.3f}",
            "direction": "risk_elevating" if s_float > 0 else "protective",
        }
        waterfall_steps.append(item)
        if s_float > 0:
            risk_drivers.append(item)
        else:
            protective_factors.append(item)

    risk_drivers.sort(key=lambda x: x["shap_attribution"], reverse=True)
    protective_factors.sort(key=lambda x: x["shap_attribution"])
    waterfall_steps.sort(key=lambda x: abs(x["shap_attribution"]), reverse=True)

    return {
        "base_expected_value": round(expected_value, 4),
        "shap_sum": round(float(np.sum(row_vals)), 4),
        "risk_drivers": risk_drivers,
        "protective_factors": protective_factors,
        "waterfall_steps": waterfall_steps[:10],
    }


def _top_k_jaccard(ranks_a: list, ranks_b: list, k: int = 3) -> float:
    set_a = set(ranks_a[:k])
    set_b = set(ranks_b[:k])
    if not set_a and not set_b:
        return 1.0
    return float(len(set_a.intersection(set_b)) / max(len(set_a.union(set_b)), 1))


def cross_check_explainers(
    tree_model,
    predict_proba_fn,
    X_train_trans: np.ndarray,
    y_train: np.ndarray,
    X_eval_trans: np.ndarray,
    feature_names: list,
    seed: int = SEED,
    max_eval_instances: int = 12,
) -> dict:
    """
    L2 Cross-Check: Compares primary TreeSHAP local attributions against:
      1) LIME (LimeTabularExplainer)
      2) EBM-native (ExplainableBoostingClassifier glassbox contributions)
    Reports Spearman rank correlation and Top-3 Jaccard feature agreement across validation instances.
    """
    # Lazy import training-audit cross-checkers so runtime inference/exe stays lightweight
    from lime.lime_tabular import LimeTabularExplainer
    from interpret.glassbox import ExplainableBoostingClassifier

    X_tr = np.asarray(X_train_trans, dtype=float)
    X_ev = np.asarray(X_eval_trans, dtype=float)[:min(max_eval_instances, len(X_eval_trans))]

    # 1. TreeSHAP values
    shap_explainer = shap.TreeExplainer(tree_model)
    shap_mat, _ = _extract_positive_shap_matrix(shap_explainer, X_ev)

    # 2. EBM-native glassbox fitted strictly on X_train_trans DataFrame with named columns
    X_tr_df = pd.DataFrame(X_tr, columns=feature_names)
    X_ev_df = pd.DataFrame(X_ev, columns=feature_names)
    ebm = ExplainableBoostingClassifier(
        random_state=seed,
        max_bins=64,
        interactions=0,
        outer_bags=4,
    )
    ebm.fit(X_tr_df, y_train)
    ebm_local = ebm.explain_local(X_ev_df)

    # 3. LIME explainer built on training distribution
    lime_exp = LimeTabularExplainer(
        training_data=X_tr,
        feature_names=feature_names,
        class_names=["Negative", "Positive"],
        mode="classification",
        discretize_continuous=True,
        random_state=seed,
    )

    lime_spearmans, lime_jaccards = [], []
    ebm_spearmans, ebm_jaccards = [], []

    for i in range(len(X_ev)):
        shap_vec = np.abs(shap_mat[i])
        shap_order = [feature_names[idx] for idx in np.argsort(-shap_vec)]

        exp_inst = lime_exp.explain_instance(
            X_ev[i],
            predict_proba_fn,
            num_features=len(feature_names),
            num_samples=400,
        )
        local_map = dict(exp_inst.local_exp[1])
        lime_vec = np.array([abs(float(local_map.get(f_idx, 0.0))) for f_idx in range(len(feature_names))])
        lime_order = [feature_names[idx] for idx in np.argsort(-lime_vec)]

        if np.std(shap_vec) > 0 and np.std(lime_vec) > 0:
            rho, _ = spearmanr(shap_vec, lime_vec)
            if not np.isnan(rho):
                lime_spearmans.append(float(rho))
        lime_jaccards.append(_top_k_jaccard(shap_order, lime_order, k=3))

        ebm_data = ebm_local.data(i)
        ebm_names = ebm_data.get("names", [])
        ebm_scores = ebm_data.get("scores", [])
        ebm_map = {n: abs(float(s)) for n, s in zip(ebm_names, ebm_scores)}
        ebm_vec = np.array([ebm_map.get(f, 0.0) for f in feature_names])
        ebm_order = [feature_names[idx] for idx in np.argsort(-ebm_vec)]

        if np.std(shap_vec) > 0 and np.std(ebm_vec) > 0:
            rho_e, _ = spearmanr(shap_vec, ebm_vec)
            if not np.isnan(rho_e):
                ebm_spearmans.append(float(rho_e))
        ebm_jaccards.append(_top_k_jaccard(shap_order, ebm_order, k=3))

    return {
        "n_instances_audited": int(len(X_ev)),
        "treeshap_vs_lime": {
            "mean_spearman_rank_corr": round(float(np.mean(lime_spearmans)) if lime_spearmans else 0.0, 4),
            "mean_top3_jaccard_overlap": round(float(np.mean(lime_jaccards)) if lime_jaccards else 0.0, 4),
        },
        "treeshap_vs_ebm_native": {
            "mean_spearman_rank_corr": round(float(np.mean(ebm_spearmans)) if ebm_spearmans else 0.0, 4),
            "mean_top3_jaccard_overlap": round(float(np.mean(ebm_jaccards)) if ebm_jaccards else 0.0, 4),
        },
    }
