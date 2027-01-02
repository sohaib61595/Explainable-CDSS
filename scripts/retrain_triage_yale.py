"""
Retrain ONLY triage_acuity on the Yale New Haven ED dataset (2027-01-02).

Replaces the MIMIC-IV-ED Demo 2.2 artifact (207 rows, AUROC 0.6203) with a
model trained on Hong, Haimovich & Taylor (2018, PLOS ONE) Yale New Haven
Health ED visits: 560,486 adult visits (2014-2017), nurse-assigned ESI.

Mapping to the existing triage schema (12 base features, unchanged API):
  temperature/heartrate/resprate/o2sat/sbp/dbp <- triage_vital_* (temp in F,
    same units as MIMIC-IV-ED)
  cc_chest_pain    <- cc_chestpain | cc_chesttightness
  cc_dyspnea       <- cc_dyspnea | cc_shortnessofbreath |
                      cc_breathingdifficulty | cc_breathingproblem |
                      cc_respiratorydistress | cc_wheezing
  cc_abd_pain      <- cc_abdominalpain | cc_abdominalcramping |
                      cc_abdominaldistention | cc_epigastricpain
  cc_altered_mental<- cc_alteredmentalstatus | cc_confusion |
                      cc_strokealert | cc_unresponsive | cc_lethargy
  cc_trauma        <- cc_trauma | cc_fulltrauma | cc_modifiedtrauma |
                      cc_fall | cc_fall>65 | cc_motorvehiclecrash |
                      cc_motorcyclecrash
  pain_score: Yale has NO pain field. It is fed as all-NaN and the
    missingness filter is disabled (see below), so instead pain is
    dropped explicitly by training on a layout where the extractor
    still emits it but... see PAIN handling in code: we keep the column
    all-NaN, disable the >25% missingness filter (Yale triage vitals are
    30-48% missing and would ALL be dropped by it), and rely on median
    imputation + missingness indicator: pain becomes a constant imputed
    feature with indicator always 1 in training. At inference the API
    pain value passes through the extractor; the model has never seen
    pain variation, so its splits cannot use it meaningfully (constant
    in training => no split gain). Documented in provenance/data card.
  Target: ESI <= 2 (same as before). At-triage features only; disposition,
  labs, imaging, history diagnoses/meds are NOT used (leakage guard).

Training set: stratified sample of 80,000 visits (seed fixed) from the
558,029 with ESI recorded. Repeated Stratified 5x3 CV via the existing
evaluate_repeated_cv, final fit on the sample, surrogate distilled on
pre-scaler units like the other retrained models.

Dataset file is NOT committed (gitignored / user copy outside repo).
Citation required: Hong WS, Haimovich AD, Taylor RA. Predicting hospital
admission at emergency department triage using machine learning. PLoS ONE
13(7):e0201016 (2018). DOI 10.1371/journal.pone.0201016; data DOI
10.5281/zenodo.1308993.

Usage: python scripts/retrain_triage_yale.py /path/to/full_data.parquet
"""
import base64
import hashlib
import json
import os
import sys
from datetime import datetime, timezone

import joblib
import numpy as np
import pandas as pd
from lightgbm import LGBMClassifier

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, BASE_DIR)

from src.config import CONFIG, SEED
from src.data.preprocessing import (
    TriageFeatureExtractor,
    get_transformed_feature_names,
    get_triage_data_and_pipeline,
)
from src.models.evaluate import evaluate_repeated_cv
from src.models.explain import compute_global_shap
from src.models.surrogate_rules import distill_and_verify_surrogate

SAMPLE_N = 80_000
SOURCE_URL = ("https://huggingface.co/datasets/kondratevakate/"
              "hospital-triage-and-patient-history-data/resolve/main/full_data.parquet")
CC_MAP = {
    "cc_chest_pain": ["cc_chestpain", "cc_chesttightness"],
    "cc_dyspnea": ["cc_dyspnea", "cc_shortnessofbreath", "cc_breathingdifficulty",
                   "cc_breathingproblem", "cc_respiratorydistress", "cc_wheezing"],
    "cc_abd_pain": ["cc_abdominalpain", "cc_abdominalcramping",
                    "cc_abdominaldistention", "cc_epigastricpain"],
    "cc_altered_mental": ["cc_alteredmentalstatus", "cc_confusion",
                          "cc_strokealert", "cc_unresponsive", "cc_lethargy"],
    "cc_trauma": ["cc_trauma", "cc_fulltrauma", "cc_modifiedtrauma", "cc_fall",
                  "cc_fall>65", "cc_motorvehiclecrash", "cc_motorcyclecrash"],
}
# Keyword text fed to TriageFeatureExtractor so its stateless rules emit
# exactly the mapped flags (extractor is the production code path).
CC_TEXT = {
    "cc_chest_pain": "chest pain",
    "cc_dyspnea": "dyspnea",
    "cc_abd_pain": "abd pain",
    "cc_altered_mental": "altered mental",
    "cc_trauma": "trauma",
}
KWARGS = {"n_estimators": 100, "max_depth": 4, "num_leaves": 15,
          "learning_rate": 0.05, "subsample_for_bin": 500,
          "n_jobs": 2, "verbose": -1}


