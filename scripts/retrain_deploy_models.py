"""
Slim retrain of the 4 deployable CarePath CDSS models (2027-01-02).

Why: the original trained artifacts (models/{task}_pipeline.joblib +
{task}_surrogate.joblib) were gitignored and never reached the hosted
deployment, so the safety kill-switch suppressed all AI evaluation live.
The user chose retraining over uploading the originals, knowing metrics
may differ from the original runs.

What this does (and does not) do:
  - Reuses the exact leak-free preprocessing pipelines from
    src/data/preprocessing.py and the selected model families /
    hyperparameters from src/models/train.py get_model_candidates().
  - CKD + triage keep the L3 missingness filter (<=25%) + missingness
    indicators the original summary records; diabetes + heart failure
    keep all features, no indicators.
  - Honest metrics via the existing evaluate_repeated_cv (Repeated
    Stratified 5x3 CV + bootstrap CIs), final fit on full data,
    surrogate distilled on pre-scaler clinical units exactly like
    train.py's production surrogate.
  - Updates models/metadata.json (transformed features + medians) and
    reports/metrics/all_models_summary.json + per-task metrics with the
    retrained values and explicit retrain provenance. It does NOT rerun
    the full L1-L11 benchmarking/audit suite, so other report JSONs
    (benchmarks, robustness, bias, ...) still describe the original runs.

Data provenance:
  - CKD: UCI #336 data.csv (400 rows), class -> target.
  - Diabetes: UCI #529 diabetes_data_upload.csv (520 rows), columns
    normalized to snake_case, class -> target.
  - Heart failure: UCI #519 heart_failure_clinical_records_dataset.csv
    (299 rows), DEATH_EVENT -> target, time kept in file but excluded
    by the preprocessing feature list (temporal leakage guard).
  - Triage: SUBSTITUTION. The original 4,000-row credentialed
    MIMIC-IV-ED sample is not available. This uses the open
    MIMIC-IV-ED Demo 2.2 triage.csv.gz from PhysioNet (~222 rows,
    ~207 with acuity), header stripped to the headerless layout
    TriageFeatureExtractor expects. Triage metrics from this demo
    subset are NOT comparable to the original cohort and must not be
    quoted as original performance.

Usage:
  python scripts/retrain_deploy_models.py [--skip-download]
Datasets land in datasets/ (gitignored). Artifacts land in models/
(gitignored; force-add / explicit-path upload to deploy).
"""

import argparse
import base64
import gzip
import hashlib
import io
import json
import os
import sys
import urllib.request
import zipfile
from datetime import datetime, timezone

import joblib
import pandas as pd

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from lightgbm import LGBMClassifier
from xgboost import XGBClassifier
from catboost import CatBoostClassifier

from src.config import CONFIG, SEED
from src.data.preprocessing import (
    get_ckd_data_and_pipeline,
    get_diabetes_data_and_pipeline,
    get_heart_failure_data_and_pipeline,
    get_triage_data_and_pipeline,
    get_transformed_feature_names,
    load_stateless_numeric_for_audit,
)
from src.models.evaluate import evaluate_repeated_cv
from src.models.explain import compute_global_shap
from src.models.surrogate_rules import distill_and_verify_surrogate

DATA_DIR = os.path.join(BASE_DIR, "datasets")
MODELS_DIR = os.path.join(BASE_DIR, "models")
METRICS_DIR = os.path.join(BASE_DIR, "reports", "metrics")

RETRAIN_DATE = datetime.now(timezone.utc).date().isoformat()

