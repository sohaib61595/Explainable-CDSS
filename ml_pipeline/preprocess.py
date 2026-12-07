"""
Clinical Data Preprocessing Pipeline for CDSS
Prepares:
  1. Chronic Kidney Disease (CKD)
  2. Early Stage Type 2 Diabetes
  3. Pakistan Heart Failure Cohort
  4. Emergency Department Triage Acuity (MIMIC-IV)
"""

import pandas as pd
import numpy as np
import re

def clean_str(val):
    if pd.isna(val):
        return np.nan
    val_str = str(val).strip().lower()
    val_str = re.sub(r'[\t\r\n]', '', val_str)
    return val_str

# -------------------------------------------------------------
# 1. Chronic Kidney Disease
# -------------------------------------------------------------
def load_and_preprocess_ckd(filepath):
    df = pd.read_csv(filepath)
    df.columns = [c.strip() for c in df.columns]

    # Clean target
    df['target'] = df['target'].apply(clean_str)
    df['target'] = df['target'].map({'ckd': 1, 'notckd': 0})
    df = df.dropna(subset=['target'])
    df['target'] = df['target'].astype(int)

    # Clean categorical binary variables
    binary_yes_no = ['htn', 'dm', 'cad', 'pe', 'ane']
    for col in binary_yes_no:
        if col in df.columns:
            df[col] = df[col].apply(clean_str)
            df[col] = df[col].map({'yes': 1, 'no': 0})

    if 'rbc' in df.columns:
        df['rbc'] = df['rbc'].apply(clean_str).map({'normal': 1, 'abnormal': 0})
    if 'pc' in df.columns:
        df['pc'] = df['pc'].apply(clean_str).map({'normal': 1, 'abnormal': 0})
    if 'pcc' in df.columns:
        df['pcc'] = df['pcc'].apply(clean_str).map({'present': 1, 'notpresent': 0})
    if 'ba' in df.columns:
        df['ba'] = df['ba'].apply(clean_str).map({'present': 1, 'notpresent': 0})
    if 'appet' in df.columns:
        df['appet'] = df['appet'].apply(clean_str).map({'good': 1, 'poor': 0})

    # Numeric columns
    num_cols = ['age', 'bp', 'sg', 'al', 'su', 'bgr', 'bu', 'sc', 'sod', 'pot', 'hemo', 'pcv', 'wbcc', 'rbcc']
    for col in num_cols:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors='coerce')

    # Impute missing values with medians / modes
    medians = {}
    feature_cols = [c for c in df.columns if c != 'target']
    for col in feature_cols:
        med = df[col].median()
        if pd.isna(med):
            med = 0.0
        medians[col] = float(med)
        df[col] = df[col].fillna(med)

    X = df[feature_cols]
    y = df['target']
    return X, y, medians, feature_cols

# -------------------------------------------------------------
# 2. Early Stage Diabetes
# -------------------------------------------------------------
def load_and_preprocess_diabetes(filepath):
    df = pd.read_csv(filepath)
    df.columns = [c.strip().lower() for c in df.columns]

    df['target'] = df['target'].apply(clean_str).map({'positive': 1, 'negative': 0}).astype(int)
    df['gender'] = df['gender'].apply(clean_str).map({'male': 1, 'female': 0})

    feature_cols = [c for c in df.columns if c != 'target']
    for col in feature_cols:
        if col not in ['age', 'gender']:
            df[col] = df[col].apply(clean_str).map({'yes': 1, 'no': 0})

    medians = {}
    for col in feature_cols:
        med = float(df[col].median())
        medians[col] = med
        df[col] = df[col].fillna(med)

    X = df[feature_cols]
    y = df['target']
    return X, y, medians, feature_cols

# -------------------------------------------------------------
# 3. Pakistan Heart Failure
# -------------------------------------------------------------
def load_and_preprocess_heart_failure(filepath):
    df = pd.read_csv(filepath)
    df.columns = [c.strip().lower() for c in df.columns]

    # Target is already 1 (Death event / acute decompensation) or 0
    y = df['target'].astype(int)

    # Baseline features usable at intake triage:
    feature_cols = [
        'age', 'anaemia', 'creatinine_phosphokinase', 'diabetes',
        'ejection_fraction', 'high_blood_pressure', 'platelets',
        'serum_creatinine', 'serum_sodium', 'sex', 'smoking'
    ]

    X = df[feature_cols].copy()
    medians = {}
    for col in feature_cols:
        med = float(X[col].median())
        medians[col] = med
        X[col] = X[col].fillna(med)

    return X, y, medians, feature_cols

# -------------------------------------------------------------
# 4. Emergency Department Triage Acuity
# -------------------------------------------------------------
def load_and_preprocess_triage(filepath):
    df = pd.read_csv(filepath, header=None)
    # Expected columns: subject_id, stay_id, temp, hr, resp, o2, sbp, dbp, pain, acuity, chiefcomplaint
    col_names = ['subject_id', 'stay_id', 'temperature', 'heartrate', 'resprate', 'o2sat', 'sbp', 'dbp', 'pain', 'acuity', 'chiefcomplaint']
    df.columns = col_names[:len(df.columns)]

    # Target: High acuity triage alert (ESI 1 or 2 = 1, ESI >= 3 = 0)
    df['acuity'] = pd.to_numeric(df['acuity'], errors='coerce')
    df = df.dropna(subset=['acuity'])
    df['target'] = (df['acuity'] <= 2.0).astype(int)

    # Numeric vitals
    vitals = ['temperature', 'heartrate', 'resprate', 'o2sat', 'sbp', 'dbp']
    for v in vitals:
        df[v] = pd.to_numeric(df[v], errors='coerce')

    # Pain score (clean numeric 0-10)
    def parse_pain(val):
        if pd.isna(val):
            return np.nan
        val_str = str(val).strip().lower()
        try:
            return float(val_str)
        except ValueError:
            if 'severe' in val_str or 'critical' in val_str:
                return 9.0
            if 'mod' in val_str:
                return 5.0
            if 'mild' in val_str:
                return 2.0
            return np.nan

    df['pain_score'] = df['pain'].apply(parse_pain)

    # Chief complaint flags
    cc = df['chiefcomplaint'].fillna('').str.lower()
    df['cc_chest_pain'] = cc.apply(lambda s: 1 if ('chest' in s or 'cp' in s or 'angina' in s) else 0)
    df['cc_dyspnea'] = cc.apply(lambda s: 1 if ('sob' in s or 'dyspnea' in s or 'breath' in s) else 0)
    df['cc_abd_pain'] = cc.apply(lambda s: 1 if ('abd' in s or 'stomach' in s) else 0)
    df['cc_altered_mental'] = cc.apply(lambda s: 1 if ('mental' in s or 'confus' in s or 'stroke' in s or 'droop' in s) else 0)
    df['cc_trauma'] = cc.apply(lambda s: 1 if ('fall' in s or 'trauma' in s or 'mvc' in s) else 0)

    feature_cols = vitals + ['pain_score', 'cc_chest_pain', 'cc_dyspnea', 'cc_abd_pain', 'cc_altered_mental', 'cc_trauma']
    medians = {}
    for col in feature_cols:
        med = df[col].median()
        if pd.isna(med):
            med = 0.0
        medians[col] = float(med)
        df[col] = df[col].fillna(med)

    X = df[feature_cols].copy()
    y = df['target'].copy()

    return X, y, medians, feature_cols