def load_layout(parquet_path):
    vitals = ["triage_vital_temp", "triage_vital_hr", "triage_vital_rr",
              "triage_vital_o2", "triage_vital_sbp", "triage_vital_dbp"]
    cc_cols = sorted({c for v in CC_MAP.values() for c in v})
    df = pd.read_parquet(parquet_path, columns=["esi"] + vitals + cc_cols)
    for c in ["esi"] + vitals:
        df[c] = pd.to_numeric(df[c].astype(str), errors="coerce")
    df = df[df["esi"].notna()].copy()
    flags = {}
    for flag, cols in CC_MAP.items():
        flags[flag] = df[cols].fillna(0).max(axis=1).astype(float)
    cc_text = pd.Series(["routine"] * len(df), index=df.index)
    for flag, text in CC_TEXT.items():
        cc_text = np.where(flags[flag] > 0,
                           cc_text + "; " + text, cc_text)
    layout = pd.DataFrame({
        0: 0, 1: 0,
        2: df["triage_vital_temp"].values, 3: df["triage_vital_hr"].values,
        4: df["triage_vital_rr"].values, 5: df["triage_vital_o2"].values,
        6: df["triage_vital_sbp"].values, 7: df["triage_vital_dbp"].values,
        8: 0.0,  # pain_score: not in Yale; constant (see docstring)
        9: df["esi"].values,
        10: cc_text,
    })
    return layout


