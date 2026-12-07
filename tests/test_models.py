"""
Unit tests for model loading, deterministic predictions, and calibration range.
"""

import os
import joblib
import pytest
import numpy as np
from sklearn.dummy import DummyClassifier

from src.data.preprocessing import (
    get_ckd_data_and_pipeline,
    get_diabetes_data_and_pipeline,
    get_heart_failure_data_and_pipeline,
    get_triage_data_and_pipeline
)

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "datasets")
MODELS_DIR = os.path.join(BASE_DIR, "models")

dummy = DummyClassifier(strategy="most_frequent")

@pytest.mark.parametrize("pipeline_name, data_loader", [
    ("chronic_kidney_disease_pipeline.joblib", lambda: get_ckd_data_and_pipeline(os.path.join(DATA_DIR, "chronic_kidney_disease.csv"), dummy)),
    ("early_stage_diabetes_pipeline.joblib", lambda: get_diabetes_data_and_pipeline(os.path.join(DATA_DIR, "early_stage_diabetes.csv"), dummy)),
    ("pakistan_heart_failure_pipeline.joblib", lambda: get_heart_failure_data_and_pipeline(os.path.join(DATA_DIR, "pakistan_heart_failure.csv"), dummy)),
    ("triage_acuity_pipeline.joblib", lambda: get_triage_data_and_pipeline(os.path.join(DATA_DIR, "triage.csv"), dummy))
])
def test_pipeline_inference(pipeline_name, data_loader):
    pipe_path = os.path.join(MODELS_DIR, pipeline_name)
    assert os.path.exists(pipe_path), f"Pipeline not found at {pipe_path}"

    pipeline = joblib.load(pipe_path)
    X, _, _, _ = data_loader()

    # Test batch prediction on first 5 rows
    sample_X = X.iloc[:5]
    probs = pipeline.predict_proba(sample_X)

    assert probs.shape == (5, 2)
    # Probabilities must be strictly bounded in [0, 1]
    assert np.all(probs >= 0.0)
    assert np.all(probs <= 1.0)
    # Sum of binary probabilities must equal 1
    assert np.allclose(probs.sum(axis=1), 1.0)

    # Determinism test: repeated runs with the same data give identical probabilities
    probs_repeat = pipeline.predict_proba(sample_X)
    assert np.array_equal(probs, probs_repeat), "Predictions must be strictly deterministic"
