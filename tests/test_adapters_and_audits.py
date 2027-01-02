"""
Tests for §2.1 & §2.2 Plug-in Adapters, DiseaseModule Bundles, Clinical Expectation Audits,
Too-Good-to-Be-True Audits, Offline Hybrid Evidence Retrieval, Hypothesis Property Tests,
and /api/adapters FastAPI Endpoint.
"""

import hashlib
import json
import os
import tempfile
import numpy as np
import pandas as pd
import pytest
import yaml
from fastapi.testclient import TestClient
from hypothesis import given, settings, strategies as st

from src.adapters.registry import load_all_adapters, get_combined_ui_form_metadata
from src.adapters.mimic_demo_adapter import MimicDemoRelationalAdapter
from src.core.model_spec import get_default_model_specs
from src.core.disease_module import (
    DiseaseModule,
    run_too_good_to_be_true_audit,
)
from src.data.missingness import check_data_compliance
from src.models.calibration_and_dca import expected_calibration_error, calibration_slope_intercept
from src.audit.privacy_aspect import redact_pii_dict, scan_for_pii_leakage
from src.evidence.retriever import OfflineEvidenceRetriever
from src.models.ed_triage_audit import VitalPlausibilityTransformer, normalize_chief_complaint
from ml_pipeline.cdss_engine import adjust_probability_prior_shift, DIABETES_TRAIN_PREVALENCE
from ml_pipeline.server import app


def test_adapter_discovery_and_leakage_denylist():
    adapters = load_all_adapters()
    assert set(adapters.keys()) == {
        "chronic_kidney_disease",
        "early_stage_diabetes",
        "pakistan_heart_failure",
        "triage_acuity",
    }

    for tid, adapter in adapters.items():
        X_clean, y = adapter.load_and_prepare()
        assert len(X_clean) == len(y)
        assert len(y) > 0
        # Enforce leakage deny-list strictly
        adapter.assert_no_leakage_columns(list(X_clean.columns))

        if tid == "pakistan_heart_failure":
            assert "time" not in X_clean.columns
            with pytest.raises(ValueError, match="Leakage deny-list"):
                adapter.assert_no_leakage_columns(["age", "time"])

        if tid == "triage_acuity":
            assert "subject_id" not in X_clean.columns
            assert "stay_id" not in X_clean.columns
            assert "acuity" not in X_clean.columns


def test_combined_ui_metadata_and_disjoint_disclosure():
    meta = get_combined_ui_form_metadata()
    assert "Modular Multi-Disease Architecture" in meta["disjoint_cohorts_disclosure"]
    assert len(meta["diseases"]) == 4
    keys = {f["key"] for f in meta["form_fields"]}
    assert {"age", "sys", "creatinine", "hba1c", "lvef"}.issubset(keys)


def test_model_specs_and_bundle_roundtrip():
    specs = get_default_model_specs()
    for fam in ["LightGBM", "XGBoost", "CatBoost", "RandomForest", "MLPClassifier_CPU_Sanity"]:
        assert fam in specs
        est = specs[fam].build_estimator(seed=42)
        assert est is not None

    bundle_path = os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
        "models",
        "bundles",
        "pakistan_heart_failure_v2.5.0.joblib",
    )
    assert os.path.exists(bundle_path)
    loaded = DiseaseModule.load(bundle_path)
    assert loaded.disease_id == "pakistan_heart_failure"
    assert loaded.clinical_expectation_audit["n_passed"] == loaded.clinical_expectation_audit["n_expectations_checked"]

    with tempfile.TemporaryDirectory() as tmpdir:
        out_p = loaded.save(tmpdir)
        reloaded = DiseaseModule.load(out_p)
        assert reloaded.selected_family == loaded.selected_family


def test_too_good_audit_detects_near_perfect_and_normal_bounds():
    adapters = load_all_adapters()
    ckd = adapters["chronic_kidney_disease"]
    X_ckd, y_ckd = ckd.load_and_prepare()
    audit_ckd = run_too_good_to_be_true_audit(
        pipeline=None,
        X_raw_clean=X_ckd,
        y=y_ckd,
        cv_roc_auc=0.9998,
        feature_names_clean=list(X_ckd.columns),
    )
    assert audit_ckd["triggered"] is True
    assert "hemo" in audit_ckd["near_deterministic_single_predictors"]

    hf = adapters["pakistan_heart_failure"]
    X_hf, y_hf = hf.load_and_prepare()
    audit_hf = run_too_good_to_be_true_audit(
        pipeline=None,
        X_raw_clean=X_hf,
        y=y_hf,
        cv_roc_auc=0.7967,
        feature_names_clean=list(X_hf.columns),
    )
    assert audit_hf["triggered"] is False


