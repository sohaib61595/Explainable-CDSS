"""Structured CSV table & publication figure exporters (`cdss.eval.reporting`, §4, §6 P6).

Purpose:
    Generates Markdown/CSV summary tables and evaluation figures strictly from executed JSON metrics
    under `reports/metrics/` so docs, UI, and reports share zero hand-edited tables (`Rule #1`).
"""

import json
from pathlib import Path
from typing import Any, Dict, List

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from cdss.config import PROJECT_ROOT


def export_summary_metrics_csv(
    out_path: Path = PROJECT_ROOT / "reports" / "tables" / "model_summary.csv",
) -> Path:
    """Read `reports/metrics/all_models_summary.json` and save flat CSV summary table."""
    src_json = PROJECT_ROOT / "reports" / "metrics" / "all_models_summary.json"
    if not src_json.exists():
        raise FileNotFoundError(f"Missing summary metrics artifact: {src_json}")
    data: Dict[str, dict] = json.loads(src_json.read_text(encoding="utf-8"))
    rows = []
    for tid, entry in data.items():
        m = entry["metrics"]
        rows.append(
            {
                "disease_id": tid,
                "model_family": entry["selected_model_family"],
                "synthetic_tag": "SYNTHETIC" if tid == "triage_acuity" else "REAL",
                "n_samples": m["n_samples"],
                "roc_auc": m["roc_auc"],
                "brier_score": m["brier_score"],
                "ece": m["ece"],
                "accuracy": m["accuracy"],
                "latency_ms": m["inference_latency_ms_per_patient"],
            }
        )
    out_path.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_csv(out_path, index=False)
    return out_path


