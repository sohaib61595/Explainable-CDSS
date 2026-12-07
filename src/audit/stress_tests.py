"""
Missingness Stress Testing Module (L3).
Literature trace: Li 2025 & Nazar 2026 — evaluates performance degradation under
synthetic MCAR missingness (10%, 25%, 50%, 75%) vs baseline clean validation folds.
"""

import numpy as np
from sklearn.model_selection import StratifiedKFold
from sklearn.metrics import roc_auc_score, accuracy_score, brier_score_loss

from src.config import CONFIG, SEED
from src.data.missingness import check_data_compliance


def run_missingness_stress_test(
    pipeline_builder,
    X,
    y,
    classifier_cls,
    clf_kwargs: dict,
    feature_names: list,
    dropout_rates=None,
    seed: int = SEED,
):
    """
    Fits pipeline strictly on clean training folds and injects controlled MCAR missingness
    into validation folds' clean feature matrix prior to imputer/classifier steps,
    quantifying ROC-AUC, Accuracy, and Brier Score degradation.
    """
    if dropout_rates is None:
        dropout_rates = [0.0] + CONFIG["missingness_and_compliance"]["stress_test_dropout_rates"]
    elif 0.0 not in dropout_rates:
        dropout_rates = [0.0] + list(dropout_rates)

    skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=seed)
    rng = np.random.RandomState(seed)

    results = {}
    for rate in dropout_rates:
        oof_probs = np.zeros(len(y))
        for fold_idx, (tr_idx, va_idx) in enumerate(skf.split(X, y)):
            X_tr, y_tr = X.iloc[tr_idx], y[tr_idx]
            X_va = X.iloc[va_idx].copy()

            clf = classifier_cls(random_state=seed + fold_idx, **clf_kwargs)
            _, _, _, pipe = pipeline_builder(clf)
            pipe.fit(X_tr, y_tr)

            # Separate upstream cleaning step if present before injecting NaN
            if rate > 0.0:
                if "cleaner" in pipe.named_steps:
                    arr = pipe.named_steps["cleaner"].transform(X_va)
                    mask = rng.rand(*arr.shape) < rate
                    arr[mask] = np.nan
                    downstream = pipe[1:]
                    probs = downstream.predict_proba(arr)[:, 1]
                elif "encoder" in pipe.named_steps:
                    arr = pipe.named_steps["encoder"].transform(X_va)
                    mask = rng.rand(*arr.shape) < rate
                    arr[mask] = np.nan
                    downstream = pipe[1:]
                    probs = downstream.predict_proba(arr)[:, 1]
                elif "extractor" in pipe.named_steps:
                    arr = pipe.named_steps["extractor"].transform(X_va)
                    mask = rng.rand(*arr.shape) < rate
                    arr[mask] = np.nan
                    downstream = pipe[1:]
                    probs = downstream.predict_proba(arr)[:, 1]
                else:
                    arr = X_va.values.astype(float).copy()
                    mask = rng.rand(*arr.shape) < rate
                    arr[mask] = np.nan
                    probs = pipe.predict_proba(arr)[:, 1]
            else:
                probs = pipe.predict_proba(X_va)[:, 1]

            oof_probs[va_idx] = probs

        preds = (oof_probs >= 0.5).astype(int)
        results[f"dropout_{int(rate * 100)}pct"] = {
            "dropout_fraction": float(rate),
            "roc_auc": round(float(roc_auc_score(y, oof_probs)), 4),
            "accuracy": round(float(accuracy_score(y, preds)), 4),
            "brier_score": round(float(brier_score_loss(y, oof_probs)), 4),
        }

    # Test Compliance Gate behavior against synthetic malformed / high-missingness records
    compliant_case = check_data_compliance({
        "age": 58, "sys": 140, "dia": 88, "hr": 84, "spo2": 97,
        "creatinine": 1.8, "hba1c": 8.4, "fbg": 154, "lvef": 35
    })
    high_missing_case = check_data_compliance({"age": 58, "sys": 140})  # 7/9 core fields missing
    implausible_case = check_data_compliance({
        "age": 250, "sys": 140, "dia": 88, "hr": 84, "spo2": 97,
        "creatinine": 1.8, "hba1c": 8.4, "fbg": 154, "lvef": 35
    })

    return {
        "stress_curve": results,
        "compliance_gate_checks": {
            "complete_record_passed": compliant_case["compliant"],
            "high_missingness_blocked": not high_missing_case["compliant"],
            "implausible_vital_blocked": not implausible_case["compliant"],
        },
    }