def test_offline_evidence_retriever_hybrid_bm25_tfidf():
    retriever = OfflineEvidenceRetriever()
    cards = retriever.retrieve_for_drivers(
        [{"feature": "serum_creatinine", "raw_feature": "sc"}, {"feature": "ejection_fraction"}],
        condition_hint="heart failure kidney",
        top_k=3,
    )
    assert len(cards) == 3
    assert all("evidence_pointer" in c and "card_id" in c and "citation_source" in c for c in cards)
    assert all("retrieval_engine" in c for c in cards)
    with pytest.raises(NotImplementedError):
        OfflineEvidenceRetriever(use_dense_embeddings=True)


def test_fastapi_adapters_and_models_info_endpoints():
    client = TestClient(app)
    resp = client.get("/api/adapters")
    assert resp.status_code == 200
    body = resp.json()
    assert len(body["diseases"]) == 4
    assert len(body["form_fields"]) >= 10

    info_resp = client.get("/api/models-info")
    assert info_resp.status_code == 200
    info = info_resp.json()
    assert "clinical_expectation_audit" in info
    assert "too_good_to_be_true_audit" in info
    assert "optuna_tuning_audit" in info
    assert "disjoint_cohorts_disclosure" in info


@given(
    probs=st.lists(st.floats(min_value=0.01, max_value=0.99, allow_nan=False), min_size=20, max_size=60),
    seed=st.integers(min_value=0, max_value=999),
)
@settings(max_examples=25, deadline=None)
def test_property_calibration_metrics_bounded(probs, seed):
    rng = np.random.RandomState(seed)
    p = np.array(probs, dtype=float)
    y = rng.binomial(1, p)
    ece = expected_calibration_error(y, p)
    assert 0.0 <= ece <= 1.0
    cal = calibration_slope_intercept(y, p)
    assert np.isfinite(cal["slope"]) and np.isfinite(cal["intercept"])


@given(
    creatinine=st.floats(min_value=-5.0, max_value=60.0, allow_nan=False),
    sys_bp=st.floats(min_value=10.0, max_value=320.0, allow_nan=False),
)
@settings(max_examples=25, deadline=None)
def test_property_compliance_gate_enforces_plausibility(creatinine, sys_bp):
    rec = {
        "age": 55,
        "sys": sys_bp,
        "dia": 80,
        "hr": 75,
        "spo2": 97,
        "creatinine": creatinine,
        "hba1c": 6.2,
        "fbg": 110,
        "lvef": 45,
    }
    res = check_data_compliance(rec)
    out_of_range = not (0.1 <= creatinine <= 35.0) or not (40.0 <= sys_bp <= 260.0)
    assert res["compliant"] is (not out_of_range)


@given(
    age=st.integers(min_value=1, max_value=110),
    fake_name=st.text(min_size=1, max_size=20),
    fake_phone=st.text(min_size=3, max_size=15),
)
@settings(max_examples=25, deadline=None)
def test_property_privacy_aspect_never_leaks_pii(age, fake_name, fake_phone):
    raw = {
        "age": age,
        "name": fake_name,
        "cnic": "35202-1234567-1",
        "phone": fake_phone,
        "dob": "1970-01-01",
    }
    redacted = redact_pii_dict(raw)
    scan = scan_for_pii_leakage(redacted)
    assert scan["pii_free"] is True
    assert redacted["age"] == age
    for pii_key in ("name", "cnic", "phone", "dob"):
        assert pii_key not in redacted



