"""
Data Profiling & Schema Verification Module (Phase 1)
Rule: Verify, don't assume. Real files are the truth.
Generates verifiable data profiles with exact statistics.
"""

import os
import json
import pandas as pd

def profile_dataset(name, filepath, header=0):
    if not os.path.exists(filepath):
        raise FileNotFoundError(f"Dataset {name} not found at {filepath}")

    if header is None:
        df = pd.read_csv(filepath, header=None)
    else:
        df = pd.read_csv(filepath, header=header)

    n_rows, n_cols = df.shape

    cols_profile = {}
    for col in df.columns:
        series = df[col]
        null_count = int(series.isnull().sum())
        null_pct = round((null_count / n_rows) * 100, 2)
        n_unique = int(series.nunique(dropna=True))

        col_info = {
            "dtype": str(series.dtype),
            "null_count": null_count,
            "null_percent": null_pct,
            "n_unique": n_unique
        }

        if pd.api.types.is_numeric_dtype(series):
            clean_s = series.dropna()
            if len(clean_s) > 0:
                col_info.update({
                    "mean": round(float(clean_s.mean()), 3),
                    "std": round(float(clean_s.std()), 3),
                    "min": round(float(clean_s.min()), 3),
                    "q25": round(float(clean_s.quantile(0.25)), 3),
                    "median": round(float(clean_s.median()), 3),
                    "q75": round(float(clean_s.quantile(0.75)), 3),
                    "max": round(float(clean_s.max()), 3)
                })
        else:
            top_vals = series.value_counts(dropna=False).head(5).to_dict()
            col_info["top_values"] = {str(k): int(v) for k, v in top_vals.items()}

        cols_profile[str(col)] = col_info

    return {
        "dataset_name": name,
        "filepath": filepath,
        "n_rows": n_rows,
        "n_columns": n_cols,
        "columns": cols_profile
    }

def run_profiling(data_dir=None, out_dir=None):
    if data_dir is None:
        data_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "datasets"))
    if out_dir is None:
        out_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "reports", "metrics"))

    os.makedirs(out_dir, exist_ok=True)

    datasets = {
        "chronic_kidney_disease": ("chronic_kidney_disease.csv", 0),
        "early_stage_diabetes": ("early_stage_diabetes.csv", 0),
        "pakistan_heart_failure": ("pakistan_heart_failure.csv", 0),
        "triage_acuity": ("triage.csv", None)  # MIMIC-IV triage is headerless
    }

    profiles = {}
    for name, (fname, hdr) in datasets.items():
        fpath = os.path.join(data_dir, fname)
        print(f"Profiling {name} from {fname}...")
        profiles[name] = profile_dataset(name, fpath, header=hdr)

    out_file = os.path.join(out_dir, "dataset_profiles.json")
    with open(out_file, "w", encoding="utf-8") as f:
        json.dump(profiles, f, indent=2)

    print(f"Data profiles saved to: {out_file}")
    return profiles

if __name__ == "__main__":
    run_profiling()
