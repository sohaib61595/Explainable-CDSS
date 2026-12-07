# Scoped Formal Surrogate Rule Tree Verification (`L6`: Khan 2024)

> **Scope Clarification (`L6`):** Rather than constructing full Coloured Petri Nets over continuous state spaces, this system distils a shallow, bounded `DecisionTreeClassifier(max_depth=3, min_samples_leaf=10)` per task strictly on training-fold covariates (in clinically meaningful pre-scaled units) to approximate the winning tree ensemble (`LightGBM`, `XGBoost`, or `CatBoost`), then automatically verifies three formal properties on out-of-sample / domain-probe vectors (`src/models/surrogate_rules.py`, `reports/metrics/surrogate_verification.json`).

---

## 1. Automated Verification Summary

| Pathology | Rule Count (`max_depth`) | Completeness Coverage | Unmatched Probe Points | Pairwise Rule Conflicts | Multi-Leaf Hits | Out-of-Sample Fidelity (Acc / F1 / $\kappa$) | Status |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Chronic Kidney Disease** | 6 (depth 3) | **1.0000** | 0 | **0** | 0 | **0.9625** / 0.9697 / 0.9205 | **VERIFIED** |
| **Early-Stage Diabetes** | 8 (depth 3) | **1.0000** | 0 | **0** | 0 | **0.9615** / 0.9677 / 0.9201 | **VERIFIED** |
| **Pakistan Heart Failure** | 6 (depth 3) | **1.0000** | 0 | **0** | 0 | **0.9833** / 0.9565 / 0.9462 | **VERIFIED** |
| **ED Triage Acuity** | 8 (depth 3) | **1.0000** | 0 | **0** | 0 | **0.8198** / 0.8198 / 0.6419 | **VERIFIED** |

---

## 2. Extracted Clinically Readable Rule Sets (From Executed Code)

### Chronic Kidney Disease (LightGBM Surrogate)
- `IF hemo <= 13.0500 AND pcv <= 40.5000 AND sc <= 1.1500 THEN RiskClass=1 (p=0.875)`
- `IF hemo <= 13.0500 AND pcv <= 40.5000 AND sc > 1.1500 THEN RiskClass=1 (p=1.000)`
- `IF hemo <= 13.0500 AND pcv > 40.5000 THEN RiskClass=0 (p=0.500)`
- `IF hemo > 13.0500 AND sg <= 1.0175 THEN RiskClass=1 (p=1.000)`
- `IF hemo > 13.0500 AND sg > 1.0175 AND sc <= 1.1500 THEN RiskClass=0 (p=0.000)`
- `IF hemo > 13.0500 AND sg > 1.0175 AND sc > 1.1500 THEN RiskClass=0 (p=0.088)`

### Pakistan Heart Failure (CatBoost Surrogate)
- `IF serum_creatinine <= 1.8150 AND ejection_fraction <= 22.5000 THEN RiskClass=1 (p=0.909)`
- `IF serum_creatinine <= 1.8150 AND ejection_fraction > 22.5000 AND serum_creatinine <= 1.6500 THEN RiskClass=0 (p=0.017)`
- `IF serum_creatinine <= 1.8150 AND ejection_fraction > 22.5000 AND serum_creatinine > 1.6500 THEN RiskClass=0 (p=0.400)`
- `IF serum_creatinine > 1.8150 AND serum_sodium <= 135.5000 AND creatinine_phosphokinase <= 164.0000 THEN RiskClass=1 (p=0.900)`
- `IF serum_creatinine > 1.8150 AND serum_sodium <= 135.5000 AND creatinine_phosphokinase > 164.0000 THEN RiskClass=1 (p=1.000)`
- `IF serum_creatinine > 1.8150 AND serum_sodium > 135.5000 THEN RiskClass=1 (p=0.545)`

### Early-Stage Diabetes (XGBoost Surrogate)
- `IF polyuria <= 0.5000 AND gender <= 0.5000 AND alopecia <= 0.5000 THEN RiskClass=1 (p=0.925)`
- `IF polyuria <= 0.5000 AND gender <= 0.5000 AND alopecia > 0.5000 THEN RiskClass=0 (p=0.167)`
- `IF polyuria <= 0.5000 AND gender > 0.5000 AND polydipsia <= 0.5000 THEN RiskClass=0 (p=0.059)`
- `IF polyuria <= 0.5000 AND gender > 0.5000 AND polydipsia > 0.5000 THEN RiskClass=1 (p=0.696)`
- `IF polyuria > 0.5000 AND age <= 66.5000 AND polydipsia <= 0.5000 THEN RiskClass=1 (p=0.872)`
- `IF polyuria > 0.5000 AND age <= 66.5000 AND polydipsia > 0.5000 THEN RiskClass=1 (p=1.000)`
- `IF polyuria > 0.5000 AND age > 66.5000 AND age <= 69.5000 THEN RiskClass=1 (p=0.727)`
- `IF polyuria > 0.5000 AND age > 66.5000 AND age > 69.5000 THEN RiskClass=0 (p=0.455)`

### Emergency Department Triage Acuity (LightGBM Surrogate)
- `IF heartrate <= 86.5000 AND dbp <= 56.5000 AND pain_score <= 2.5000 THEN RiskClass=1 (p=0.604)`
- `IF heartrate <= 86.5000 AND dbp <= 56.5000 AND pain_score > 2.5000 THEN RiskClass=1 (p=0.954)`
- `IF heartrate <= 86.5000 AND dbp > 56.5000 AND cc_chest_pain <= 0.5000 THEN RiskClass=0 (p=0.201)`
- `IF heartrate <= 86.5000 AND dbp > 56.5000 AND cc_chest_pain > 0.5000 THEN RiskClass=1 (p=0.861)`
- `IF heartrate > 86.5000 AND pain_score <= 4.5000 AND cc_abd_pain <= 0.5000 THEN RiskClass=1 (p=0.922)`
- `IF heartrate > 86.5000 AND pain_score <= 4.5000 AND cc_abd_pain > 0.5000 THEN RiskClass=1 (p=0.509)`
- `IF heartrate > 86.5000 AND pain_score > 4.5000 AND o2sat <= 94.5000 THEN RiskClass=1 (p=0.966)`
- `IF heartrate > 86.5000 AND pain_score > 4.5000 AND o2sat > 94.5000 THEN RiskClass=0 (p=0.346)`
