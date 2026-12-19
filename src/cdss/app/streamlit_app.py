"""Full 9-page offline CPU-only Streamlit Clinician Application (`cdss.app.streamlit_app`, P11, GATE G7).

Purpose:
    Implements the schema-driven, colour-blind-accessible, EN/Urdu (RTL) clinician & patient UI:
      (a) Home & Disclaimer
      (b) Patient Assessment (shared patient context -> disjoint per-disease risk panels + FHIR R4 export)
      (c) Explanation (TreeSHAP waterfall, deterministic EN/UR narrative, depth<=4 surrogate rule, LIME/EBM toggle, role selector)
      (d) What-If (single-feature associational perturbation — explicitly flagged NOT causal advice)
      (e) Evidence (offline YAML KB cards with citations & 'Pending clinician review' badges)
      (f) ED Triage Queue (sorted synthetic batch queue clearly flagged SYNTHETIC DATA)
      (g) Model Cards & Care Labels (dynamic metrics JSON summaries)
      (h) Audit Log (Developer/Auditor SHA-256 chain status & feedback override form; hidden from Patient)
      (i) Settings (EN/UR RTL toggle with pending native-speaker notice, risk bands, Diabetes prevalence slider, Kill-Switch)
Why:
    Satisfies §6 P11 / GATE G7 cleanly using `st.cache_resource` (<1s interaction) while preserving
    headless unit testability via `build_streamlit_view_model()` and `streamlit.testing.v1.AppTest`.
"""

import json
import os
from pathlib import Path
import sys
import time
from typing import Any, Dict, List

os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("MKL_NUM_THREADS", "1")

