"""Deterministic EN/UR narrative generator & 3 role-projected views (`cdss.explain.narrative`, L7, §9, P7).

Purpose:
    Builds strictly deterministic template-driven plain-language explanations loaded from
    `src/cdss/app/i18n/{en,ur}.yaml` (zero LLM text generation) plus three distinct views per
    Nazar (2026): Clinician, Patient (plain/band-only, privacy-reduced), and Developer/Auditor.
"""

from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence
import yaml

from src.audit.privacy_aspect import project_explanation_by_role

I18N_DIR = Path(__file__).resolve().parents[1] / "app" / "i18n"


@lru_cache(maxsize=4)
def _load_locale(lang: str) -> Dict[str, str]:
    path = I18N_DIR / f"{lang}.yaml"
    with path.open("r", encoding="utf-8") as handle:
        return dict(yaml.safe_load(handle) or {})


def generate_bilingual_narrative(
    top_k_rows: Sequence[Dict[str, Any]],
    prob: float,
    cluster_warnings: Optional[Sequence[str]] = None,
    feature_labels_en: Optional[Dict[str, str]] = None,
    feature_labels_ur: Optional[Dict[str, str]] = None,
) -> Dict[str, Any]:
    """Generate deterministic EN + UR natural-language templates from top SHAP driver rows."""
    en_tpl = _load_locale("en")
    ur_tpl = _load_locale("ur")
    labels_en = feature_labels_en or {}
    labels_ur = feature_labels_ur or {}

    en_parts: List[str] = []
    ur_parts: List[str] = []
    target_dir = "risk_elevating" if prob >= 0.5 else "protective"
    selected_rows = [r for r in top_k_rows if r.get("direction") == target_dir][:3]
    if not selected_rows:
        selected_rows = list(top_k_rows)[:3]

    for row in selected_rows:
        feat = str(row["feature"])
        val_str = "N/A" if row.get("value") is None else str(row["value"])
        unit = "" if row.get("unit") in (None, "unitless", "bool") else str(row["unit"])
        l_en = labels_en.get(feat, feat.replace("_", " "))
        l_ur = labels_ur.get(feat, l_en)
        tpl_key = (
            "narrative_driver_high" if row.get("direction") == "risk_elevating" else "narrative_driver_low"
        )
        en_parts.append(
            en_tpl[tpl_key].format(label=l_en, value=val_str, unit=unit).replace("  ", " ").strip()
        )
        ur_parts.append(
            ur_tpl[tpl_key].format(label=l_ur, value=val_str, unit=unit).replace("  ", " ").strip()
        )

    intro_key = "narrative_higher_intro" if prob >= 0.5 else "narrative_lower_intro"
    en_text = (
        en_tpl[intro_key].format(reasons="; ".join(en_parts)) if en_parts else en_tpl["narrative_no_drivers"]
    )
    ur_text = (
        ur_tpl[intro_key].format(reasons="، ".join(ur_parts)) if ur_parts else ur_tpl["narrative_no_drivers"]
    )

    return {
        "en": en_text,
        "ur": ur_text,
        "cluster_cautions": list(cluster_warnings or []),
        "deterministic_template_source": "src/cdss/app/i18n/{en,ur}.yaml",
    }


def build_three_role_views(
    *,
    prob: float,
    risk_band_key: str,
    risk_band_label: str,
    top_k_table: Sequence[Dict[str, Any]],
    narrative_bilingual: Dict[str, Any],
    surrogate_rule: Dict[str, Any],
    expectation_concordance_pct: float,
    model_version: str,
    model_family: str,
    config_sha256: str,
    data_sha256: str,
    shap_additivity_error: float,
) -> Dict[str, Any]:
    """Construct Clinician, Patient (plain/privacy-reduced), and Developer/Auditor explanation views (L7)."""
    en_tpl = _load_locale("en")
    ur_tpl = _load_locale("ur")

    clinician_view = {
        "role": "clinician",
        "probability_pct": round(prob * 100.0, 2),
        "risk_band": risk_band_label,
        "top_k_shap_drivers": list(top_k_table),
        "surrogate_rule_triggered": surrogate_rule.get("rule_triggered"),
        "clinical_expectation_concordance_pct": expectation_concordance_pct,
        "narrative_en": narrative_bilingual["en"],
        "narrative_ur": narrative_bilingual["ur"],
        "correlated_cluster_warnings": narrative_bilingual["cluster_cautions"],
    }

    # Strictly no jargon, no numeric biomarker values, no identifiers beyond plain risk band
    patient_view = {
        "role": "patient",
        "risk_band_key": risk_band_key,
        "risk_band_plain": risk_band_label.split("(")[0].strip(),
        "summary_en": en_tpl["narrative_patient_band"].format(band_label=risk_band_key),
        "summary_ur": ur_tpl["narrative_patient_band"].format(band_label=risk_band_key),
        "show_technical_shap": False,
        "show_numeric_biomarkers": False,
        "show_surrogate_rules": False,
    }

    developer_auditor_view = {
        "role": "developer_auditor",
        "model_version": model_version,
        "model_family": model_family,
        "config_sha256": config_sha256,
        "data_sha256": data_sha256,
        "shap_additivity_max_abs_err": shap_additivity_error,
        "shap_additivity_within_1e6": bool(shap_additivity_error <= 1e-6),
        "surrogate_leaf_id": surrogate_rule.get("leaf_id"),
    }

    return {
        "clinician": clinician_view,
        "patient": patient_view,
        "developer_auditor": developer_auditor_view,
    }


__all__ = ["build_three_role_views", "generate_bilingual_narrative", "project_explanation_by_role"]
