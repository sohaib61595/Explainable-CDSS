"""Shared multi-page controllers for Streamlit & FastAPI UI backends (`cdss.app.pages`, §4, P11).

Purpose:
    Provides cached resource helpers, schema-driven compliance + unit-suspicion warnings,
    what-if associational sensitivity runners, synthetic ED triage batch queue generation,
    and role-gated audit log viewers without coupling logic to Streamlit widget APIs.
Why:
    Keeps P11 business workflows clean, testable, and fast (<1s cached CPU inference).
"""

import json
import os
from pathlib import Path
from typing import Any, Dict, List, Optional

import pandas as pd

from cdss.app.components import COHORT_TRAINING_POPULATIONS, get_accessible_band_info, load_i18n_bundle
from cdss.config import PROJECT_ROOT, get_global_config
from cdss.data.schema import detect_unit_suspicion
from cdss.evidence.retriever import KBEvidenceRetriever
from cdss.governance.audit_log import CanonicalAuditLedger
from ml_pipeline.cdss_engine import PIPELINES, predict_patient, reload_artifacts
from src.data.missingness import check_data_compliance


def run_patient_assessment(patient_payload: Dict[str, Any], lang: str = "en") -> Dict[str, Any]:
    """Run leak-free multi-disease inference and attach localized §9 regulatory metadata."""
    i18n = load_i18n_bundle(lang)
    result = predict_patient(patient_payload)
    result["i18n_bundle"] = i18n
    result["unit_suspicion_warnings"] = detect_unit_suspicion(patient_payload)
    return result


def inspect_input_data_quality(patient_payload: Dict[str, Any]) -> Dict[str, Any]:
    """Combine Data-Compliance Gate and unit-mismatch checks for prominent UI warnings."""
    comp = check_data_compliance(patient_payload)
    unit_warns = detect_unit_suspicion(patient_payload)
    return {
        "compliant": bool(comp["compliant"]),
        "status": comp["status"],
        "compliance_warnings": list(comp.get("warnings", [])),
        "missing_fields": list(comp.get("missing_fields", [])),
        "out_of_range": list(comp.get("out_of_range", [])),
        "unit_suspicion_warnings": unit_warns,
    }


def evaluate_what_if_scenario(
    base_payload: Dict[str, Any],
    feature_key: str,
    new_value: Any,
    lang: str = "en",
) -> Dict[str, Any]:
    """Run associational single-feature perturbation comparing baseline vs modified disease risks."""
    baseline = run_patient_assessment(dict(base_payload), lang=lang)
    mod_payload = dict(base_payload)
    mod_payload[feature_key] = new_value
    modified = run_patient_assessment(mod_payload, lang=lang)
    return {
        "associational_disclaimer": "ASSOCIATIONAL SENSITIVITY EXPLORATION ONLY — NOT CAUSAL TREATMENT ADVICE.",
        "feature_changed": feature_key,
        "old_value": base_payload.get(feature_key),
        "new_value": new_value,
        "baseline": baseline,
        "modified": modified,
    }


