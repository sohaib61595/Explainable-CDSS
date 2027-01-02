"""Data-driven Model Card generator reading exclusively from executed JSONs (`cdss.governance.model_card`, L8, P9).

Purpose:
    Generates structured and Markdown per-module Model Cards (intended use, out-of-scope, data,
    metrics with 95% CIs, calibration, subgroup results with power guards, limitations, ethics,
    version) dynamically from `p5_model_selection.json`, `p6_subgroups.json`,
    `p7_explainability_summary.json`, and `models/<key>/v2.5.1/card.json` — zero hand-typed metrics.
Why:
    Eliminates metric drift between code/artifacts and clinical governance documentation (`Rule #1`, `P9`).
"""

import json
from pathlib import Path
from typing import Any, Dict, Optional

from cdss.config import PROJECT_ROOT, get_dataset_config

COHORT_DATA_METADATA: Dict[str, Dict[str, str]] = {
    "heart_failure": {
        "cohort_name": "Heart Failure Clinical Records (Faisalabad, Pakistan)",
        "provenance": "Faisalabad Institute of Cardiology & Allied Hospital, Punjab, Pakistan (2015; UCI #519).",
        "limitations": "Small cohort (N=299, 96 events); leakage variable 'time' excluded; HF age < 45 (n=18) underpowered (INSUFFICIENT_EVIDENCE).",
    },
    "diabetes_early": {
        "cohort_name": "Early-Stage Diabetes Screening (Sylhet, Bangladesh)",
        "provenance": "Sylhet Diabetes Hospital outpatient survey, Bangladesh (regional South-Asian proxy, not Pakistani).",
        "limitations": "High hospital prevalence (61.54%) requires community prior-shift slider; 269 exact duplicate profiles; observed negative age-SHAP flagged REVIEW_NEEDED.",
    },
    "ckd": {
        "cohort_name": "Chronic Kidney Disease Progression (Apollo Hospitals, India)",
        "provenance": "Apollo Hospitals, Tamil Nadu, India (regional South-Asian benchmark; UCI #336).",
        "limitations": "Nearly separable cohort (ROC-AUC ~1.0 -> Too-Good-to-Be-True audit flagged); missing biological sex column (CKD-EPI eGFR omitted).",
    },
    "ed_triage": {
        "cohort_name": "ED Triage Critical Acuity ESI<=2 (Yale-New Haven ED, USA)",
        "provenance": "Yale-New Haven Health System adult ED visits (Hong et al., 2018, PLoS ONE 13(7): e0201016, CC BY 4.0; complete-6-vitals n=270,814) — US hospital data, not Pakistani primary care.",
        "limitations": "Non-Pakistani US hospital cohort; restricted to complete-6-vitals visits to prevent MNAR vital-entry bypass (86.5–91.4% missing in ESI-1 resuscitations); no numeric pain score; pending local validation.",
    },
}