_REPO_ROOT = Path(__file__).resolve().parents[3]
_SRC_DIR = _REPO_ROOT / "src"
for _p in (str(_REPO_ROOT), str(_SRC_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import streamlit as st

from cdss.app.components import (
    COHORT_TRAINING_POPULATIONS,
    get_accessible_band_info,
    get_schema_driven_intake_fields,
    load_i18n_bundle,
)
from cdss.app.pages import (
    evaluate_what_if_scenario,
    get_audit_entries_for_viewer,
    inspect_input_data_quality,
    load_ed_triage_queue_preview,
    load_governance_bundles_for_ui,
    retrieve_evidence_for_result,
    run_patient_assessment,
)
from cdss.config import PROJECT_ROOT
from cdss.explain.narrative import generate_bilingual_narrative
from cdss.governance.audit_log import CanonicalAuditLedger
from cdss.governance.killswitch import FALLBACK_USER_MESSAGE
from cdss.interop.fhir import build_fhir_risk_bundle, validate_fhir_risk_assessment_structure
from ml_pipeline.cdss_engine import PIPELINES, reload_artifacts

PAGES: List[str] = [
    "(a) Home & Disclaimer",
    "(b) Patient Assessment",
    "(c) Explanation",
    "(d) What-If",
    "(e) Evidence",
    "(f) ED Triage Queue",
    "(g) Model Cards & Care Labels",
    "(h) Audit Log",
    "(i) Settings",
]


def build_streamlit_view_model(patient_payload: Dict[str, Any], lang: str = "en") -> Dict[str, Any]:
    """Construct pure serializable view-model dictionary for Streamlit or CLI consumers."""
    return run_patient_assessment(patient_payload, lang=lang)


@st.cache_resource
def get_cached_cdss_resources() -> Dict[str, Any]:
    """Cache ML pipelines, governance cards, P7 cross-checks & i18n bundles once on CPU (<1s UX)."""
    if not PIPELINES:
        reload_artifacts()
    gov_data = load_governance_bundles_for_ui()
    p7_path = PROJECT_ROOT / "reports" / "metrics" / "p7_explainability_summary.json"
    p7_summary = json.loads(p7_path.read_text(encoding="utf-8")) if p7_path.exists() else {}
    return {
        "gov_data": gov_data,
        "p7_summary": p7_summary,
        "schema_fields": get_schema_driven_intake_fields(),
        "i18n_en": load_i18n_bundle("en"),
        "i18n_ur": load_i18n_bundle("ur"),
    }


def _init_session_defaults(schema_fields: List[Dict[str, Any]]) -> None:
    if "patient_payload" not in st.session_state:
        base: Dict[str, Any] = {"id": "SIM-PK-001", "name": "Simulation Profile"}
        for sp in schema_fields:
            base[sp["key"]] = sp["default"]
        base["expectedDiabetesPrevalence"] = 0.10
        base["killSwitchActive"] = False
        st.session_state["patient_payload"] = base
    st.session_state.setdefault("lang", "en")
    st.session_state.setdefault("viewer_role", "clinician")
    st.session_state.setdefault("manual_killswitch", False)
    st.session_state.setdefault("expected_dm_prev", 0.10)
    st.session_state.setdefault("nav_page", PAGES[0])


def _get_or_run_assessment(resources: Dict[str, Any]) -> Dict[str, Any]:
    payload = dict(st.session_state["patient_payload"])
    payload["viewerRole"] = st.session_state["viewer_role"]
    payload["killSwitchActive"] = bool(st.session_state["manual_killswitch"])
    payload["expectedDiabetesPrevalence"] = float(st.session_state["expected_dm_prev"])
    t0 = time.perf_counter()
    res = run_patient_assessment(payload, lang=st.session_state["lang"])
    res["_ui_latency_ms"] = round((time.perf_counter() - t0) * 1000.0, 2)
    st.session_state["last_prediction"] = res
    st.session_state["last_payload"] = payload
    return res


def _render_waterfall_chart(steps: List[Dict[str, Any]]) -> Any:
    """Create colour-blind-safe Okabe-Ito horizontal attribution chart with text sign prefixes."""
    fig, ax = plt.subplots(figsize=(7.5, 3.8))
    if not steps:
        ax.text(0.5, 0.5, "No SHAP attribution steps available.", ha="center", va="center")
        ax.axis("off")
        return fig
    top_s = list(steps)[:8][::-1]
    labels = [
        f"{s['feature']} ({'+' if float(s['shap_attribution']) >= 0 else ''}{s['shap_attribution']:.3f})"
        for s in top_s
    ]
    vals = [float(s["shap_attribution"]) for s in top_s]
    cols = ["#D55E00" if v >= 0 else "#0072B2" for v in vals]
    ax.barh(labels, vals, color=cols, edgecolor="#0f172a", linewidth=0.5)
    ax.axvline(0.0, color="#334155", linewidth=1.0, linestyle="--")
    ax.set_xlabel("TreeSHAP Contribution (+ elevates risk / - lowers risk)")
    ax.set_title("Local Risk Decomposition (Colour-Blind-Safe Okabe-Ito Palette)")
    ax.grid(axis="x", alpha=0.25)
    fig.tight_layout()
    return fig


def _render_page_home(resources: Dict[str, Any], i18n: Dict[str, Any]) -> None:
    st.subheader("Research Scope, Cohort Provenance & Architecture Overview")
    st.info(i18n["provenance_notice"])
    st.markdown(
        "**Modular Disjoint-Cohort Panel (D-004):** Each disease pipeline is trained independently on "
        "its own disjoint clinical cohort (`heart_failure`, `diabetes_early`, `ckd`, and `ed_triage [SYNTHETIC]`). "
        "No cross-cohort joint multi-label pooling or SMOTE oversampling is used."
    )
    canonical_keys = ("heart_failure", "diabetes_early", "ckd", "ed_triage")
    pop_rows = [
        {"Module Key": k, "Training Population & Year": COHORT_TRAINING_POPULATIONS[k]}
        for k in canonical_keys
        if k in COHORT_TRAINING_POPULATIONS
    ]
    st.table(pop_rows)
    st.markdown(
        "- **Keyboard Navigation:** Use `Tab` / `Arrow` keys inside the left sidebar menu and intake widgets.\n"
        "- **Accessibility:** Risk bands combine Okabe-Ito colours with explicit symbols (`[LOW]`, `[MOD]`, `[HIGH]`, `[CRIT]`) and text labels."
    )


def _render_page_assessment(resources: Dict[str, Any], i18n: Dict[str, Any]) -> None:
    st.subheader("Shared Patient-Context Intake & Per-Disease Risk Panels")
    fields = resources["schema_fields"]
    cur = dict(st.session_state["patient_payload"])

    with st.form("patient_intake_form"):
        cols = st.columns(3)
        for idx, sp in enumerate(fields):
            c = cols[idx % 3]
            key = sp["key"]
            lbl = f"{sp['label_ur'] if st.session_state['lang'] == 'ur' else sp['label_en']} ({sp['unit']})"
            if sp["dtype"] == "select":
                opts = sp["options"]
                cur[key] = c.selectbox(
                    lbl,
                    opts,
                    index=opts.index(cur.get(key, opts[0])) if cur.get(key) in opts else 0,
                    key=f"in_{key}",
                )
            elif sp["dtype"] == "bool":
                cur[key] = c.checkbox(lbl, value=bool(cur.get(key, sp["default"])), key=f"in_{key}")
            else:
                lo, hi = sp["range"]
                cur[key] = c.number_input(
                    lbl,
                    min_value=float(lo) - 500.0,
                    max_value=float(hi) + 5000.0,
                    value=float(cur.get(key, sp["default"])),
                    key=f"in_{key}",
                )
        submitted = st.form_submit_button("Run Interpretable Assessment")

    if submitted:
        st.session_state["patient_payload"].update(cur)

    pred = _get_or_run_assessment(resources)
    dq = inspect_input_data_quality(st.session_state["patient_payload"])
    st.caption(f"CPU Cached End-to-End Execution: {pred.get('_ui_latency_ms', 0.0)} ms (Target < 1,000 ms)")

    if dq["unit_suspicion_warnings"] or dq["compliance_warnings"]:
        st.warning(
            "Data-Quality & Unit Alerts: "
            + " | ".join(dq["unit_suspicion_warnings"] + dq["compliance_warnings"])
        )

    # P9.3 Kill-Switch / Insufficient-Data Gate: never show confident numbers when failed
    if pred.get("safe_fallback_active") or not dq["compliant"]:
        st.error(f"[SAFE FALLBACK ACTIVE] {FALLBACK_USER_MESSAGE}")
        for rsn in pred.get("kill_switch", {}).get("trigger_reasons", []):
            st.write(f"- Trigger: {rsn}")
        return

    for d in pred.get("diseases", []):
        band = get_accessible_band_info(d["prob"])
        pop_txt = COHORT_TRAINING_POPULATIONS.get(d["id"], "Retrospective Cohort")
        st.markdown(
            f"#### {d['name']} — **{d['prob']}%** *(CV Uncertainty Interval: {d['ci'][0]}%–{d['ci'][1]}%)*"
        )
        st.markdown(
            f"<div style='border-left: 6px solid {band['hex']}; padding: 6px 12px; background: #f8fafc;'>"
            f"<b>{band['symbol']} {band['badge']}</b> &nbsp;|&nbsp; Training Population: {pop_txt}</div>",
            unsafe_allow_html=True,
        )
        if d.get("is_synthetic"):
            st.warning(f"SYNTHETIC COHORT DISCLOSURE: {d.get('synthetic_disclosure', '')}")
        if d.get("prior_shift_warning"):
            st.caption(d["prior_shift_warning"])

    # FHIR R4 Serialization & Structural Validation
    top_drv = pred.get("shap_risk_drivers", [])
    fhir_bundle = build_fhir_risk_bundle(
        patient_id=str(st.session_state["patient_payload"].get("id", "SIM-001")),
        sex=str(st.session_state["patient_payload"].get("sex", "male")),
        diseases=pred.get("diseases", []),
        key_inputs=[
            {
                "feature": "serum_creatinine",
                "value": st.session_state["patient_payload"].get("creatinine"),
                "unit": "mg/dL",
            },
            {
                "feature": "ejection_fraction",
                "value": st.session_state["patient_payload"].get("lvef"),
                "unit": "%",
            },
        ],
        top_shap_drivers=top_drv,
    )
    risk_res = fhir_bundle["entry"][1]["resource"]
    fhir_val = validate_fhir_risk_assessment_structure(risk_res)
    with st.expander("HL7 FHIR R4 RiskAssessment Export (Offline Serialization)", expanded=False):
        st.write(
            f"Structural Check Passed: `{fhir_val['valid_structure']}` | Schema Note: `{fhir_val['official_hl7_schema_validation']}`"
        )
        st.download_button(
            "Download FHIR R4 Bundle JSON",
            data=json.dumps(fhir_bundle, indent=2),
            file_name="cdss_fhir_r4_risk_bundle.json",
            mime="application/json",
        )


def _render_page_explanation(resources: Dict[str, Any]) -> None:
    st.subheader("Explainability Breakdown, Surrogate Rules & Cross-Checks")
    role_sel = st.selectbox(
        "Active Viewer Role",
        ["clinician", "patient", "developer_auditor"],
        index=["clinician", "patient", "developer_auditor"].index(st.session_state["viewer_role"]),
        key="explain_role_sel",
    )
    st.session_state["viewer_role"] = role_sel
    pred = _get_or_run_assessment(resources)

    if pred.get("safe_fallback_active"):
        st.error(f"[SAFE FALLBACK ACTIVE] {FALLBACK_USER_MESSAGE}")
        return

    prim = pred.get("primary") or {}
    if role_sel == "patient":
        band = get_accessible_band_info(prim.get("prob", 0))
        narr = generate_bilingual_narrative([], float(prim.get("prob", 0)) / 100.0)
        st.info(
            f"**Patient View ({band['symbol']}):** Screening band for **{prim.get('name', 'Screening')}** sits in `{band['badge']}`.\n\n"
            f"{pred.get('role_view', {}).get('summary_en', narr['en'])}"
        )
        st.caption(
            "Developer hashes, numeric lab biomarkers, ICD-10 codes, and raw SHAP logits are suppressed in Patient view."
        )
        return

    _wf_fig = _render_waterfall_chart(pred.get("shap_waterfall_steps", []))
    st.pyplot(_wf_fig)
    plt.close(_wf_fig)

    drv_rows = [
        {
            "Feature": s["feature"],
            "Value": s.get("value", s.get("raw_value", "N/A")),
            "SHAP Impact": round(float(s["shap_attribution"]), 4),
        }
        for s in pred.get("shap_waterfall_steps", [])[:6]
    ]
    st.table(drv_rows)

    surr = pred.get("surrogate_rule") or {}
    if surr:
        st.success(f"Verified Surrogate CART Rule (depth <= 4): `{surr.get('rule_triggered', 'N/A')}`")

    narr = generate_bilingual_narrative(
        [
            {"feature": d["feature"], "value": d.get("value"), "unit": "", "direction": "risk_elevating"}
            for d in pred.get("shap_risk_drivers", [])[:3]
        ],
        float(prim.get("prob", 50)) / 100.0,
    )
    st.markdown(f"**English Summary:** {narr['en']}\n\n**Urdu Summary:** {narr['ur']}")
    st.caption(
        resources["i18n_ur"].get("urdu_review_notice", "Urdu clinical wording pending native-speaker review.")
    )

    if st.checkbox("Show LIME & EBM Cross-Check Comparison", key="toggle_lime_ebm"):
        p7 = resources.get("p7_summary", {})
        if p7:
            ag_rows = [
                {
                    "Cohort": k,
                    "LIME 20-Rep Mean Weight SD": v["lime_20_repeat_stability"]["mean_weight_std"],
                    "SHAP-LIME Spearman": v["tri_explainer_agreement"]["shap_vs_lime"]["mean_spearman_rho"],
                    "SHAP-EBM Spearman": v["tri_explainer_agreement"]["shap_vs_ebm"]["mean_spearman_rho"],
                }
                for k, v in p7.items()
            ]
            st.table(ag_rows)

    if role_sel == "developer_auditor":
        st.markdown("#### Developer / Auditor Technical Trace")
        st.json({"audit_entry": pred.get("audit_entry"), "model_family": prim.get("model_family")})


def _render_page_what_if(resources: Dict[str, Any], i18n: Dict[str, Any]) -> None:
    st.subheader("What-If Sensitivity Explorer")
    st.warning(
        i18n.get(
            "what_if_caution", "ASSOCIATIONAL SENSITIVITY EXPLORATION ONLY — NOT CAUSAL TREATMENT ADVICE."
        )
    )
    feat = st.selectbox(
        "Select Biomarker / Vital to Perturb",
        ["creatinine", "lvef", "hba1c", "fbg", "sys", "na", "age"],
        key="whatif_feat",
    )
    base_val = float(st.session_state["patient_payload"].get(feat, 1.0))
    new_val = st.number_input("Hypothetical Value", value=base_val, key="whatif_val")
    res = evaluate_what_if_scenario(
        st.session_state["patient_payload"], feat, new_val, lang=st.session_state["lang"]
    )

    if res["modified"].get("safe_fallback_active"):
        st.error(f"[SAFE FALLBACK ACTIVE] {FALLBACK_USER_MESSAGE}")
        return

    b_map = {d["name"]: d["prob"] for d in res["baseline"].get("diseases", [])}
    m_map = {d["name"]: d["prob"] for d in res["modified"].get("diseases", [])}
    cmp_rows = [
        {
            "Disease Module": k,
            "Baseline Risk (%)": b_map.get(k, 0),
            "Modified Risk (%)": m_map.get(k, 0),
            "Delta (%)": m_map.get(k, 0) - b_map.get(k, 0),
        }
        for k in b_map
    ]
    st.table(cmp_rows)


def _render_page_evidence(resources: Dict[str, Any], i18n: Dict[str, Any]) -> None:
    st.subheader("Offline Clinical Evidence Grounding (`src/cdss/evidence/kb/*.yaml`)")
    pred = _get_or_run_assessment(resources)
    cards = retrieve_evidence_for_result(pred, top_k=3)
    badge_txt = i18n.get("clinical_pending_badge", "Pending clinician review")
    for c in cards:
        st.markdown(f"**[{c['id']}] {c['topic']}** — `{badge_txt}`")
        st.write(c["claim_paraphrase"])
        st.caption(f"Source: {c['citation']} | Level: {c['evidence_level']} | Status: `{c['review_status']}`")


@st.cache_data(show_spinner=False)
def _get_cached_ed_triage_queue(max_rows: int = 30) -> Any:
    return load_ed_triage_queue_preview(max_rows=max_rows)


def _render_page_ed_triage() -> None:
    st.subheader("ED Triage Batch Queue")
    st.error(
        "SYNTHETIC DATA ONLY — 4,000 augmented rows from 222 MIMIC-IV-ED demo stays. Pipeline & latency test only; NEVER cite as clinical efficacy."
    )
    df = _get_cached_ed_triage_queue(max_rows=30)
    min_risk = st.slider("Minimum Risk Filter (%)", min_value=0, max_value=95, value=0, key="ed_queue_filter")
    filtered = df[df["esi_1_2_risk_pct"] >= min_risk]
    st.dataframe(filtered, width="stretch")


def _render_page_governance_cards(resources: Dict[str, Any]) -> None:
    st.subheader("Model Cards & One-Page AI Care Labels (Live From Executed Metrics JSON)")
    gov = resources["gov_data"]
    cards = gov.get("model_cards", {})
    labels = gov.get("care_labels", {})
    for key, card in cards.items():
        lbl = labels.get(key, {})
        st.markdown(f"### {card.get('display_name', key)}")
        st.write(f"**What it does:** {lbl.get('what_it_does', '')}")
        st.write(f"**Performance (plain words):** {lbl.get('performance_plain_words', '')}")
        st.write(f"**When NOT to use:** {lbl.get('when_not_to_use_it', '')}")
        st.caption(
            f"Updated: {lbl.get('update_date', 'N/A')} | Selected 1-SE Model: {card.get('metrics_with_cis', {}).get('selected_1se_model', '')}"
        )


def _render_page_audit_log() -> None:
    st.subheader("Cryptographic Hash-Chained Audit Log Viewer")
    role = st.session_state["viewer_role"]
    audit_res = get_audit_entries_for_viewer(role)
    if not audit_res["authorized"]:
        st.warning(audit_res["message"])
        return
    integ = audit_res["integrity"] or {}
    st.success(
        f"SHA-256 Chain Verification Valid: `{integ.get('valid')}` | Total Records: `{integ.get('total_records', 0)}`"
    )
    if audit_res["entries"]:
        st.json(audit_res["entries"][:5])
    fb = st.text_input("Record Clinician Feedback / Override Note", key="audit_fb_note")
    if st.button("Append Feedback Event to Hash Chain") and fb.strip():
        ledger = CanonicalAuditLedger(PROJECT_ROOT / "reports" / "p11_canonical_audit_chain.jsonl")
        ledger.append_feedback_override(
            role=role,
            module="streamlit_review",
            model_version="v2.5.1",
            model_hash="verified-runtime",
            raw_inputs=st.session_state["patient_payload"],
            prediction=0.0,
            band="clinician_note",
            top_k_drivers=[],
            override_note=fb.strip(),
        )
        st.success("Appended tamper-evident feedback record.")


def _render_page_settings(resources: Dict[str, Any]) -> None:
    st.subheader("System Settings, Localization & Prior-Shift Controls")
    lang = st.selectbox(
        "Interface Language (EN / UR RTL)",
        ["en", "ur"],
        index=0 if st.session_state["lang"] == "en" else 1,
        key="settings_lang",
    )
    if lang != st.session_state["lang"]:
        st.session_state["lang"] = lang
        st.rerun()
    i18n = resources["i18n_ur"] if lang == "ur" else resources["i18n_en"]
    st.info(i18n.get("urdu_review_notice", "Urdu clinical wording pending native-speaker review."))

    prev = st.slider(
        "Expected Community Prevalence for Early-Stage Diabetes (Prior-Shift Slider)",
        min_value=0.05,
        max_value=0.62,
        value=float(st.session_state["expected_dm_prev"]),
        step=0.01,
        key="settings_dm_prev",
    )
    st.session_state["expected_dm_prev"] = prev
    ks = st.checkbox(
        "Engage Manual Clinical Safety Kill-Switch",
        value=bool(st.session_state["manual_killswitch"]),
        key="settings_killswitch",
    )
    st.session_state["manual_killswitch"] = ks
    st.write("Configured Risk Bands (`configs/global.yaml`):", resources["gov_data"].get("risk_bands", {}))


def render_streamlit_app() -> None:
    """Main Streamlit clinician multi-page rendering entrypoint."""
    st.set_page_config(page_title="Interpretable-CDSS (CPU Research)", layout="wide")
    resources = get_cached_cdss_resources()
    _init_session_defaults(resources["schema_fields"])

    i18n = resources["i18n_ur"] if st.session_state["lang"] == "ur" else resources["i18n_en"]
    if st.session_state["lang"] == "ur":
        st.markdown(
            "<style>"
            "[data-testid='stAppViewContainer'], [data-testid='stMain'] { direction: rtl !important; text-align: right; } "
            "[data-testid='stSlider'], [data-testid='stJson'] { direction: ltr !important; text-align: left; }"
            "</style>",
            unsafe_allow_html=True,
        )

    st.title(i18n["app_title"])
    st.error(i18n["disclaimer"])

    selected_page = st.sidebar.radio("Clinical Workspace", PAGES, key="nav_page")
    if selected_page == PAGES[0]:
        _render_page_home(resources, i18n)
    elif selected_page == PAGES[1]:
        _render_page_assessment(resources, i18n)
    elif selected_page == PAGES[2]:
        _render_page_explanation(resources)
    elif selected_page == PAGES[3]:
        _render_page_what_if(resources, i18n)
    elif selected_page == PAGES[4]:
        _render_page_evidence(resources, i18n)
    elif selected_page == PAGES[5]:
        _render_page_ed_triage()
    elif selected_page == PAGES[6]:
        _render_page_governance_cards(resources)
    elif selected_page == PAGES[7]:
        _render_page_audit_log()
    else:
        _render_page_settings(resources)


def _is_active_streamlit_runtime() -> bool:
    try:
        from streamlit.runtime.scriptrunner import get_script_run_ctx

        return get_script_run_ctx() is not None
    except Exception:
        return False


if __name__ == "__main__" or _is_active_streamlit_runtime() or "streamlit.testing" in sys.modules:
    render_streamlit_app()
