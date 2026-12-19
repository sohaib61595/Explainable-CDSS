"""P11 / GATE G7 tests for the 9-page offline Streamlit app & FHIR R4 serializer."""

from __future__ import annotations

import time
from typing import Any, Dict, List

import pytest
from streamlit.testing.v1 import AppTest

from cdss.app.components import (
    COHORT_TRAINING_POPULATIONS,
    get_accessible_band_info,
    load_i18n_bundle,
)
from cdss.app.pages import (
    evaluate_what_if_scenario,
    get_audit_entries_for_viewer,
    inspect_input_data_quality,
    load_ed_triage_queue_preview,
)
from cdss.app.streamlit_app import PAGES, build_streamlit_view_model
from cdss.config import PROJECT_ROOT
from cdss.explain.narrative import generate_bilingual_narrative
from cdss.governance.killswitch import FALLBACK_USER_MESSAGE
from cdss.interop.fhir import (
    build_fhir_risk_assessment,
    build_fhir_risk_bundle,
    validate_fhir_risk_assessment_structure,
)

STREAMLIT_APP_PATH = str(PROJECT_ROOT / "src" / "cdss" / "app" / "streamlit_app.py")


def _sample_patient_payload() -> Dict[str, Any]:
    return {
        "id": "TEST-P11-001",
        "name": "Offline Test Profile",
        "age": 64,
        "sex": "male",
        "sys": 142,
        "dia": 88,
        "hr": 84,
        "rr": 18,
        "spo2": 96,
        "temp": 36.8,
        "pain": 2,
        "creatinine": 1.6,
        "lvef": 34,
        "na": 136,
        "hb": 11.4,
        "hba1c": 6.8,
        "fbg": 148,
        "alb": 1,
        "bun": 28,
        "platelets": 240,
        "cpk": 180,
        "polyuria": True,
        "polydipsia": True,
        "weight_loss": False,
        "htn": True,
        "dm": True,
        "smoking": False,
        "expectedDiabetesPrevalence": 0.10,
        "killSwitchActive": False,
    }


def _collect_rendered_text(at: AppTest) -> str:
    chunks: List[str] = []
    for elem_list in (
        at.title,
        at.subheader,
        at.header,
        at.markdown,
        at.info,
        at.warning,
        at.error,
        at.success,
        at.caption,
        at.text,
    ):
        for el in elem_list:
            chunks.append(str(getattr(el, "value", "")))
    return "\n".join(chunks)


def test_fhir_r4_risk_assessment_and_bundle_structure() -> None:
    bundle = build_fhir_risk_bundle(
        patient_id="SYN-100",
        sex="female",
        diseases=[
            {
                "id": "heart_failure",
                "name": "Heart Failure Mortality",
                "prob": 62.4,
                "icd10_reference": "I50.9",
            },
            {"id": "ckd", "name": "Chronic Kidney Disease", "prob": 0.31},
        ],
        key_inputs=[
            {"feature": "serum_creatinine", "value": 2.1, "unit": "mg/dL"},
            {"feature": "ejection_fraction", "value": 28, "unit": "%"},
        ],
        top_shap_drivers=[
            {"feature": "serum_creatinine", "log_odds_phi": 0.85},
            {"feature": "ejection_fraction", "log_odds_phi": 0.62},
        ],
        model_version="v1.0.0",
    )
    assert bundle["resourceType"] == "Bundle"
    assert bundle["type"] == "document"
    assert bundle["entry"][0]["resource"]["gender"] == "female"

    risk_res = bundle["entry"][1]["resource"]
    val = validate_fhir_risk_assessment_structure(risk_res)
    assert val["valid_structure"] is True, val["errors"]
    assert "TODO-VERIFY" in val["official_hl7_schema_validation"]
    assert risk_res["prediction"][0]["probabilityDecimal"] == pytest.approx(0.624, abs=1e-4)
    assert risk_res["prediction"][1]["probabilityDecimal"] == pytest.approx(0.31, abs=1e-4)
    assert len(risk_res["contained"]) == 2
    assert [b["reference"] for b in risk_res["basis"]] == ["#obs-1", "#obs-2"]
    assert (
        "Explanations show how the model reached a score, not why the patient is ill."
        in risk_res["note"][0]["text"]
    )
    assert (
        "Explanations show how the model reached a score, not why the patient is ill."
        in risk_res["note"][0]["text"]
    )


def test_fhir_validator_catches_invalid_structures() -> None:
    valid_ra = build_fhir_risk_assessment(
        patient_id="BAD-1",
        diseases=[{"name": "CKD", "prob": 0.45}],
        key_inputs=[{"feature": "serum_creatinine", "value": 1.2, "unit": "mg/dL"}],
    )
    corrupted = dict(valid_ra)
    corrupted["resourceType"] = "Observation"
    corrupted["status"] = "bogus"
    corrupted["prediction"] = [{"probabilityDecimal": 1.75, "qualitativeRisk": {}}]
    corrupted["basis"] = [{"reference": "#obs-999"}]
    corrupted["extension"] = []
    res = validate_fhir_risk_assessment_structure(corrupted)
    assert res["valid_structure"] is False
    assert len(res["errors"]) >= 5


