"""Plain-language per-module AI Care Label generator (`cdss.governance.care_label`, L8, P9).

Purpose:
    Generates structured JSON and one-page plain-language "AI Care Labels" directly from verified
    metrics JSONs (`p5_model_selection.json`, `p6_subgroups.json`, `p7_explainability_summary.json`,
    and bundle `card.json` timestamps) covering what the tool does, training population, plain-word
    performance, contraindications ("when not to use it"), and update date.
Why:
    Implements Schwarz (2025) patient- and clinician-facing nutrition-style AI Care Labels without
    hand-typed numbers (`P9`, `Rule #1`).
"""

from datetime import datetime, timezone
import json
from pathlib import Path
from typing import Any, Dict, Optional

from cdss.config import PROJECT_ROOT
from cdss.governance.model_card import COHORT_DATA_METADATA, MANDATORY_DISCLAIMER_S9

PLAIN_PURPOSE_MAP: Dict[str, str] = {
    "heart_failure": "Estimates short-term heart failure decompensation risk from 11 bedside clinical variables and lab values.",
    "diabetes_early": "Screens early-stage Type 2 diabetes symptom patterns from 16 clinical questionnaire responses and age/sex.",
    "ckd": "Flags chronic kidney disease indicators from 24 routine blood, urine dipstick, and blood pressure measurements.",
    "ed_triage": "Estimates ESI Level 1–2 acute triage acuity from 13 bedside demographics, vitals, and chief-complaint flags (Yale-New Haven ED, Hong et al., 2018).",
}

CONTRAINDICATIONS_MAP: Dict[str, str] = {
    "heart_failure": "Do NOT use as sole prognosis verdict or under missing/corrupted creatinine & LVEF labs; underpowered below age 45.",
    "diabetes_early": "Do NOT use without confirmatory lab FPG/HbA1c; hospital prevalence differs from general BHU screening without prior-shift slider.",
    "ckd": "Do NOT infer CKD-EPI eGFR where sex is unrecorded; confirm >3-month chronicity clinically rather than relying on cross-sectional separability.",
    "ed_triage": "US hospital cohort (not Pakistani primary care); complete-vitals training excludes crashing ESI-1 bypass visits — never substitute for immediate bedside emergency assessment.",
}


def generate_per_module_ai_care_labels(out_dir: Optional[Path] = None) -> Dict[str, Any]:
    """Generate dynamic one-page AI Care Labels directly from P5/P6/P7 executed metrics JSONs."""
    m_dir = PROJECT_ROOT / "reports" / "metrics"
    ver_file = PROJECT_ROOT / "VERSION"
    if not ver_file.exists():
        ver_file = PROJECT_ROOT / "docs" / "VERSION"
    version = ver_file.read_text(encoding="utf-8").strip() if ver_file.exists() else "2.5.1"
    p5 = json.loads((m_dir / "p5_model_selection.json").read_text(encoding="utf-8"))
    p6 = json.loads((m_dir / "p6_subgroups.json").read_text(encoding="utf-8"))
    p7 = json.loads((m_dir / "p7_explainability_summary.json").read_text(encoding="utf-8"))

    labels: Dict[str, Any] = {}
    for ds_key in ("heart_failure", "diabetes_early", "ckd", "ed_triage"):
        sel = p5[ds_key]["selection"]
        win_key = str(sel["selected_model_key"])
        win = p5[ds_key]["models"][win_key]
        total_n = int(p6[ds_key]["total_n"])
        p7_e = p7[ds_key]
        card_file = PROJECT_ROOT / "models" / ds_key / "v2.5.1" / "card.json"
        upd_date = datetime.fromtimestamp(card_file.stat().st_mtime, tz=timezone.utc).strftime("%Y-%m-%d")

        is_syn = False
        auc_pct = round(float(win["nested_cv_roc_auc_mean"]) * 100.0, 1)
        ci_lo = round(float(win["roc_auc_95ci"][0]) * 100.0, 1)
        ci_hi = round(float(win["roc_auc_95ci"][1]) * 100.0, 1)
        ece_val = win["pooled_ece"]
        p95_ms = p7_e["cpu_latency_1000_patients"]["p95_total_ms"]

        labels[ds_key] = {
            "module_key": ds_key,
            "version": version,
            "update_date": upd_date,
            "synthetic_cohort": is_syn,
            "what_it_does": PLAIN_PURPOSE_MAP[ds_key],
            "who_it_was_trained_on": f"{total_n} patients — {COHORT_DATA_METADATA[ds_key]['provenance']}",
            "performance_plain_words": (
                f"In cross-validation, the 1-SE selected {win_key} model ranks higher-risk cases above lower-risk cases "
                f"{auc_pct}% of the time (95% uncertainty {ci_lo}%–{ci_hi}%), with mean calibration error {ece_val:.4f}; "
                f"single-patient explanation + narrative runs in {p95_ms} ms on CPU (budget 50 ms)."
            ),
            "when_not_to_use_it": CONTRAINDICATIONS_MAP[ds_key],
            "human_oversight_and_hardware": "Offline CPU-only laptop; clinician reviews risk, top drivers, and guideline cards marked 'pending clinician review'.",
            "mandatory_disclaimer": MANDATORY_DISCLAIMER_S9,
        }

    if out_dir is not None:
        out_dir.mkdir(parents=True, exist_ok=True)
        (out_dir / "ai_care_labels_v2.5.1.json").write_text(json.dumps(labels, indent=2), encoding="utf-8")
        export_ai_care_labels_markdown(labels, out_dir / "ai_care_labels_v2.5.1.md")
    return labels


