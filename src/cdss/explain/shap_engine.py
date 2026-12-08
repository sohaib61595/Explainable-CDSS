"""Deterministic TreeSHAP attribution engine with log-odds/probability dual output & cluster alerts (`cdss.explain.shap_engine`, L2, §4, P7).

Purpose:
    Serves `shap.TreeExplainer` with `feature_perturbation='tree_path_dependent'` (default exact path method)
    plus an `'interventional'` background variant comparison for correlated features (`|rho| > 0.8` Spearman).
    Asserts log-odds & probability additivity and emits correlated-cluster warnings per Ortigossa (2024).
"""

from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.special import expit
from scipy.stats import spearmanr
import shap

from cdss.data.schema import FeatureSpec
from src.models.explain import (
    _extract_positive_shap_matrix,
    compute_global_shap,
    explain_patient_instance,
    save_shap_beeswarm_plot,
)


def compute_correlation_clusters(
    X_data: Any, feature_names: Sequence[str], threshold: float = 0.80
) -> Tuple[List[List[str]], Dict[str, int]]:
    """Group strongly correlated features (`|Spearman rho| > threshold`) into clusters (Ortigossa 2024)."""
    df = (
        X_data
        if isinstance(X_data, pd.DataFrame)
        else pd.DataFrame(np.asarray(X_data, dtype=float), columns=feature_names)
    )
    corr = df.corr(method="spearman", numeric_only=True).to_numpy(dtype=float)
    n_cols = len(feature_names)
    adj: Dict[int, List[int]] = {i: [] for i in range(n_cols)}
    for i in range(n_cols):
        for j in range(i + 1, n_cols):
            val = corr[i, j]
            if np.isfinite(val) and abs(val) > threshold:
                adj[i].append(j)
                adj[j].append(i)

    visited = [False] * n_cols
    clusters: List[List[str]] = []
    feat_to_cluster: Dict[str, int] = {}
    for start in range(n_cols):
        if visited[start]:
            continue
        stack = [start]
        visited[start] = True
        comp: List[str] = []
        while stack:
            node = stack.pop()
            comp.append(str(feature_names[node]))
            for nxt in adj[node]:
                if not visited[nxt]:
                    visited[nxt] = True
                    stack.append(nxt)
        if len(comp) > 1:
            cid = len(clusters)
            clusters.append(sorted(comp))
            for cname in comp:
                feat_to_cluster[cname] = cid
    return clusters, feat_to_cluster


def aggregate_cluster_shap(
    shap_vec: np.ndarray, feature_names: Sequence[str], clusters: Sequence[Sequence[str]]
) -> List[Dict[str, Any]]:
    """Sum signed and absolute SHAP attributions across each correlated feature cluster (`|rho| > 0.80`)."""
    name_to_idx = {str(f): idx for idx, f in enumerate(feature_names)}
    grouped: List[Dict[str, Any]] = []
    for cid, members in enumerate(clusters):
        signed_sum = sum(float(shap_vec[name_to_idx[m]]) for m in members if m in name_to_idx)
        abs_sum = sum(abs(float(shap_vec[name_to_idx[m]])) for m in members if m in name_to_idx)
        grouped.append(
            {
                "cluster_id": cid,
                "members": list(members),
                "cluster_signed_shap": round(signed_sum, 4),
                "cluster_abs_shap": round(abs_sum, 4),
            }
        )
    grouped.sort(key=lambda item: float(item["cluster_abs_shap"]), reverse=True)
    return grouped