# Selected families + hyperparameters copied from
# src/models/train.py::get_model_candidates (incl. v1.6.0
# anti-overfitting regularization for diabetes XGBoost / HF CatBoost).
TASKS = [
    {
        "id": "chronic_kidney_disease",
        "name": "Chronic Kidney Disease Progression",
        "icd10_reference": "N18.9",
        "builder_fn": get_ckd_data_and_pipeline,
        "file": "chronic_kidney_disease.csv",
        "family": "LightGBM",
        "cls": LGBMClassifier,
        "kwargs": {"n_estimators": 100, "max_depth": 4, "num_leaves": 15,
                   "learning_rate": 0.05, "subsample_for_bin": 500,
                   "n_jobs": 1, "verbose": -1},
        "use_filter": True,
        "use_indicator": True,
        "source": "UCI #336 Chronic Kidney Disease data.csv (400 rows), class renamed to target",
        "source_url": "https://archive.ics.uci.edu/static/public/336/data.csv",
    },
    {
        "id": "early_stage_diabetes",
        "name": "Type 2 Diabetes Early-Stage Progression",
        "icd10_reference": "E11.9",
        "builder_fn": get_diabetes_data_and_pipeline,
        "file": "early_stage_diabetes.csv",
        "family": "XGBoost",
        "cls": XGBClassifier,
        "kwargs": {"n_estimators": 130, "max_depth": 2, "learning_rate": 0.05,
                   "min_child_weight": 5, "reg_alpha": 0.5, "reg_lambda": 6.0,
                   "subsample": 0.8, "colsample_bytree": 0.75,
                   "eval_metric": "logloss", "n_jobs": 1, "verbosity": 0},
        "use_filter": False,
        "use_indicator": False,
        "source": "UCI #529 Early Stage Diabetes diabetes_data_upload.csv (520 rows), snake_case columns, class renamed to target",
        "source_url": "https://archive.ics.uci.edu/static/public/529/early+stage+diabetes+risk+prediction+dataset.zip",
    },
    {
        "id": "pakistan_heart_failure",
        "name": "Heart Failure Decompensation & Survival",
        "icd10_reference": "I50.9",
        "builder_fn": get_heart_failure_data_and_pipeline,
        "file": "pakistan_heart_failure.csv",
        "family": "CatBoost",
        "cls": CatBoostClassifier,
        "kwargs": {"iterations": 140, "depth": 2, "learning_rate": 0.05,
                   "l2_leaf_reg": 20, "random_strength": 2.0,
                   "thread_count": 1, "verbose": 0},
        "use_filter": False,
        "use_indicator": False,
        "source": "UCI #519 Heart Failure Clinical Records (299 rows), DEATH_EVENT renamed to target, time excluded from features",
        "source_url": "https://archive.ics.uci.edu/static/public/519/heart+failure+clinical+records.zip",
    },
    {
        "id": "triage_acuity",
        "name": "Emergency Department Triage Acuity Flag",
        "icd10_reference": "R57.9",
        "builder_fn": get_triage_data_and_pipeline,
        "file": "triage.csv",
        "family": "LightGBM",
        "cls": LGBMClassifier,
        "kwargs": {"n_estimators": 100, "max_depth": 4, "num_leaves": 15,
                   "learning_rate": 0.05, "subsample_for_bin": 500,
                   "n_jobs": 1, "verbose": -1},
        "use_filter": True,
        "use_indicator": True,
        "source": ("SUBSTITUTION: open MIMIC-IV-ED Demo 2.2 triage.csv.gz from PhysioNet "
                   "(~222 rows, ~207 with acuity; 64 subjects), header stripped. "
                   "Original 4,000-row credentialed MIMIC-IV-ED sample unavailable; "
                   "demo-subset metrics are not comparable to the original cohort."),
        "source_url": "https://physionet.org/files/mimic-iv-ed-demo/2.2/ed/triage.csv.gz",
    },
]


def _fetch(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "carepath-cdss-retrain/1.0"})
    with urllib.request.urlopen(req, timeout=60) as resp:
        return resp.read()


def download_datasets() -> dict:
    """Fetch + normalize the 4 datasets into datasets/ (gitignored)."""
    os.makedirs(DATA_DIR, exist_ok=True)
    hashes = {}

    # CKD: UCI data.csv already uses wbcc/rbcc; only class -> target.
    raw = _fetch(TASKS[0]["source_url"])
    df = pd.read_csv(io.BytesIO(raw))
    df = df.rename(columns={"class": "target"})
    df.to_csv(os.path.join(DATA_DIR, "chronic_kidney_disease.csv"), index=False)

    # Diabetes: zip with diabetes_data_upload.csv; snake_case + class -> target.
    raw = _fetch(TASKS[1]["source_url"])
    with zipfile.ZipFile(io.BytesIO(raw)) as zf:
        name = [n for n in zf.namelist() if n.endswith(".csv")][0]
        df = pd.read_csv(io.BytesIO(zf.read(name)))
    df.columns = [c.strip().lower().replace(" ", "_") for c in df.columns]
    df = df.rename(columns={"class": "target"})
    df.to_csv(os.path.join(DATA_DIR, "early_stage_diabetes.csv"), index=False)

    # Heart failure: zip; DEATH_EVENT -> target (time kept, excluded downstream).
    raw = _fetch(TASKS[2]["source_url"])
    with zipfile.ZipFile(io.BytesIO(raw)) as zf:
        name = [n for n in zf.namelist() if n.endswith(".csv")][0]
        df = pd.read_csv(io.BytesIO(zf.read(name)))
    df = df.rename(columns={"DEATH_EVENT": "target"})
    df.to_csv(os.path.join(DATA_DIR, "pakistan_heart_failure.csv"), index=False)

    # Triage: PhysioNet demo, strip header for the headerless layout.
    raw = _fetch(TASKS[3]["source_url"])
    text = gzip.decompress(raw).decode("utf-8")
    lines = text.strip().splitlines()
    assert lines[0].startswith("subject_id,stay_id,temperature"), lines[0]
    with open(os.path.join(DATA_DIR, "triage.csv"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines[1:]) + "\n")

    for task in TASKS:
        path = os.path.join(DATA_DIR, task["file"])
        with open(path, "rb") as f:
            hashes[task["id"]] = hashlib.sha256(f.read()).hexdigest()
        print(f"  dataset {task['file']}: sha256={hashes[task['id']][:16]}...")
    return hashes