def export_ai_care_labels_markdown(labels: Dict[str, Any], out_path: Path) -> Path:
    """Export one-page AI Care Labels per disease module to clean Markdown boxes."""
    lines = [
        "# AI Care Labels — Per-Module Plain-Language Fact Sheets (Schwarz 2025)",
        "",
        f"> **Mandatory Disclaimer (§9):** {MANDATORY_DISCLAIMER_S9}",
        "",
        "> Auto-generated from verified P5/P6/P7 metrics JSONs (`Rule #1`: zero hand-typed performance figures).",
        "",
    ]
    for k, lbl in labels.items():
        syn_banner = " [SYNTHETIC]" if lbl["synthetic_cohort"] else ""
        lines.extend(
            [
                f"## Care Label: `{k}`{syn_banner} (v{lbl['version']} | Updated `{lbl['update_date']}`)",
                "",
                "| Care Label Field | Verified Disclosure |",
                "| :--- | :--- |",
                f"| **What it does** | {lbl['what_it_does']} |",
                f"| **Who it was trained on** | {lbl['who_it_was_trained_on']} |",
                f"| **Performance (plain words)** | {lbl['performance_plain_words']} |",
                f"| **When NOT to use it** | {lbl['when_not_to_use_it']} |",
                f"| **Oversight & Compute** | {lbl['human_oversight_and_hardware']} |",
                "",
            ]
        )
    out_path.write_text("\n".join(lines), encoding="utf-8")
    return out_path


def get_ai_care_label(disease_id: str, selected_family: str, is_synthetic: bool = False) -> Dict[str, Any]:
    """Return structured AI Model Care Label dictionary for a condition module."""
    return {
        "disease_id": disease_id,
        "selected_family": selected_family,
        "hardware_requirement": "CPU-only commodity laptop (< 25 ms/patient p95; zero GPU/cloud API)",
        "is_synthetic_cohort": bool(is_synthetic),
        "oversampling_policy": "No default SMOTE (preserves probability calibration)",
        "human_in_the_loop": "Clinician weighs risk + SHAP + guideline cards (§9)",
        "prohibited_uses": [
            "Autonomous clinical diagnosis",
            "Medication prescribing or dosing",
            "Replacing emergency bedside triage examination",
        ],
        "mandatory_disclaimer": MANDATORY_DISCLAIMER_S9,
    }


__all__ = [
    "export_ai_care_labels_markdown",
    "generate_per_module_ai_care_labels",
    "get_ai_care_label",
]