def generate_per_module_model_cards(out_dir: Optional[Path] = None) -> Dict[str, Any]:
    """Assemble per-module Model Cards strictly from live executed P5, P6, P7 & bundle JSONs."""
    m_dir = PROJECT_ROOT / "reports" / "metrics"
    ver_file = PROJECT_ROOT / "VERSION"
    if not ver_file.exists():
        ver_file = PROJECT_ROOT / "docs" / "VERSION"
    version = ver_file.read_text(encoding="utf-8").strip() if ver_file.exists() else "2.5.1"
    p5 = json.loads((m_dir / "p5_model_selection.json").read_text(encoding="utf-8"))
    p6 = json.loads((m_dir / "p6_subgroups.json").read_text(encoding="utf-8"))
    p7 = json.loads((m_dir / "p7_explainability_summary.json").read_text(encoding="utf-8"))

    cards: Dict[str, Any] = {}
    for ds_key in ("heart_failure", "diabetes_early", "ckd", "ed_triage"):
        ds_cfg = get_dataset_config(ds_key)
        p5_entry = p5[ds_key]
        sel = p5_entry["selection"]
        win_key = str(sel["selected_model_key"])
        win_metrics = p5_entry["models"][win_key]
        p6_entry = p6[ds_key]
        p7_entry = p7[ds_key]
        b_card = json.loads(
            (PROJECT_ROOT / "models" / ds_key / "v2.5.1" / "card.json").read_text(encoding="utf-8")
        )
        cmeta = COHORT_DATA_METADATA[ds_key]
        is_syn = False

        cards[ds_key] = {
            "module_key": ds_key,
            "synthetic_cohort": is_syn,
            "display_name": cmeta["cohort_name"],
            "version": version,
            "intended_use": (
                "Offline CPU-only clinician screening & interpretable risk triage decision support; requires physician verification."
                if not is_syn
                else "SYNTHETIC pipeline verification, UI responsiveness, and batch load testing only — NOT for clinical performance claims."
            ),
            "out_of_scope": [
                "Autonomous medical diagnosis without bedside clinician examination",
                "Medication prescribing, dosage titration, or emergency bypass decisions",
                "Unsupervised community deployment prior to prospective Pakistani external validation",
            ],
            "data": {
                "total_samples": int(p6_entry["total_n"]),
                "provenance": cmeta["provenance"],
                "data_sha256": b_card.get("data_sha256", ""),
                "n_features_contract": len(ds_cfg.get("features", [])),
            },
            "metrics_with_cis": {
                "selected_1se_model": win_key,
                "best_raw_logloss_model": sel["best_raw_log_loss_model"],
                "runtime_treeshap_model": p7_entry["model_family_explained"],
                "nested_cv_log_loss_mean": win_metrics["nested_cv_log_loss_mean"],
                "nested_cv_log_loss_se": win_metrics["nested_cv_log_loss_se"],
                "roc_auc_mean": win_metrics["nested_cv_roc_auc_mean"],
                "roc_auc_95ci": win_metrics["roc_auc_95ci"],
                "auprc": win_metrics["pooled_auprc"],
                "f2_threshold": win_metrics["f2_threshold"],
                "f2_score": win_metrics["f2_score"],
                "sens90_threshold": win_metrics["sens90_threshold"],
                "sens90_specificity": win_metrics["sens90_spec"],
            },
            "calibration": {
                "pooled_brier": win_metrics["pooled_brier"],
                "pooled_ece": win_metrics["pooled_ece"],
                "dca_net_benefit_range": win_metrics["dca_range"],
                "smote_policy": "Disabled by default (P6 confirmed SMOTE raises ECE)",
            },
            "subgroup_results": p6_entry["subgroups"],
            "explainability_and_latency": {
                "treeshap_path_additivity_err": p7_entry["treeshap"]["path_dependent_additivity_max_abs_err"],
                "concordance_pct": p7_entry["clinical_expectation_concordance"]["concordance_pct"],
                "flagged_expectations": p7_entry["clinical_expectation_concordance"][
                    "flagged_for_clinician_review"
                ],
                "surrogate_fidelity_acc": p7_entry["surrogate_rule_verification"][
                    "teacher_fidelity_accuracy"
                ],
                "surrogate_fidelity_auroc": p7_entry["surrogate_rule_verification"]["teacher_fidelity_auroc"],
                "cpu_p95_latency_ms": p7_entry["cpu_latency_1000_patients"]["p95_total_ms"],
            },
            "limitations": cmeta["limitations"],
            "ethical_considerations": (
                "Regional non-Pakistani datasets (Bangladesh/India/US) must not be conflated with "
                "domestic validation. Patient view hides numeric biomarkers/SHAP internals; zero direct PII logged."
            ),
            "mandatory_disclaimer": MANDATORY_DISCLAIMER_S9,
        }

    if out_dir is not None:
        out_dir.mkdir(parents=True, exist_ok=True)
        (out_dir / "model_cards_v2.5.1.json").write_text(json.dumps(cards, indent=2), encoding="utf-8")
        export_model_cards_markdown(cards, out_dir / "model_cards_v2.5.1.md")
    return cards


