# Chapter 8: Validation, Robustness, Audit Results & Limitations (`docs/source/08_validation_and_limitations.md`, §7.3)

## 8.1 Missingness & Unit-Error Stress Testing (`P10`, `L3`, `L8`)

Missingness dropout (`MCAR 0%→50%` plus clinically realistic `Labs Missing / Vitals Present`) confirms calibrated degradation across all cohorts (`reports/tables/robustness_missingness.csv`):

| Cohort | MCAR 0% AUC | MCAR 50% AUC | `Labs Missing` AUC | `Labs Missing` ECE | Gate Block @ MCAR 50% |
| :--- | :---: | :---: | :---: | :---: | :---: |
| `heart_failure` (`n = 299`) | `0.7814` | `0.6652` | `0.5822` | `0.1368` | `46.25%` |
| `diabetes_early` (`n = 520`) | `0.9913` | `0.8392` | `0.9913` | `0.0465` | `46.25%` |
| `ckd` (`n = 400`) | `0.9997` | `0.9735` | `0.8676` | `0.2186` | `46.25%` |
| `ed_triage [SYNTHETIC]` (`4,000`) | `0.9083` | `0.7299` | `0.8215` | `0.0231` | `46.25%` |

Injected unit confusions (`mg/dL ↔ µmol/L` creatinine, `°C ↔ °F` temperature, double-converted `209.5°F`) were caught **`6 / 6`** (`100%`) across the compliance gate and `detect_unit_suspicion()` (`reports/tables/robustness_unit_errors.csv`).

![Missingness Stress Curves (MCAR 0-50% & Labs Missing / Vitals Present); datasets=heart_failure, diabetes_early, ckd, ed_triage [SYNTHETIC]; model=deployable GBDT; P10 stress evaluation](../../reports/figures/p10_missingness_stress.png)

## 8.2 Prior-Shift Recalibration Stress Test (Diabetes, `§3.2a`)

Because Sylhet Diabetes carries `61.54%` hospital-sample prevalence, Bayes log-odds adjustment (`logit(p_adj) = logit(p) + logit(π_target) - logit(π_train)`) markedly reduces calibration-in-the-large error at primary-care prevalences (`reports/tables/robustness_prior_shift.csv`):

| Target Prevalence | Strategy | Mean Predicted | Abs Cal Error | Brier | Log-Loss |
| :---: | :--- | :---: | :---: | :---: | :---: |
| `5%` | Unadjusted (`61.54%`) | `23.87%` | `0.1887` | `0.1013` | `0.3640` |
| `5%` | Prior-Shift Adjusted | `6.00%` | **`0.0100`** | **`0.0276`** | **`0.0964`** |
| `10%` | Unadjusted (`61.54%`) | `27.25%` | `0.1725` | `0.0994` | `0.3561` |
| `10%` | Prior-Shift Adjusted | `11.16%` | **`0.0116`** | **`0.0429`** | **`0.1468`** |
| `25%` | Unadjusted (`61.54%`) | `37.38%` | `0.1238` | `0.0938` | `0.3324` |
| `25%` | Prior-Shift Adjusted | `26.11%` | **`0.0111`** | **`0.0671`** | **`0.2331`** |

![Diabetes Prior-Shift Calibration Curve; dataset=diabetes_early (n=520, Sylhet); model=deployable GBDT; P10 reweighted target prevalences 5%/10%/25%; non-SYNTHETIC](../../reports/figures/p10_prior_shift_calibration.png)

## 8.3 Fairness Power Guards, SMOTE Cost & Learning Curves

- **Subgroup Bias Caution (`P6`):** Small slices such as Heart Failure `age < 45` (`n = 18`, `1` mortality event) are explicitly reported as **`INSUFFICIENT_EVIDENCE`** rather than asserting demographic fairness. ED Triage lacks `age`/`sex` columns in `triage.csv` (`NOT AVAILABLE / TODO-VERIFY`).
- **Governance Proxies & Audit Checklist (`P9`):** `verify_artifacts()` reports legacy `ER Proxy = 0.9659 | SR Proxy = 1.0`. Adapted Schwarz (2025) 3-family checklist scored `9 Addressed / 1 Partial / 1 Not addressed` (`reports/metrics/p9_governance_audit.json`); verbatim 30-item author questionnaire remains `TODO-VERIFY`.

![SMOTE vs Borderline-SMOTE Calibration Cost; datasets=heart_failure, diabetes_early, ed_triage [SYNTHETIC]; model=lr_l1 & lgbm; P6 train-fold-only ablation](../../reports/figures/p6_smote_calibration_cost.png)

![Nested-CV Learning Curves; datasets=heart_failure, diabetes_early, ckd, ed_triage [SYNTHETIC]; model=deployable GBDT; P6 sample-size sensitivity](../../reports/figures/p6_learning_curves.png)

## 8.4 Structured Limitations Summary

1. **Single-centre Pakistani data:** Only `heart_failure` (`n = 299`, Faisalabad 2015) originates in Pakistan; external validation (`HAAZIQ`/local BHU) is absent.
2. **Hospital-sample bias (`diabetes_early`):** `61.5%` positive questionnaire sample with `269` duplicate feature profiles requires `StratifiedGroupKFold` and prior-shift adjustment.
3. **Regional non-Pakistani benchmarks:** `diabetes_early` (Bangladesh) and `ckd` (India) represent regional South-Asian proxies, not local Pakistani cohorts.
4. **CKD expert-label circularity:** Expert label lacks sex-adjusted CKD-EPI eGFR ground truth; near-perfect AUC reflects definitional renal markers.
5. **Synthetic ED expansion:** `4,000` ED rows expanded from `222` US MIMIC-IV-ED stays (`[SYNTHETIC]`) lack `edstays.csv` disposition labels.
6. **No prospective clinical trial or usability study:** All results are retrospective offline benchmarks; clinician override and automation-bias metrics await pilot evaluation.
7. **Unverified external tooling & reviews:** `docker`/`libreoffice`/`pandoc` absent on build host; official HL7 R4 JSON schema validation and native Urdu wording review remain `TODO-VERIFY`.