def load_ed_triage_queue_preview(max_rows: int = 30) -> pd.DataFrame:
    """Compute sorted ESI 1-2 risk queue on synthetic/augmented ED triage sample rows."""
    if not PIPELINES:
        reload_artifacts()
    pipe = PIPELINES.get("triage_acuity")
    csv_path = PROJECT_ROOT / "datasets" / "triage.csv"
    if pipe is not None and csv_path.exists():
        raw_df = pd.read_csv(csv_path, header=None)
        sample_df = raw_df.iloc[-max_rows:].copy()
        probs = pipe.predict_proba(sample_df)[:, 1]
        records: List[Dict[str, Any]] = []
        for idx_pos, (_, r) in enumerate(sample_df.iterrows()):
            prob_pct = round(float(probs[idx_pos]) * 100.0, 1)
            band = get_accessible_band_info(prob_pct)
            records.append(
                {
                    "cohort_tag": "SYNTHETIC DATA",
                    "stay_id": str(r.iloc[1]),
                    "temp_f_or_raw": r.iloc[2],
                    "hr_bpm": r.iloc[3],
                    "rr_bpm": r.iloc[4],
                    "spo2_pct": r.iloc[5],
                    "sbp_mmhg": r.iloc[6],
                    "chief_complaint": str(r.iloc[10]),
                    "esi_1_2_risk_pct": prob_pct,
                    "risk_band": f"{band['symbol']} {band['badge']}",
                }
            )
        out_df = pd.DataFrame(records).sort_values("esi_1_2_risk_pct", ascending=False).reset_index(drop=True)
        return out_df

    # Safe synthetic fallback fixture if datasets/ is excluded in isolated container tests
    return pd.DataFrame(
        [
            {
                "cohort_tag": "SYNTHETIC DATA",
                "stay_id": "SIM-ED-001",
                "temp_f_or_raw": 100.4,
                "hr_bpm": 118,
                "rr_bpm": 24,
                "spo2_pct": 91,
                "sbp_mmhg": 92,
                "chief_complaint": "Chest pain; Dyspnea",
                "esi_1_2_risk_pct": 88.5,
                "risk_band": "[CRIT / URGENT] CRITICAL RISK (>=70%)",
            }
        ]
    )


def get_audit_entries_for_viewer(role: str, log_path: Optional[Path] = None) -> Dict[str, Any]:
    """Return canonical audit ledger entries strictly for Developer/Auditor/Admin roles."""
    role_norm = str(role or "").strip().lower()
    if role_norm not in {"developer_auditor", "auditor", "admin", "developer"}:
        return {
            "authorized": False,
            "message": "Access restricted: Audit Log cryptographic hashes and telemetry require Developer/Auditor role.",
            "integrity": None,
            "entries": [],
        }
    target_path = (
        PROJECT_ROOT / "reports" / "p11_canonical_audit_chain.jsonl" if log_path is None else Path(log_path)
    )
    ledger = CanonicalAuditLedger(target_path)
    integrity = ledger.verify_chain()
    entries = ledger._read_records()[-25:][::-1]
    return {
        "authorized": True,
        "integrity": integrity,
        "entries": entries,
    }


def retrieve_evidence_for_result(prediction: Dict[str, Any], top_k: int = 3) -> List[Dict[str, Any]]:
    """Query P8 offline YAML KB retriever from active prediction SHAP drivers."""
    ret = KBEvidenceRetriever(include_stubs=False)
    prim = prediction.get("primary") or {}
    drivers = prediction.get("shap_risk_drivers") or []
    return ret.retrieve_for_top_drivers(
        top_drivers=drivers,
        condition_hint=str(prim.get("name", "")),
        top_k=top_k,
        max_drivers=8,
    )


def load_governance_bundles_for_ui() -> Dict[str, Any]:
    """Load precomputed P8/P9 Model Cards, AI Care Labels, and global risk band config."""
    gov_dir = PROJECT_ROOT / "reports" / "governance"
    m_path = gov_dir / "model_cards_v2.5.1.json"
    c_path = gov_dir / "ai_care_labels_v2.5.1.json"
    cfg = get_global_config()
    return {
        "model_cards": json.loads(m_path.read_text(encoding="utf-8")) if m_path.exists() else {},
        "care_labels": json.loads(c_path.read_text(encoding="utf-8")) if c_path.exists() else {},
        "risk_bands": cfg.get("risk_bands", {}),
        "population_map": COHORT_TRAINING_POPULATIONS,
        "runtime_env": os.environ.get("CDSS_ENV", "offline-cpu"),
    }


__all__ = [
    "evaluate_what_if_scenario",
    "get_audit_entries_for_viewer",
    "inspect_input_data_quality",
    "load_ed_triage_queue_preview",
    "load_governance_bundles_for_ui",
    "retrieve_evidence_for_result",
    "run_patient_assessment",
]
