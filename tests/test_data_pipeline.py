"""
Unit tests for data preprocessing and zero-leakage pipeline construction.
"""

import os
import numpy as np
import pandas as pd
from sklearn.pipeline import Pipeline
from sklearn.dummy import DummyClassifier

from src.data.preprocessing import (
    CKDFeatureCleaner,
    get_ckd_data_and_pipeline,
    get_diabetes_data_and_pipeline,
    get_heart_failure_data_and_pipeline,
    get_triage_data_and_pipeline
)

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "datasets")

def test_ckd_feature_cleaner():
    cleaner = CKDFeatureCleaner()
    df_raw = pd.DataFrame({
        "pcv": ["44", " 32\t", "?", "52"],
        "wc": ["7800", "\t6200", "?", "9800"],
        "rc": ["5.2", "4.8\t", "?", "3.9"],
        "dm": ["yes", "no", "\tyes", "no"],
        "cad": ["no", "\tno", "yes", "no"]
    })
    transformed = cleaner.fit_transform(df_raw)

    assert pd.isna(transformed[2, 0])
    assert transformed[1, 0] == 32.0
    assert transformed[2, 3] == 1.0  # dm = yes
    assert transformed[1, 4] == 0.0  # cad = no

def test_dataset_loaders():
    dummy = DummyClassifier(strategy="most_frequent")

    # CKD
    X_ckd, y_ckd, _, pipe_ckd = get_ckd_data_and_pipeline(
        os.path.join(DATA_DIR, "chronic_kidney_disease.csv"), dummy
    )
    assert len(X_ckd) == 400
    assert len(y_ckd) == 400
    assert (y_ckd == 1).sum() == 250
    assert (y_ckd == 0).sum() == 150

    # Diabetes
    X_dm, y_dm, _, pipe_dm = get_diabetes_data_and_pipeline(
        os.path.join(DATA_DIR, "early_stage_diabetes.csv"), dummy
    )
    assert len(X_dm) == 520
    assert (y_dm == 1).sum() == 320
    assert (y_dm == 0).sum() == 200

    # Heart Failure
    X_hf, y_hf, _, pipe_hf = get_heart_failure_data_and_pipeline(
        os.path.join(DATA_DIR, "pakistan_heart_failure.csv"), dummy
    )
    assert len(X_hf) == 299
    assert (y_hf == 1).sum() == 96
    assert (y_hf == 0).sum() == 203

    # Triage
    X_tr, y_tr, _, pipe_tr = get_triage_data_and_pipeline(
        os.path.join(DATA_DIR, "triage.csv"), dummy
    )
    assert len(X_tr) > 3000
    assert set(np.unique(y_tr)).issubset({0, 1})

def test_pipeline_zero_leakage():
    dummy = DummyClassifier(strategy="most_frequent")
    _, _, _, pipe = get_heart_failure_data_and_pipeline(
        os.path.join(DATA_DIR, "pakistan_heart_failure.csv"), dummy
    )
    assert isinstance(pipe, Pipeline)

    # Imputer & scaler must not be fitted prior to fit()
    imputer = pipe.named_steps["imputer"]
    assert not hasattr(imputer, "statistics_")

    scaler = pipe.named_steps["scaler"]
    assert not hasattr(scaler, "mean_")