def export_all_p5_p6_tables_and_figures(root_dir: Path = PROJECT_ROOT) -> Dict[str, Path]:
    """Regenerate P5/P6 CSV tables and PNG figures cleanly from `reports/metrics/*.json`."""
    metrics_dir = root_dir / "reports" / "metrics"
    tables_dir = root_dir / "reports" / "tables"
    figs_dir = root_dir / "reports" / "figures"
    tables_dir.mkdir(parents=True, exist_ok=True)
    figs_dir.mkdir(parents=True, exist_ok=True)

    outputs: Dict[str, Path] = {}
    if (metrics_dir / "all_models_summary.json").exists():
        outputs["model_summary"] = export_summary_metrics_csv(tables_dir / "model_summary.csv")

    p5_sel_path = metrics_dir / "p5_model_selection.json"
    if p5_sel_path.exists():
        sel_data = json.loads(p5_sel_path.read_text(encoding="utf-8"))
        rows: List[Dict[str, Any]] = []
        for ds_key, entry in sel_data.items():
            chosen = entry["selection"]["selected_model_key"]
            for m_key, m_vals in entry["models"].items():
                rows.append(
                    {
                        "dataset_key": ds_key,
                        "cohort_type": "SYNTHETIC" if ds_key == "ed_triage" else "REAL",
                        "model_key": m_key,
                        "selected_1se": m_key == chosen,
                        "log_loss_mean": m_vals["nested_cv_log_loss_mean"],
                        "log_loss_se": m_vals["nested_cv_log_loss_se"],
                        "roc_auc": m_vals["nested_cv_roc_auc_mean"],
                        "roc_auc_95ci": f"{m_vals['roc_auc_95ci'][0]}-{m_vals['roc_auc_95ci'][1]}",
                        "auprc": m_vals["pooled_auprc"],
                        "brier": m_vals["pooled_brier"],
                        "ece": m_vals["pooled_ece"],
                        "f2_threshold": m_vals["f2_threshold"],
                        "f2_score": m_vals["f2_score"],
                        "sens90_threshold": m_vals["sens90_threshold"],
                        "sens90_specificity": m_vals["sens90_spec"],
                        "dca_opt_min": m_vals["dca_range"][0],
                        "dca_opt_max": m_vals["dca_range"][1],
                    }
                )
        p5_csv = tables_dir / "p5_model_benchmark.csv"
        pd.DataFrame(rows).to_csv(p5_csv, index=False)
        outputs["p5_model_benchmark"] = p5_csv

    ab_path = metrics_dir / "p6_ablations.json"
    if ab_path.exists():
        ab_data = json.loads(ab_path.read_text(encoding="utf-8"))
        ab_rows: List[Dict[str, Any]] = []
        for group_name, sub_map in ab_data.items():
            for exp_key, variants in sub_map.items():
                for var_name, m_obj in variants.items():
                    if not isinstance(m_obj, dict) or "roc_auc" not in m_obj:
                        continue
                    ab_rows.append(
                        {
                            "ablation_family": group_name,
                            "subject": exp_key,
                            "variant": var_name,
                            "n_samples": m_obj["n_samples"],
                            "roc_auc": m_obj["roc_auc"],
                            "auprc": m_obj["auprc"],
                            "log_loss": m_obj["log_loss"],
                            "brier_score": m_obj["brier_score"],
                            "ece": m_obj["ece"],
                            "cal_slope": m_obj["calibration_slope"],
                            "cal_intercept": m_obj["calibration_intercept"],
                        }
                    )
        ab_csv = tables_dir / "p6_ablations_summary.csv"
        pd.DataFrame(ab_rows).to_csv(ab_csv, index=False)
        outputs["p6_ablations_summary"] = ab_csv

        # Plot SMOTE calibration cost comparison across imbalanced cohorts
        smote_map = ab_data.get("smote_calibration_cost", {})
        if smote_map:
            keys = sorted(smote_map.keys())
            no_smote_ece = [smote_map[k]["no_smote_default"]["ece"] for k in keys]
            smote_ece = [smote_map[k]["smote_train_fold"]["ece"] for k in keys]
            bsmote_ece = [smote_map[k]["borderline_smote_train_fold"]["ece"] for k in keys]

            fig, ax = plt.subplots(figsize=(10, 4.5))
            x = list(range(len(keys)))
            w = 0.25
            ax.bar([i - w for i in x], no_smote_ece, width=w, color="#005c55", label="No SMOTE (Default)")
            ax.bar(x, smote_ece, width=w, color="#d97706", label="SMOTE (Train-Fold Only)")
            ax.bar([i + w for i in x], bsmote_ece, width=w, color="#b91c1c", label="Borderline-SMOTE")
            ax.set_xticks(x)
            ax.set_xticklabels(keys, rotation=20, ha="right", fontsize=8)
            ax.set_ylabel("Expected Calibration Error (ECE, lower better)")
            ax.set_title("Calibration Cost of Oversampling inside CV Folds (Gencer 2026 Ablation)")
            ax.legend(fontsize=8)
            ax.grid(axis="y", alpha=0.25)
            fig.tight_layout()
            smote_fig = figs_dir / "p6_smote_calibration_cost.png"
            fig.savefig(smote_fig, dpi=150)
            plt.close(fig)
            outputs["p6_smote_calibration_cost"] = smote_fig

    sub_path = metrics_dir / "p6_subgroups.json"
    if sub_path.exists():
        sub_data = json.loads(sub_path.read_text(encoding="utf-8"))
        s_rows = []
        for ds_key, payload in sub_data.items():
            for sg_key, sg in payload["subgroups"].items():
                s_rows.append(
                    {
                        "dataset_key": ds_key,
                        "subgroup": sg.get("subgroup", sg_key),
                        "n_samples": sg.get("n_samples", 0),
                        "n_positives": sg.get("n_positives", 0),
                        "roc_auc": sg.get("roc_auc"),
                        "roc_auc_95ci": str(sg.get("roc_auc_95ci", "")),
                        "brier_score": sg.get("brier_score"),
                        "status": sg.get("status"),
                    }
                )
        s_csv = tables_dir / "p6_subgroups_summary.csv"
        pd.DataFrame(s_rows).to_csv(s_csv, index=False)
        outputs["p6_subgroups_summary"] = s_csv

    lc_path = metrics_dir / "p6_learning_curves.json"
    if lc_path.exists():
        lc_data = json.loads(lc_path.read_text(encoding="utf-8"))
        lc_rows = [row for rows in lc_data.values() for row in rows]
        lc_csv = tables_dir / "p6_learning_curves.csv"
        pd.DataFrame(lc_rows).to_csv(lc_csv, index=False)
        outputs["p6_learning_curves"] = lc_csv

        fig, axes = plt.subplots(2, 2, figsize=(10, 7))
        ds_order = ["heart_failure", "diabetes_early", "ckd", "ed_triage"]
        for ax, ds_key in zip(axes.ravel(), ds_order):
            pts = lc_data.get(ds_key, [])
            xs = [p["mean_train_samples"] for p in pts if p["mean_val_roc_auc"] is not None]
            ys = [p["mean_val_roc_auc"] for p in pts if p["mean_val_roc_auc"] is not None]
            tag = " [SYNTHETIC]" if ds_key == "ed_triage" else ""
            if xs:
                ax.plot(xs, ys, "o-", color="#005c55", lw=2)
            ax.set_title(f"Learning Curve: {ds_key}{tag}", fontsize=9)
            ax.set_xlabel("Training Fold Samples", fontsize=8)
            ax.set_ylabel("Validation ROC-AUC", fontsize=8)
            ax.set_ylim(0.5, 1.02)
            ax.grid(alpha=0.25)
        fig.tight_layout()
        lc_fig = figs_dir / "p6_learning_curves.png"
        fig.savefig(lc_fig, dpi=150)
        plt.close(fig)
        outputs["p6_learning_curves_fig"] = lc_fig

    cmp_path = metrics_dir / "p6_model_comparisons.json"
    if cmp_path.exists():
        cmp_data = json.loads(cmp_path.read_text(encoding="utf-8"))
        c_rows = []
        for ds_key, payload in cmp_data.items():
            res = payload["result"]
            c_rows.append({"dataset_key": ds_key, "comparison": payload["comparison"], **res})
        c_csv = tables_dir / "p6_comparisons.csv"
        pd.DataFrame(c_rows).to_csv(c_csv, index=False)
        outputs["p6_comparisons"] = c_csv

    return outputs


__all__ = ["export_all_p5_p6_tables_and_figures", "export_summary_metrics_csv"]