def compute_treeshap_dual(
    clf: Any,
    X_eval: np.ndarray,
    feature_names: Sequence[str],
    background_data: Optional[np.ndarray] = None,
    feature_specs: Optional[Sequence[FeatureSpec]] = None,
    correlation_threshold: float = 0.80,
) -> Dict[str, Any]:
    """Run path-dependent TreeSHAP (log-odds) + interventional TreeSHAP (probability) & check additivity.

    Returns:
        Dictionary containing `shap_logodds`, `base_logodds`, `shap_prob_scaled`, `interventional_prob_shap`,
        `additivity_max_abs_error`, `correlation_clusters`, and `cluster_feature_map`.
    """
    X_arr = np.asarray(X_eval, dtype=float)
    exp_td = shap.TreeExplainer(clf, feature_perturbation="tree_path_dependent")
    vals_td, base_td = _extract_positive_shap_matrix(exp_td, X_arr)
    probs = clf.predict_proba(X_arr)[:, 1]

    # Exact additivity verification in probability space via sigmoid(sum(phi) + base)
    reconstructed_prob = expit(np.sum(vals_td, axis=1) + base_td)
    additivity_err = float(np.max(np.abs(reconstructed_prob - probs))) if len(X_arr) else 0.0

    # Linear probability-space decomposition preserving signed proportions relative to baseline prior
    p_base = float(expit(base_td))
    denom_margin = np.sum(vals_td, axis=1)
    prob_deltas = np.zeros_like(vals_td)
    for row_i in range(len(X_arr)):
        d_m = float(denom_margin[row_i])
        if abs(d_m) > 1e-12:
            prob_deltas[row_i] = vals_td[row_i] * ((float(probs[row_i]) - p_base) / d_m)

    bg = X_arr[: min(30, len(X_arr))] if background_data is None else np.asarray(background_data, dtype=float)
    exp_int = shap.TreeExplainer(
        clf, data=bg, feature_perturbation="interventional", model_output="probability"
    )
    vals_int, base_int = _extract_positive_shap_matrix(exp_int, X_arr)
    int_err = float(np.max(np.abs((np.sum(vals_int, axis=1) + base_int) - probs))) if len(X_arr) else 0.0

    # Compare path-dependent vs interventional mean |SHAP| ranking agreement
    td_mean = np.mean(np.abs(vals_td), axis=0)
    int_mean = np.mean(np.abs(vals_int), axis=0)
    rho_cmp, _ = spearmanr(td_mean, int_mean)
    cmp_rho = 1.0 if np.isnan(rho_cmp) else round(float(rho_cmp), 4)

    clusters, feat_map = compute_correlation_clusters(
        bg if len(bg) >= 5 else X_arr, feature_names, threshold=correlation_threshold
    )
    unit_map = {s.name: s.unit for s in (feature_specs or [])}

    return {
        "shap_logodds": vals_td,
        "base_logodds": float(base_td),
        "base_prob": float(p_base),
        "shap_prob_scaled": prob_deltas,
        "interventional_prob_shap": vals_int,
        "interventional_base_prob": float(base_int),
        "additivity_max_abs_error": additivity_err,
        "interventional_additivity_max_abs_error": int_err,
        "path_vs_interventional_global_spearman": cmp_rho,
        "correlation_clusters": clusters,
        "cluster_feature_map": feat_map,
        "unit_map": unit_map,
        "probs": probs,
    }


def format_local_top_k_table(
    x_row: np.ndarray,
    logodds_row: np.ndarray,
    prob_delta_row: np.ndarray,
    feature_names: Sequence[str],
    unit_map: Optional[Dict[str, str]] = None,
    clusters: Optional[Sequence[Sequence[str]]] = None,
    feat_to_cluster: Optional[Dict[str, int]] = None,
    top_k: int = 5,
) -> Dict[str, Any]:
    """Format local top-k driver table with values, units, log-odds/prob attributions, & cluster cautions."""
    units = unit_map or {}
    c_map = feat_to_cluster or {}
    c_list = clusters or []
    rows: List[Dict[str, Any]] = []
    cluster_warnings: List[str] = []
    seen_cids = set()

    for idx, fname in enumerate(feature_names):
        phi = float(logodds_row[idx])
        p_delta = float(prob_delta_row[idx])
        cid = c_map.get(str(fname))
        rows.append(
            {
                "feature": str(fname),
                "value": round(float(x_row[idx]), 4) if np.isfinite(x_row[idx]) else None,
                "unit": units.get(str(fname), "unitless"),
                "direction": "risk_elevating" if phi > 0 else ("protective" if phi < 0 else "neutral"),
                "log_odds_phi": round(phi, 4),
                "prob_delta": round(p_delta, 4),
                "correlated_cluster_id": cid,
            }
        )

    rows.sort(key=lambda r: abs(float(r["log_odds_phi"])), reverse=True)
    top_rows = rows[:top_k]
    for item in top_rows:
        cid = item["correlated_cluster_id"]
        if cid is not None and cid not in seen_cids and cid < len(c_list):
            seen_cids.add(cid)
            members = ", ".join(c_list[cid])
            cluster_warnings.append(
                f"Independence caveat (Ortigossa 2024): '{item['feature']}' belongs to correlated cluster [{members}] (|rho| > 0.80); interpret group impact jointly."
            )

    return {
        "top_k_table": top_rows,
        "correlated_cluster_warnings": cluster_warnings,
        "cluster_grouped_shap": aggregate_cluster_shap(logodds_row, feature_names, c_list) if c_list else [],
    }