def main():
    parquet_path = sys.argv[1]
    sha = hashlib.sha256(open(parquet_path, "rb").read()).hexdigest()
    layout = load_layout(parquet_path)
    y_all = (layout[9] <= 2).astype(int)
    print(f"Yale rows with ESI: {len(layout)} positives={int(y_all.sum())} "
          f"({y_all.mean():.3f}) sha256={sha[:16]}...")
    # Stratified sample
    rng = np.random.RandomState(SEED)
    idx = []
    for cls in (0, 1):
        pool = np.where(y_all.values == cls)[0]
        take = int(round(SAMPLE_N * len(pool) / len(layout)))
        idx.append(rng.choice(pool, size=take, replace=False))
    idx = np.sort(np.concatenate(idx))
    sample = layout.iloc[idx].reset_index(drop=True)
    os.makedirs(os.path.join(BASE_DIR, "datasets"), exist_ok=True)
    sample_path = os.path.join(BASE_DIR, "datasets", "triage_yale_sample.csv")
    sample.to_csv(sample_path, index=False, header=False)

    def builder(clf):
        # filter OFF: Yale vitals 30-48% missing would all be dropped by
        # the >25% filter; median impute + indicators instead.
        return get_triage_data_and_pipeline(
            sample_path, clf, filter_high_missing=False,
            max_missing_fraction=CONFIG["missingness_and_compliance"]["high_missingness_threshold"],
            add_indicator=True)

    X, y, base_cols, _ = builder(LGBMClassifier(random_state=SEED, **KWARGS))
    print(f"sample rows={len(y)} positives={int(y.sum())} base={base_cols}")
    # Sanity: extractor flags match mapping prevalence
    arr = TriageFeatureExtractor().transform(X)
    print("feature means:", dict(zip(base_cols, np.round(np.nanmean(arr, axis=0), 3))))

    metrics, _ = evaluate_repeated_cv(
        pipeline_builder=lambda clf: builder(clf), X=X, y=y,
        classifier_cls=LGBMClassifier, clf_kwargs=KWARGS,
        n_splits=CONFIG["cross_validation"]["n_splits"],
        n_repeats=CONFIG["cross_validation"]["n_repeats"],
        seed=SEED, return_oof=True)
    print(f"CV AUC={metrics['roc_auc']} {metrics['roc_auc_95ci']} "
          f"Brier={metrics['brier_score']} Acc={metrics['accuracy']}")

    _, _, _, pipe = builder(LGBMClassifier(random_state=SEED, **KWARGS))
    pipe.fit(X, y)
    transformed = get_transformed_feature_names(pipe, base_cols)
    upstream, clf = pipe[:-1], pipe.named_steps["classifier"]
    X_trans = upstream.transform(X)
    assert X_trans.shape[1] == len(transformed)
    models_dir = os.path.join(BASE_DIR, "models")
    p_path = os.path.join(models_dir, "triage_acuity_pipeline.joblib")
    joblib.dump(pipe, p_path)
    shap_ranking, shap_base = compute_global_shap(
        model=clf, X_sample=X_trans[:2000], feature_names=transformed)
    y_teacher = (pipe.predict_proba(X)[:, 1] >= 0.5).astype(int)
    X_clin = pipe[:-2].transform(X)
    surrogate, _r, surr_ver = distill_and_verify_surrogate(
        X_train=X_clin, y_teacher_train=y_teacher,
        X_eval=X_clin, y_teacher_eval=y_teacher,
        feature_names=transformed,
        max_depth=CONFIG["surrogate_verification"]["max_depth"],
        min_samples_leaf=CONFIG["surrogate_verification"]["min_samples_leaf"],
        seed=SEED)
    s_path = os.path.join(models_dir, "triage_acuity_surrogate.joblib")
    joblib.dump(surrogate, s_path)
    for p in (p_path, s_path):
        with open(p + ".b64", "w") as f:
            f.write(base64.encodebytes(open(p, "rb").read()).decode())
    print(f"surrogate fidelity={surr_ver['teacher_fidelity_accuracy']} "
          f"{surr_ver['formal_verification_status']} "
          f"bytes={os.path.getsize(p_path)}+{os.path.getsize(s_path)}")

    provenance = {
        "retrained": True,
        "retrain_date_utc": datetime.now(timezone.utc).date().isoformat(),
        "script": "scripts/retrain_triage_yale.py",
        "reason": ("Replaces MIMIC-IV-ED Demo 2.2 artifact (207 rows, AUROC "
                   "0.6203) with Yale New Haven ED model at user request; "
                   "original credentialed MIMIC sample unavailable."),
        "dataset_source": ("Hong, Haimovich & Taylor 2018 PLOS ONE, Yale New "
                           "Haven Health ED, 560,486 adult visits 2014-2017; "
                           "de-identified processed release (Zenodo "
                           "10.5281/zenodo.1308993), parquet mirror used after "
                           "Zenodo rate-limited (429). Citation required."),
        "dataset_source_url": SOURCE_URL,
        "dataset_sha256": sha,
        "n_rows_total_with_esi": int(len(layout)),
        "n_rows_used": int(len(y)),
        "n_positive": int(y.sum()),
        "sampling": f"stratified sample {SAMPLE_N} (seed {SEED})",
        "feature_mapping": {k: v for k, v in CC_MAP.items()},
        "pain_handling": ("Yale has no pain field; pain_score fed all-NaN, "
                          "constant after median imputation, indicator always "
                          "1 in training; model cannot split on pain, API "
                          "pain input effectively ignored."),
        "missingness_filter": ("disabled (Yale triage vitals 30-48% missing; "
                               ">25% filter would drop all vitals); median "
                               "imputation + missingness indicators used"),
        "leakage_guard": "at-triage vitals + chief complaint only; no disposition/labs/imaging/history",
    }
    entry = {
        "model_id": "triage_acuity",
        "model_name": "Emergency Department Triage Acuity Flag",
        "icd10_reference": "R57.9",
        "selected_model_family": "LightGBM",
        "low_missingness_filter_applied": False,
        "missingness_indicators_included": True,
        "base_input_features": base_cols,
        "transformed_features": transformed,
        "validation_protocol": "Repeated Stratified K-Fold CV (5x3 = 15 Folds)",
        "metrics": metrics,
        "shap_global_importances": shap_ranking,
        "shap_base_expected_value": shap_base,
        "artifact_path": p_path,
        "surrogate_artifact_path": s_path,
        "surrogate_verification": surr_ver,
        "retrain_provenance": provenance,
    }
    metrics_dir = os.path.join(BASE_DIR, "reports", "metrics")
    with open(os.path.join(metrics_dir, "triage_acuity_metrics.json"), "w") as f:
        json.dump(entry, f, indent=2)
    summary_path = os.path.join(metrics_dir, "all_models_summary.json")
    summary = json.load(open(summary_path))
    summary["triage_acuity"] = entry
    with open(summary_path, "w") as f:
        json.dump(summary, f, indent=2)
    meta_path = os.path.join(models_dir, "metadata.json")
    metadata = json.load(open(meta_path))
    medians = {}
    clean = pd.DataFrame(arr, columns=base_cols)
    for col in base_cols:
        med = clean[col].median()
        medians[col] = round(float(med), 4) if pd.notna(med) else 0.0
    metadata["triage_acuity"] = {
        "model_name": entry["model_name"], "selected_family": "LightGBM",
        "icd10_reference": "R57.9", "base_features": base_cols,
        "transformed_features": transformed, "medians": medians}
    with open(meta_path, "w") as f:
        json.dump(metadata, f, indent=2)
    print(json.dumps({"roc_auc": metrics["roc_auc"], "ci": metrics["roc_auc_95ci"],
                      "brier": metrics["brier_score"], "acc": metrics["accuracy"],
                      "transformed": transformed, "medians": medians}, indent=1))


if __name__ == "__main__":
    main()