def _write_b64(path: str) -> None:
    """Write a base64 text copy next to a binary artifact.

    The hosted deployment is updated through a UTF-8-only file push, so
    binary .joblib artifacts travel as models/*.joblib.b64 and
    Dockerfile.backend decodes them back to .joblib at image build time.
    """
    with open(path, "rb") as f:
        encoded = base64.encodebytes(f.read()).decode("ascii")
    with open(path + ".b64", "w", encoding="ascii") as f:
        f.write(encoded)


def make_clf(task, seed_offset=0):
    kwargs = dict(task["kwargs"])
    if "CatBoost" in task["family"]:
        kwargs["random_seed"] = SEED + seed_offset
    else:
        kwargs["random_state"] = SEED + seed_offset
    return task["cls"](**kwargs)


def retrain_all(skip_download=False):
    os.makedirs(MODELS_DIR, exist_ok=True)
    os.makedirs(METRICS_DIR, exist_ok=True)
    hashes = {}
    if not skip_download:
        print("--> Downloading datasets")
        hashes = download_datasets()

    max_miss = CONFIG["missingness_and_compliance"]["high_missingness_threshold"]
    summary_path = os.path.join(METRICS_DIR, "all_models_summary.json")
    summary = {}
    if os.path.exists(summary_path):
        with open(summary_path, encoding="utf-8") as f:
            summary = json.load(f)
    metadata_path = os.path.join(MODELS_DIR, "metadata.json")
    metadata = {}
    if os.path.exists(metadata_path):
        with open(metadata_path, encoding="utf-8") as f:
            metadata = json.load(f)

    results = {}
    for task in TASKS:
        tid = task["id"]
        fpath = os.path.join(DATA_DIR, task["file"])
        bfn = task["builder_fn"]
        print(f"\n=== {tid} ({task['family']}) ===")

        def builder(clf, bf=bfn, fp=fpath, t=task):
            return bf(fp, clf, filter_high_missing=t["use_filter"],
                      max_missing_fraction=max_miss,
                      add_indicator=t["use_indicator"])

        X, y, base_cols, _ = builder(make_clf(task))
        print(f"  rows={len(y)} positives={int(y.sum())} base_features={len(base_cols)}")

        # Honest repeated-CV metrics (same evaluator as original training).
        metrics, _oof = evaluate_repeated_cv(
            pipeline_builder=lambda clf: builder(clf),
            X=X, y=y,
            classifier_cls=task["cls"],
            clf_kwargs=task["kwargs"],
            n_splits=CONFIG["cross_validation"]["n_splits"],
            n_repeats=CONFIG["cross_validation"]["n_repeats"],
            seed=SEED,
            return_oof=True,
        )
        print(f"  CV AUC={metrics['roc_auc']} {metrics['roc_auc_95ci']} "
              f"Brier={metrics['brier_score']} ECE={metrics['ece']} "
              f"Acc={metrics['accuracy']} Sens={metrics['sensitivity_recall']} "
              f"Spec={metrics['specificity']}")

        # Final production fit on full data.
        _, _, _, final_pipeline = builder(make_clf(task))
        final_pipeline.fit(X, y)
        transformed = get_transformed_feature_names(final_pipeline, base_cols)
        upstream = final_pipeline[:-1]
        fitted_clf = final_pipeline.named_steps["classifier"]
        X_trans = upstream.transform(X)
        assert X_trans.shape[1] == len(transformed), (X_trans.shape, transformed)
        print(f"  transformed_features={len(transformed)}")

        pipeline_path = os.path.join(MODELS_DIR, f"{tid}_pipeline.joblib")
        joblib.dump(final_pipeline, pipeline_path)
        _write_b64(pipeline_path)

        shap_ranking, shap_base = compute_global_shap(
            model=fitted_clf,
            X_sample=X_trans[:min(250, len(X_trans))],
            feature_names=transformed,
        )

        # Production surrogate on pre-scaler clinical units (as train.py).
        y_teacher = (final_pipeline.predict_proba(X)[:, 1] >= 0.5).astype(int)
        pre_scale = final_pipeline[:-2] if "scaler" in final_pipeline.named_steps else upstream
        X_clin = pre_scale.transform(X)
        surrogate, _rules, surr_ver = distill_and_verify_surrogate(
            X_train=X_clin, y_teacher_train=y_teacher,
            X_eval=X_clin, y_teacher_eval=y_teacher,
            feature_names=transformed,
            max_depth=CONFIG["surrogate_verification"]["max_depth"],
            min_samples_leaf=CONFIG["surrogate_verification"]["min_samples_leaf"],
            seed=SEED,
        )
        surrogate_path = os.path.join(MODELS_DIR, f"{tid}_surrogate.joblib")
        joblib.dump(surrogate, surrogate_path)
        _write_b64(surrogate_path)
        print(f"  surrogate fidelity={surr_ver['teacher_fidelity_accuracy']} "
              f"status={surr_ver['formal_verification_status']}")
        print(f"  artifacts: {os.path.getsize(pipeline_path)} + "
              f"{os.path.getsize(surrogate_path)} bytes")

        provenance = {
            "retrained": True,
            "retrain_date_utc": RETRAIN_DATE,
            "script": "scripts/retrain_deploy_models.py",
            "reason": ("Original artifacts were gitignored and absent from the hosted "
                       "deployment; user chose retraining over uploading originals. "
                       "Metrics below are retrained values and may differ from the "
                       "original runs; other report JSONs still describe original runs."),
            "dataset_source": task["source"],
            "dataset_source_url": task["source_url"],
            "dataset_file": f"datasets/{task['file']}",
            "dataset_sha256": hashes.get(tid),
            "n_rows_used": int(len(y)),
            "n_positive": int(y.sum()),
        }

        task_entry = {
            "model_id": tid,
            "model_name": task["name"],
            "icd10_reference": task["icd10_reference"],
            "selected_model_family": task["family"],
            "low_missingness_filter_applied": task["use_filter"],
            "missingness_indicators_included": task["use_indicator"],
            "base_input_features": base_cols,
            "transformed_features": transformed,
            "validation_protocol": "Repeated Stratified K-Fold CV (5x3 = 15 Folds)",
            "metrics": metrics,
            "shap_global_importances": shap_ranking,
            "shap_base_expected_value": shap_base,
            "artifact_path": pipeline_path,
            "surrogate_artifact_path": surrogate_path,
            "surrogate_verification": surr_ver,
            "retrain_provenance": provenance,
        }
        summary[tid] = task_entry
        with open(os.path.join(METRICS_DIR, f"{tid}_metrics.json"), "w", encoding="utf-8") as f:
            json.dump(task_entry, f, indent=2)

        # Metadata: transformed features + medians for the retrained pipeline.
        X_clean, _, _ = load_stateless_numeric_for_audit(tid, DATA_DIR)
        medians = {}
        for col in base_cols:
            if col in X_clean.columns:
                med = pd.to_numeric(X_clean[col], errors="coerce").median()
                medians[col] = round(float(med), 4) if pd.notna(med) else 0.0
            else:
                medians[col] = 0.0
        metadata[tid] = {
            "model_name": task["name"],
            "selected_family": task["family"],
            "icd10_reference": task["icd10_reference"],
            "base_features": base_cols,
            "transformed_features": transformed,
            "medians": medians,
        }
        results[tid] = {
            "n_rows": int(len(y)),
            "n_positive": int(y.sum()),
            "roc_auc": metrics["roc_auc"],
            "brier_score": metrics["brier_score"],
            "pipeline_bytes": os.path.getsize(pipeline_path),
            "surrogate_bytes": os.path.getsize(surrogate_path),
        }

    with open(summary_path, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)
    with open(metadata_path, "w", encoding="utf-8") as f:
        json.dump(metadata, f, indent=2)
    print("\nRETRAIN COMPLETE")
    print(json.dumps(results, indent=2))
    return results


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--skip-download", action="store_true",
                    help="reuse existing datasets/*.csv instead of downloading")
    args = ap.parse_args()
    retrain_all(skip_download=args.skip_download)