def test_accessible_colorblind_bands_and_cohort_populations() -> None:
    low = get_accessible_band_info(12.0)
    mod = get_accessible_band_info(35.0)
    high = get_accessible_band_info(60.0)
    crit = get_accessible_band_info(82.0)
    assert len({low["symbol"], mod["symbol"], high["symbol"], crit["symbol"]}) == 4
    assert len({low["hex"], mod["hex"], high["hex"], crit["hex"]}) == 4
    assert "299" in COHORT_TRAINING_POPULATIONS["heart_failure"]
    assert "Faisalabad" in COHORT_TRAINING_POPULATIONS["heart_failure"]
    assert "2015" in COHORT_TRAINING_POPULATIONS["heart_failure"]
    assert "SYNTHETIC" in COHORT_TRAINING_POPULATIONS["ed_triage"].upper()


def test_golden_bilingual_narrative_and_warm_cpu_latency() -> None:
    drivers = [
        {
            "feature": "serum_creatinine",
            "value": 2.1,
            "unit": "mg/dL",
            "direction": "risk_elevating",
        },
        {
            "feature": "ejection_fraction",
            "value": 25,
            "unit": "%",
            "direction": "risk_elevating",
        },
    ]
    n1 = generate_bilingual_narrative(drivers, 0.78)
    n2 = generate_bilingual_narrative(drivers, 0.78)
    assert n1 == n2
    assert (
        n1["en"]
        == "Estimated risk is higher mainly because: serum creatinine 2.1 mg/dL (elevated contribution); ejection fraction 25 % (elevated contribution)."
    )
    assert n1["ur"] and len(n1["ur"]) > 10
    ur_bundle = load_i18n_bundle("ur")
    assert "pending" in ur_bundle["urdu_review_notice"].lower()

    payload = _sample_patient_payload()
    # Warm-up once to simulate cached st.cache_resource runtime
    _ = build_streamlit_view_model(payload, lang="en")
    t0 = time.perf_counter()
    res = build_streamlit_view_model(payload, lang="en")
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    assert elapsed_ms < 1000.0, f"Warm CPU interaction took {elapsed_ms:.1f} ms (>= 1000 ms)"
    assert res["diseases"]


def test_pages_helpers_what_if_unit_alerts_and_audit_rbac() -> None:
    payload = _sample_patient_payload()
    unit_bad = dict(payload)
    unit_bad["creatinine"] = 185.0  # umol/L mistakenly entered in mg/dL
    dq = inspect_input_data_quality(unit_bad)
    assert dq["unit_suspicion_warnings"]

    wi = evaluate_what_if_scenario(payload, "creatinine", 3.2, lang="en")
    assert "NOT CAUSAL" in wi["associational_disclaimer"].upper()
    assert wi["baseline"]["diseases"] and wi["modified"]["diseases"]

    queue = load_ed_triage_queue_preview(max_rows=10)
    assert not queue.empty
    assert (queue["cohort_tag"] == "SYNTHETIC DATA").all()

    denied = get_audit_entries_for_viewer("patient")
    assert denied["authorized"] is False
    assert denied["entries"] == []
    allowed = get_audit_entries_for_viewer("developer_auditor")
    assert allowed["authorized"] is True


def test_streamlit_apptest_all_9_pages_smoke() -> None:
    at = AppTest.from_file(STREAMLIT_APP_PATH).run(timeout=30)
    assert not at.exception, f"Initial load exception: {at.exception}"
    for page in PAGES:
        at.sidebar.radio(key="nav_page").set_value(page).run(timeout=30)
        assert not at.exception, f"Exception on page '{page}': {at.exception}"


def test_streamlit_patient_role_hides_developer_fields() -> None:
    at = AppTest.from_file(STREAMLIT_APP_PATH).run(timeout=30)
    at.sidebar.radio(key="nav_page").set_value(PAGES[2]).run(timeout=30)  # Explanation
    assert not at.exception
    at.selectbox(key="explain_role_sel").set_value("patient").run(timeout=30)
    assert not at.exception
    rendered = _collect_rendered_text(at)
    assert "Patient View" in rendered
    for forbidden in (
        "config_sha256",
        "data_sha256",
        "audit_entry",
        "Developer / Auditor Technical Trace",
        "SHAP Impact",
        "log_odds_phi",
    ):
        assert forbidden not in rendered, f"Developer field leaked into patient view: {forbidden}"
    assert len(at.json) == 0

    # Also verify Audit Log page denies Patient role
    at.sidebar.radio(key="nav_page").set_value(PAGES[7]).run(timeout=30)
    assert not at.exception
    audit_text = _collect_rendered_text(at)
    assert "restricted" in audit_text.lower()
    assert len(at.json) == 0


def test_streamlit_killswitch_and_urdu_rtl_mode() -> None:
    at = AppTest.from_file(STREAMLIT_APP_PATH).run(timeout=30)
    at.sidebar.radio(key="nav_page").set_value(PAGES[8]).run(timeout=30)  # Settings
    assert not at.exception
    at.selectbox(key="settings_lang").set_value("ur").run(timeout=30)
    at.checkbox(key="settings_killswitch").set_value(True).run(timeout=30)
    assert not at.exception
    settings_txt = _collect_rendered_text(at)
    assert "direction: rtl" in settings_txt
    assert "pending" in settings_txt.lower()

    # Return to Patient Assessment: scores MUST be suppressed
    at.sidebar.radio(key="nav_page").set_value(PAGES[1]).run(timeout=30)
    assert not at.exception
    assess_txt = _collect_rendered_text(at)
    assert FALLBACK_USER_MESSAGE in assess_txt
    assert "CV Uncertainty Interval" not in assess_txt
