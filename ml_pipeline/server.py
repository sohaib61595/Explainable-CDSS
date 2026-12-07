"""
CDSS Local Backend API Server (FastAPI + Uvicorn)
Exposes:
  - /api/health
  - /api/predict (real leak-free GBDT inference + TreeSHAP + Surrogate + Evidence + Kill-Switch + SHA-256 Audit)
  - /api/models-info (real executed benchmarks, calibration, DCA, robustness, bias, ER/SR governance JSONs)
  - /api/audit (cryptographic SHA-256 chain ledger & live integrity verification)
  - /figures/* (real generated SHAP Beeswarm & Calibration/DCA PNGs)
  - /* (Static React SPA build)
"""

import json
import os
import sys
from typing import Optional
import yaml
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict

CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
if CURRENT_DIR not in sys.path:
    sys.path.insert(0, CURRENT_DIR)

if getattr(sys, "frozen", False):
    BASE_DIR = getattr(sys, "_MEIPASS", os.path.dirname(sys.executable))
else:
    BASE_DIR = os.path.dirname(CURRENT_DIR)

if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

import ml_pipeline.cdss_engine as cdss_engine
from ml_pipeline.cdss_engine import predict_patient, PIPELINES
from src.adapters.registry import load_all_adapters, get_combined_ui_form_metadata
from src.audit.hash_chain import AuditChain

app = FastAPI(title="Interpretable-CDSS API", version="2.5-RESEARCH")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

METRICS_DIR = os.path.join(BASE_DIR, "reports", "metrics")
FIGURES_DIR = os.path.join(BASE_DIR, "reports", "figures")


class PatientData(BaseModel):
    model_config = ConfigDict(extra="allow")

    id: Optional[str] = "PK-BHU-2024-8841"
    name: Optional[str] = "Tariq Mahmood"
    nameUrdu: Optional[str] = "طارق محمود"
    sex: Optional[str] = "Male"
    age: Optional[float] = 58
    weight: Optional[float] = 74
    height: Optional[float] = 170
    sys: Optional[float] = 142
    dia: Optional[float] = 88
    hr: Optional[float] = 84
    spo2: Optional[float] = 97
    rr: Optional[float] = 18
    temp: Optional[float] = 98.4
    creatinine: Optional[float] = 1.8
    lvef: Optional[float] = 35
    fbg: Optional[float] = 154
    hba1c: Optional[float] = 8.4
    uacr: Optional[float] = 180
    na: Optional[float] = 136
    k: Optional[float] = 4.4
    platelets: Optional[float] = 240
    dyspnea: Optional[bool] = True
    edema: Optional[bool] = True
    fatigue: Optional[bool] = True
    polyuria: Optional[bool] = True
    chestTightness: Optional[bool] = False
    smoking: Optional[bool] = False
    viewerRole: Optional[str] = "clinician"
    killSwitchActive: Optional[bool] = False
    expectedDiabetesPrevalence: Optional[float] = 0.6154


@app.get("/api/health")
def health_check():
    return {
        "status": "healthy",
        "service": "Interpretable-CDSS",
        "version": "2.5-RESEARCH",
        "cpu_only": True,
        "models_loaded": list(PIPELINES.keys()),
    }


def _read_metric_json(filename: str):
    path = os.path.join(METRICS_DIR, filename)
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    return None


@app.get("/api/adapters")
def get_adapters_metadata():
    """Returns dynamic plug-in disease adapters, units, valid ranges, and EN/UR form labels (§2.2)."""
    adapters = load_all_adapters(base_dir=BASE_DIR)
    return get_combined_ui_form_metadata(adapters)


@app.get("/api/canonical-schema")
def get_canonical_schema():
    """Returns §3.6 cross-dataset canonical harmonisation vocabulary with verified units/bounds."""
    schema_path = os.path.join(BASE_DIR, "configs", "canonical_schema.yaml")
    if os.path.exists(schema_path):
        with open(schema_path, "r", encoding="utf-8") as f:
            return yaml.safe_load(f)
    return {"concepts": {}}


@app.get("/api/models-info")
def get_models_info():
    adapters_meta = get_combined_ui_form_metadata(load_all_adapters(base_dir=BASE_DIR))
    return {
        "disjoint_cohorts_disclosure": adapters_meta["disjoint_cohorts_disclosure"],
        "summary": _read_metric_json("all_models_summary.json"),
        "benchmarks": _read_metric_json("model_benchmark_comparison.json"),
        "missingness_audit": _read_metric_json("missingness_audit.json"),
        "missingness_ablation": _read_metric_json("missingness_ablation.json"),
        "correlation_audit": _read_metric_json("correlation_audit.json"),
        "calibration_ablation": _read_metric_json("calibration_ablation.json"),
        "explainer_crosscheck": _read_metric_json("explainer_crosscheck.json"),
        "surrogate_verification": _read_metric_json("surrogate_verification.json"),
        "stress_tests": _read_metric_json("stress_test_results.json"),
        "noise_robustness": _read_metric_json("noise_robustness.json"),
        "subgroup_bias": _read_metric_json("subgroup_bias_audit.json"),
        "governance_proxies": _read_metric_json("governance_proxies.json"),
        "clinical_expectation_audit": _read_metric_json("clinical_expectation_audit.json"),
        "too_good_to_be_true_audit": _read_metric_json("too_good_to_be_true_audit.json"),
        "optuna_tuning_audit": _read_metric_json("optuna_tuning_audit.json"),
        "disease_modules_manifest": _read_metric_json("disease_modules_manifest.json"),
        "section3_ablations": _read_metric_json("section3_ablations.json"),
        "ckd_cleaning_log": _read_metric_json("ckd_cleaning_log.json"),
        "ed_triage_synthetic_audit": _read_metric_json("ed_triage_synthetic_audit.json"),
        "provenance_caveat": cdss_engine.PROVENANCE_CAVEAT,
    }


@app.get("/api/audit")
def get_audit_chain():
    log_path = cdss_engine.AUDIT_LOG_PATH
    chain = AuditChain(log_path)
    integrity = chain.verify_integrity()
    entries = []
    if os.path.exists(log_path):
        with open(log_path, "r", encoding="utf-8") as f:
            for line in f:
                s = line.strip()
                if s:
                    entries.append(json.loads(s))
    return {
        "integrity": integrity,
        "entries": entries[-50:][::-1],  # newest first, max 50
    }


@app.post("/api/predict")
def predict_endpoint(patient: PatientData):
    try:
        data = patient.model_dump() if hasattr(patient, "model_dump") else patient.dict()
        result = predict_patient(data)
        return {
            "success": True,
            "data": result,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


if os.path.exists(FIGURES_DIR):
    app.mount("/figures", StaticFiles(directory=FIGURES_DIR), name="figures")

DIST_DIR = os.path.join(BASE_DIR, "react_app", "dist")
if not os.path.exists(DIST_DIR):
    DIST_DIR = os.path.join(os.getcwd(), "react_app", "dist")

if os.path.exists(DIST_DIR):
    app.mount("/", StaticFiles(directory=DIST_DIR, html=True), name="static_react")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)