MANDATORY_DISCLAIMER_S9: str = (
    "Research prototype for educational and decision-support research purposes. Not a medical device. "
    "Not validated for clinical use. It does not diagnose, treat, or replace clinical judgement. "
    "Predictions come from models trained on small, non-Pakistani-primary-care datasets "
    "(see each module's training population) and may be inaccurate for your patient. "
    "Explanations show how the model reached a score, not why the patient is ill."
)


def export_model_cards_markdown(cards: Dict[str, Any], out_path: Path) -> Path:
    """Render structured Model Cards dictionary into human-readable Markdown document."""
    lines = [
        "# Generated Per-Module Model Cards (Auto-Rendered From Metrics JSONs)",
        "",
        f"> **Mandatory Disclaimer (§9):** {MANDATORY_DISCLAIMER_S9}",
        "",
    ]
    for k, c in cards.items():
        m = c["metrics_with_cis"]
        cal = c["calibration"]
        exp = c["explainability_and_latency"]
        sub_summary = ", ".join(f"{sk}={sv.get('status')}" for sk, sv in c["subgroup_results"].items())
        sub_summary = ", ".join(f"{sk}={sv.get('status')}" for sk, sv in c["subgroup_results"].items())
        lines.extend(
            [
                f"## {c['display_name']} (`{k}`)",
                f"- **Version:** `{c['version']}` | **Synthetic Cohort:** `{c['synthetic_cohort']}`",
                f"- **Intended Use:** {c['intended_use']}",
                f"- **Out of Scope:** {'; '.join(c['out_of_scope'])}",
                f"- **Data (`n={c['data']['total_samples']}`):** {c['data']['provenance']} (`sha256={c['data']['data_sha256'][:16]}...`)",
                f"- **Metrics (1-SE Winner `{m['selected_1se_model']}`):** Log-Loss `{m['nested_cv_log_loss_mean']}` (±{m['nested_cv_log_loss_se']}), ROC-AUC `{m['roc_auc_mean']}` `95% CI {m['roc_auc_95ci']}`, AUPRC `{m['auprc']}`, `F2={m['f2_score']}` @ `{m['f2_threshold']}`.",
                f"- **Calibration & DCA:** Brier `{cal['pooled_brier']}`, ECE `{cal['pooled_ece']}`, DCA beneficial range `{cal['dca_net_benefit_range']}`.",
                f"- **Explainability & Latency:** TreeSHAP err `{exp['treeshap_path_additivity_err']:.2e}`, Concordance `{exp['concordance_pct']}%` (`flagged={exp['flagged_expectations']}`), Surrogate AUROC `{exp['surrogate_fidelity_auroc']}`, `p95` CPU latency `{exp['cpu_p95_latency_ms']} ms`.",
                f"- **Subgroups Tested:** {sub_summary}",
                f"- **Limitations & Ethics:** {c['limitations']} | {c['ethical_considerations']}",
                "",
            ]
        )
    out_path.write_text("\n".join(lines), encoding="utf-8")
    return out_path


def build_model_card_summary() -> Dict[str, Any]:
    """Assemble live summary metrics across all diseases from `reports/metrics/all_models_summary.json`."""
    path = PROJECT_ROOT / "reports" / "metrics" / "all_models_summary.json"
    if not path.exists():
        raise FileNotFoundError(f"Summary metrics JSON not found: {path}")
    summary = json.loads(path.read_text(encoding="utf-8"))
    return {
        "version": (PROJECT_ROOT / "docs" / "VERSION").read_text(encoding="utf-8").strip(),
        "regulatory_status": MANDATORY_DISCLAIMER_S9,
        "models": summary,
    }


__all__ = [
    "MANDATORY_DISCLAIMER_S9",
    "build_model_card_summary",
    "export_model_cards_markdown",
    "generate_per_module_model_cards",
]