def test_section3_raw_sha256_integrity_and_data_cards():
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    sec3_path = os.path.join(base_dir, "reports", "metrics", "section3_ablations.json")
    ckd_log_path = os.path.join(base_dir, "reports", "metrics", "ckd_cleaning_log.json")
    assert os.path.exists(sec3_path)
    assert os.path.exists(ckd_log_path)

    with open(sec3_path, "r", encoding="utf-8") as f:
        sec3 = json.load(f)
    with open(ckd_log_path, "r", encoding="utf-8") as f:
        ckd_log = json.load(f)

    assert "Faisalabad" in sec3["provenance_caveat"]
    assert "Bangladesh" in sec3["provenance_caveat"]
    assert "India" in sec3["provenance_caveat"]

    pairs = {
        "heart_failure": ("datasets/pakistan_heart_failure.csv", "data/raw/heart_failure/pakistan_heart_failure.csv"),
        "diabetes_early": ("datasets/early_stage_diabetes.csv", "data/raw/diabetes_early/early_stage_diabetes.csv"),
        "ckd": ("datasets/chronic_kidney_disease.csv", "data/raw/ckd/chronic_kidney_disease.csv"),
        "triage_acuity": ("datasets/triage.csv", "data/raw/triage_acuity/triage.csv"),
    }
    for key, (ds_rel, raw_rel) in pairs.items():
        with open(os.path.join(base_dir, ds_rel), "rb") as f1, open(os.path.join(base_dir, raw_rel), "rb") as f2:
            h1 = hashlib.sha256(f1.read()).hexdigest()
            h2 = hashlib.sha256(f2.read()).hexdigest()
        assert h1 == h2 == sec3["raw_sha256_manifest"][key]["sha256"]
        data_card_path = os.path.join(base_dir, "data_cards", f"{key}.md")
        if os.path.isdir(os.path.join(base_dir, "data_cards")):
            assert os.path.exists(data_card_path)

    # §3.1, §3.2, §3.3 core constraints verified in metrics artifacts
    hf = sec3["heart_failure_section_3_1"]
    assert hf["not_deployable_with_time_leak_catboost"]["deployable"] is False
    assert hf["not_deployable_with_time_leak_catboost"]["roc_auc"] > hf["deployable_11_features_catboost"]["roc_auc"]

    dm = sec3["diabetes_early_section_3_2"]
    assert dm["groupkfold_no_duplicate_straddling"]["roc_auc"] < dm["ungrouped_5x3_cv"]["roc_auc"]
    assert dm["gender_fairness_flag"]["flagged_excessive_reliance"] is True

    assert ckd_log["sex_column_present"] is False
    assert ckd_log["ckd_epi_egfr_computable_on_csv"] is False
    assert ckd_log["substitutions_logged"]["whitespace_or_tab_trimmed"] >= 3


@given(
    p=st.floats(min_value=0.05, max_value=0.95, allow_nan=False),
    pi_low=st.floats(min_value=0.02, max_value=0.25, allow_nan=False),
)
@settings(max_examples=25, deadline=None)
def test_property_bayes_prior_shift_monotonic_and_bounded(p, pi_low):
    # Identity when target == training prevalence or None
    assert adjust_probability_prior_shift(p, DIABETES_TRAIN_PREVALENCE, None) == pytest.approx(p)
    assert adjust_probability_prior_shift(p, DIABETES_TRAIN_PREVALENCE, DIABETES_TRAIN_PREVALENCE) == pytest.approx(p)
    # Lower target community prevalence than ~61.5% must strictly lower posterior risk
    shifted = adjust_probability_prior_shift(p, DIABETES_TRAIN_PREVALENCE, pi_low)
    assert 0.0 < shifted < p


def test_api_predict_honors_diabetes_prior_shift_slider():
    client = TestClient(app)
    base_payload = {
        "id": "SIM-PRIOR-01",
        "age": 48,
        "sex": "Male",
        "sys": 130,
        "dia": 82,
        "hr": 78,
        "spo2": 98,
        "creatinine": 1.0,
        "lvef": 55,
        "fbg": 132,
        "hba1c": 6.8,
        "polyuria": True,
        "fatigue": True,
    }
    raw_resp = client.post("/api/predict", json={**base_payload, "expectedDiabetesPrevalence": 0.6154})
    adj_resp = client.post("/api/predict", json={**base_payload, "expectedDiabetesPrevalence": 0.10})
    assert raw_resp.status_code == 200 and adj_resp.status_code == 200

    raw_data = raw_resp.json()["data"]
    adj_data = adj_resp.json()["data"]
    assert "Faisalabad" in adj_data["provenance_caveat"]

    dm_raw = next(d for d in raw_data["diseases"] if d["id"] == "early_stage_diabetes")
    dm_adj = next(d for d in adj_data["diseases"] if d["id"] == "early_stage_diabetes")
    assert dm_adj["prior_shift_applied"] is True
    assert dm_adj["prob"] <= dm_raw["prob"]



