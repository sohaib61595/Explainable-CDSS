"""
Model Training & Explainability Pipeline for CDSS
Trains interpretable classifiers on:
  1. Chronic Kidney Disease (CKD)
  2. Type 2 Diabetes (Early Stage)
  3. Pakistan Heart Failure
  4. Emergency Triage Acuity
Calculates metrics, ROC-AUC, 5-Fold CV, and SHAP explainability.
"""

import os
import json
import joblib
import numpy as np
from sklearn.model_selection import train_test_split, StratifiedKFold, cross_val_score
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, roc_auc_score, precision_score, recall_score, f1_score
import shap

from preprocess import (
    load_and_preprocess_ckd,
    load_and_preprocess_diabetes,
    load_and_preprocess_heart_failure,
    load_and_preprocess_triage
)

DATA_DIR = r"C:\Users\rajan\OneDrive\Desktop\cdss\datasets"
MODELS_DIR = r"C:\Users\rajan\OneDrive\Desktop\cdss\models"
os.makedirs(MODELS_DIR, exist_ok=True)

evaluation_report = {}
metadata = {}

def train_and_evaluate(name, X, y, medians, feature_cols, n_estimators=100, max_depth=6):
    print("\n=======================================================")
    print(f"Training Model: {name}")
    print(f"Sample count: {len(X)}, Feature count: {len(feature_cols)}, Positive class: {sum(y)} ({sum(y)/len(y)*100:.1f}%)")

    # Stratified Train-Test Split
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    # Train Random Forest Classifier (ideal for clinical tabular data and SHAP TreeExplainer)
    clf = RandomForestClassifier(
        n_estimators=n_estimators,
        max_depth=max_depth,
        random_state=42,
        class_weight='balanced'
    )
    clf.fit(X_train, y_train)

    # Predictions & Probabilities
    y_pred = clf.predict(X_test)
    y_prob = clf.predict_proba(X_test)[:, 1]

    # Metrics
    acc = float(accuracy_score(y_test, y_pred))
    auc = float(roc_auc_score(y_test, y_prob)) if len(np.unique(y_test)) > 1 else 1.0
    prec = float(precision_score(y_test, y_pred, zero_division=0))
    rec = float(recall_score(y_test, y_pred, zero_division=0))
    f1 = float(f1_score(y_test, y_pred, zero_division=0))

    # 5-Fold Cross Validation
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    cv_scores = cross_val_score(clf, X, y, cv=cv, scoring='roc_auc')
    cv_mean = float(np.mean(cv_scores))
    cv_std = float(np.std(cv_scores))

    print(f"Test Accuracy: {acc:.4f} | ROC-AUC: {auc:.4f} | F1: {f1:.4f}")
    print(f"5-Fold CV ROC-AUC: {cv_mean:.4f} (+/- {cv_std:.4f})")

    # SHAP Explainability
    print("Computing SHAP feature importances...")
    explainer = shap.TreeExplainer(clf)
    sample_X = X_test.iloc[:min(100, len(X_test))]
    shap_vals = explainer.shap_values(sample_X)

    # In binary classification, shap_values can be a list [class0, class1] or an array
    if isinstance(shap_vals, list):
        mean_abs_shap = np.mean(np.abs(shap_vals[1]), axis=0)
    elif len(np.shape(shap_vals)) == 3:
        mean_abs_shap = np.mean(np.abs(shap_vals[:, :, 1]), axis=0)
    else:
        mean_abs_shap = np.mean(np.abs(shap_vals), axis=0)

    shap_importance = {}
    for feat, imp in sorted(zip(feature_cols, mean_abs_shap), key=lambda x: x[1], reverse=True):
        shap_importance[feat] = float(imp)

    top_3 = list(shap_importance.keys())[:3]
    print(f"Top 3 SHAP Features: {top_3}")

    # Save model artifact
    model_path = os.path.join(MODELS_DIR, f"{name}_model.joblib")
    joblib.dump(clf, model_path)

    # Save to report
    evaluation_report[name] = {
        "dataset_shape": list(X.shape),
        "test_size": len(X_test),
        "accuracy": round(acc, 4),
        "roc_auc": round(auc, 4),
        "precision": round(prec, 4),
        "recall": round(rec, 4),
        "f1_score": round(f1, 4),
        "cv_roc_auc_mean": round(cv_mean, 4),
        "cv_roc_auc_std": round(cv_std, 4),
        "top_features": list(shap_importance.keys())[:6],
        "feature_importances": shap_importance
    }

    metadata[name] = {
        "features": feature_cols,
        "medians": medians
    }

    return clf

def main():
    print("Starting Model Training Pipeline for CDSS...")

    # 1. Chronic Kidney Disease
    ckd_csv = os.path.join(DATA_DIR, "chronic_kidney_disease.csv")
    X_ckd, y_ckd, med_ckd, feats_ckd = load_and_preprocess_ckd(ckd_csv)
    train_and_evaluate("chronic_kidney_disease", X_ckd, y_ckd, med_ckd, feats_ckd, n_estimators=100, max_depth=5)

    # 2. Early Stage Diabetes
    t2d_csv = os.path.join(DATA_DIR, "early_stage_diabetes.csv")
    X_t2d, y_t2d, med_t2d, feats_t2d = load_and_preprocess_diabetes(t2d_csv)
    train_and_evaluate("type2_diabetes", X_t2d, y_t2d, med_t2d, feats_t2d, n_estimators=100, max_depth=6)

    # 3. Pakistan Heart Failure
    hf_csv = os.path.join(DATA_DIR, "pakistan_heart_failure.csv")
    X_hf, y_hf, med_hf, feats_hf = load_and_preprocess_heart_failure(hf_csv)
    train_and_evaluate("heart_failure", X_hf, y_hf, med_hf, feats_hf, n_estimators=100, max_depth=5)

    # 4. Emergency Triage Acuity (MIMIC-IV)
    triage_csv = os.path.join(DATA_DIR, "triage.csv")
    X_tri, y_tri, med_tri, feats_tri = load_and_preprocess_triage(triage_csv)
    train_and_evaluate("triage_acuity", X_tri, y_tri, med_tri, feats_tri, n_estimators=120, max_depth=6)

    # Write evaluation report and metadata
    report_path = os.path.join(MODELS_DIR, "evaluation_report.json")
    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(evaluation_report, f, indent=2)

    meta_path = os.path.join(MODELS_DIR, "metadata.json")
    with open(meta_path, "w", encoding="utf-8") as f:
        json.dump(metadata, f, indent=2)

    print("\n=======================================================")
    print("All 4 models successfully trained, validated, and saved!")
    print(f"Artifacts saved in: {MODELS_DIR}")

if __name__ == "__main__":
    main()