def save_p7_global_shap_plots(
    clf: Any,
    X_eval: np.ndarray,
    feature_names: Sequence[str],
    disease_key: str,
    out_dir: Path,
    X_display: Optional[np.ndarray] = None,
) -> Dict[str, Path]:
    """Generate and save global SHAP mean |phi| bar, beeswarm, and top-feature dependence plots."""
    out_dir.mkdir(parents=True, exist_ok=True)
    X_arr = np.asarray(X_eval, dtype=float)
    X_disp = X_arr if X_display is None else np.asarray(X_display, dtype=float)
    explainer = shap.TreeExplainer(clf, feature_perturbation="tree_path_dependent")
    vals, _ = _extract_positive_shap_matrix(explainer, X_arr)
    names = list(feature_names)
    mean_abs = np.mean(np.abs(vals), axis=0)
    order = np.argsort(mean_abs)[::-1]
    tag = " [SYNTHETIC]" if disease_key == "ed_triage" else ""

    # 1. Mean |SHAP| bar plot
    top_n = min(12, len(names))
    fig, ax = plt.subplots(figsize=(8, 4.8))
    top_idx = order[:top_n][::-1]
    ax.barh([names[i] for i in top_idx], [float(mean_abs[i]) for i in top_idx], color="#005c55")
    ax.set_xlabel("Mean |TreeSHAP value| (log-odds)")
    ax.set_title(f"Global Feature Importance (Mean |SHAP|) — {disease_key}{tag}")
    ax.grid(axis="x", alpha=0.25)
    fig.tight_layout()
    bar_path = out_dir / f"{disease_key}_shap_bar.png"
    fig.savefig(bar_path, dpi=150)
    plt.close(fig)

    # 2. Beeswarm plot
    plt.figure(figsize=(8, 4.8))
    shap.summary_plot(vals, features=X_disp, feature_names=names, max_display=12, show=False)
    plt.title(f"Global TreeSHAP Beeswarm — {disease_key}{tag}", fontsize=11, pad=10)
    plt.tight_layout()
    bee_path = out_dir / f"{disease_key}_shap_beeswarm_p7.png"
    plt.savefig(bee_path, dpi=150, bbox_inches="tight")
    plt.close()

    # 3. Dependence plot for top driver colored by secondary feature
    top_f = int(order[0])
    color_f = int(order[1]) if len(order) > 1 else int(order[0])
    fig_d, ax_d = plt.subplots(figsize=(7, 4.5))
    sc = ax_d.scatter(
        X_disp[:, top_f],
        vals[:, top_f],
        c=X_disp[:, color_f],
        cmap="coolwarm",
        alpha=0.75,
        edgecolors="k",
        linewidths=0.3,
    )
    cbar = fig_d.colorbar(sc, ax=ax_d)
    cbar.set_label(names[color_f])
    ax_d.axhline(0.0, color="#64748b", linestyle="--", linewidth=1)
    unit_suffix = "(model input space)" if X_display is None else "(clinical input units)"
    ax_d.set_xlabel(f"{names[top_f]} {unit_suffix}")
    ax_d.set_ylabel(f"SHAP log-odds contribution for {names[top_f]}")
    ax_d.set_title(f"TreeSHAP Dependence Plot — {disease_key}{tag}: {names[top_f]}")
    ax_d.grid(alpha=0.25)
    fig_d.tight_layout()
    dep_path = out_dir / f"{disease_key}_shap_dependence.png"
    fig_d.savefig(dep_path, dpi=150)
    plt.close(fig_d)

    return {"bar": bar_path, "beeswarm": bee_path, "dependence": dep_path}


__all__ = [
    "aggregate_cluster_shap",
    "compute_correlation_clusters",
    "compute_global_shap",
    "compute_treeshap_dual",
    "explain_patient_instance",
    "format_local_top_k_table",
    "save_p7_global_shap_plots",
    "save_shap_beeswarm_plot",
]