def test_section34_ed_triage_plausibility_cc_norm_and_group_audit():
    df_test = pd.DataFrame([
        {
            "temperature": 37.0,  # Celsius -> 98.6 F
            "heartrate": 95,
            "resprate": 20,
            "o2sat": 105,  # Impossible >100 -> clipped to 100
            "sbp": 18,     # Impossible <30 -> clipped to 30
            "dbp": 60,
            "pain": "unable",
        }
    ])
    vt = VitalPlausibilityTransformer()
    out = vt.fit_transform(df_test)
    assert out[0, 0] == pytest.approx(98.6, abs=0.1)
    assert out[0, 3] == 100.0
    assert out[0, 4] == 30.0
    assert np.isnan(out[0, 6])

    norm_cc = normalize_chief_complaint("  SOB, CP, N/V/D  ")
    assert "shortness_of_breath" in norm_cc
    assert "chest_pain" in norm_cc
    assert "nausea_vomiting" in norm_cc

    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    with open(os.path.join(base_dir, "reports", "metrics", "ed_triage_synthetic_audit.json"), "r", encoding="utf-8") as f:
        ed_audit = json.load(f)
    edb = ed_audit["tasks"]["ED-B_high_acuity_SYNTHETIC"]
    assert edb["groupkfold_source_lineage_SYNTHETIC"]["roc_auc"] < edb["naive_5x3_cv_SYNTHETIC"]["roc_auc"]
    assert edb["real_data_sanity_check"]["n_samples"] == 207
    assert ed_audit["tasks"]["ED-A_admission"]["status"] == "BLOCKED_MISSING_EDSTAYS_CSV"


def test_section35_mimic_demo_relational_adapter_and_fhir_realism():
    # Absent real ODbL directory must raise explicit FileNotFoundError
    with tempfile.TemporaryDirectory() as empty_dir:
        missing_adapter = MimicDemoRelationalAdapter(mimic_dir=empty_dir)
        with pytest.raises(FileNotFoundError, match="MIMIC-IV Demo tables missing"):
            missing_adapter.load_tables()

    # Schema-faithful relational fixture testing linkage, ICD-10 trajectory, lab dict & FHIR export
    with tempfile.TemporaryDirectory() as tmpdir:
        pd.DataFrame([{"subject_id": 10000032, "gender": "F", "anchor_age": 52}]).to_csv(
            os.path.join(tmpdir, "patients.csv"), index=False
        )
        pd.DataFrame([{"subject_id": 10000032, "hadm_id": 22595853, "admission_type": "EW EMER."}]).to_csv(
            os.path.join(tmpdir, "admissions.csv"), index=False
        )
        pd.DataFrame([
            {"subject_id": 10000032, "hadm_id": 22595853, "seq_num": 2, "icd_code": "I509", "icd_version": 10},
            {"subject_id": 10000032, "hadm_id": 22595853, "seq_num": 1, "icd_code": "N189", "icd_version": 10},
        ]).to_csv(os.path.join(tmpdir, "diagnoses_icd.csv"), index=False)
        pd.DataFrame([
            {"itemid": 50912, "label": "Creatinine", "fluid": "Blood", "category": "Chemistry"},
        ]).to_csv(os.path.join(tmpdir, "d_labitems.csv"), index=False)
        pd.DataFrame([
            {"subject_id": 10000032, "hadm_id": 22595853, "itemid": 50912, "valuenum": 1.9, "valueuom": "mg/dL"},
        ]).to_csv(os.path.join(tmpdir, "labevents.csv"), index=False)

        adapter = MimicDemoRelationalAdapter(mimic_dir=tmpdir)
        tables = adapter.load_tables()
        assert len(tables) == 5

        lab_dict = adapter.build_labitem_dictionary()
        assert lab_dict[50912]["label"] == "Creatinine"
        assert lab_dict[50912]["unit"] == "mg/dL"

        dx = adapter.get_patient_icd10_trajectory(10000032)
        assert [d["icd_code"] for d in dx] == ["N189", "I509"]

        ed_sample = pd.DataFrame([{"subject_id": 10000032, "stay_id": 33258284}])
        link = adapter.link_ed_triage(ed_sample)
        assert link["matched_subjects_count"] == 1

        fhir = adapter.export_patient_fhir_r4_bundle(10000032)
        assert fhir["resourceType"] == "Bundle"
        rtypes = [e["resource"]["resourceType"] for e in fhir["entry"]]
        assert "Patient" in rtypes and "Condition" in rtypes and "Observation" in rtypes


def test_section36_canonical_schema_yaml_and_endpoint():
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    with open(os.path.join(base_dir, "configs", "canonical_schema.yaml"), "r", encoding="utf-8") as f:
        schema = yaml.safe_load(f)

    assert "concepts" in schema
    for cname, spec in schema["concepts"].items():
        # Rule §3.6: unknown LOINC/SNOMED codes kept explicitly null (never guessed)
        assert spec["loinc"] is None
        assert spec["snomed_ct"] is None
        assert "label_en" in spec and "label_ur" in spec

    assert schema["concepts"]["sex"]["dataset_columns"]["ckd"] is None

    client = TestClient(app)
    r_schema = client.get("/api/canonical-schema")
    assert r_schema.status_code == 200
    assert "serum_creatinine" in r_schema.json()["concepts"]

    r_info = client.get("/api/models-info")
    assert r_info.status_code == 200
    assert "ed_triage_synthetic_audit" in r_info.json()
