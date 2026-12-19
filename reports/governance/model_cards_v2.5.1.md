# Generated Per-Module Model Cards (Auto-Rendered From Metrics JSONs)

> **Mandatory Disclaimer (§9):** Research prototype for educational and decision-support research purposes. Not a medical device. Not validated for clinical use. It does not diagnose, treat, or replace clinical judgement. Predictions come from models trained on small, non-Pakistani-primary-care datasets (see each module's training population) and may be inaccurate for your patient. Explanations show how the model reached a score, not why the patient is ill.

## Heart Failure Clinical Records (Faisalabad, Pakistan) (`heart_failure`)
- **Version:** `1.1.1` | **Synthetic Cohort:** `False`
- **Intended Use:** Offline CPU-only clinician screening & interpretable risk triage decision support; requires physician verification.
- **Out of Scope:** Autonomous medical diagnosis without bedside clinician examination; Medication prescribing, dosage titration, or emergency bypass decisions; Unsupervised community deployment prior to prospective Pakistani external validation
- **Data (`n=299`):** Faisalabad Institute of Cardiology & Allied Hospital, Punjab, Pakistan (2015; UCI #519). (`sha256=335c390332bfe671...`)
- **Metrics (1-SE Winner `rf`):** Log-Loss `0.5043` (±0.0103), ROC-AUC `0.7973` `95% CI [0.7356, 0.8473]`, AUPRC `0.6612`, `F2=0.7596` @ `0.27`.
- **Calibration & DCA:** Brier `0.1639`, ECE `0.0794`, DCA beneficial range `[0.2, 0.5]`.
- **Explainability & Latency:** TreeSHAP err `4.44e-16`, Concordance `100.0%` (`flagged=[]`), Surrogate AUROC `0.9007`, `p95` CPU latency `5.7672 ms`.
- **Subgroups Tested:** sex_female=SUFFICIENT_POWER_FOR_REPORT, sex_male=SUFFICIENT_POWER_FOR_REPORT, age_lt_45=INSUFFICIENT_EVIDENCE, age_45_64=SUFFICIENT_POWER_FOR_REPORT, age_ge_65=SUFFICIENT_POWER_FOR_REPORT
- **Limitations & Ethics:** Small cohort (N=299, 96 events); leakage variable 'time' excluded; HF age < 45 (n=18) underpowered (INSUFFICIENT_EVIDENCE). | Regional non-Pakistani datasets (Bangladesh/India/US) must not be conflated with domestic validation. Patient view hides numeric biomarkers/SHAP internals; zero direct PII logged.

## Early-Stage Diabetes Screening (Sylhet, Bangladesh) (`diabetes_early`)
- **Version:** `1.1.1` | **Synthetic Cohort:** `False`
- **Intended Use:** Offline CPU-only clinician screening & interpretable risk triage decision support; requires physician verification.
- **Out of Scope:** Autonomous medical diagnosis without bedside clinician examination; Medication prescribing, dosage titration, or emergency bypass decisions; Unsupervised community deployment prior to prospective Pakistani external validation
- **Data (`n=520`):** Sylhet Diabetes Hospital outpatient survey, Bangladesh (regional South-Asian proxy, not Pakistani). (`sha256=cbc2011de394ce74...`)
- **Metrics (1-SE Winner `catboost`):** Log-Loss `0.2214` (±0.0169), ROC-AUC `0.9708` `95% CI [0.959, 0.9823]`, AUPRC `0.9841`, `F2=0.9544` @ `0.25`.
- **Calibration & DCA:** Brier `0.064`, ECE `0.0596`, DCA beneficial range `[0.2, 0.5]`.
- **Explainability & Latency:** TreeSHAP err `1.52e-07`, Concordance `66.67%` (`flagged=['age']`), Surrogate AUROC `0.9923`, `p95` CPU latency `12.1152 ms`.
- **Subgroups Tested:** sex_female=SUFFICIENT_POWER_FOR_REPORT, sex_male=SUFFICIENT_POWER_FOR_REPORT, age_lt_45=SUFFICIENT_POWER_FOR_REPORT, age_45_64=SUFFICIENT_POWER_FOR_REPORT, age_ge_65=SUFFICIENT_POWER_FOR_REPORT
- **Limitations & Ethics:** High hospital prevalence (61.54%) requires community prior-shift slider; 269 exact duplicate profiles; observed negative age-SHAP flagged REVIEW_NEEDED. | Regional non-Pakistani datasets (Bangladesh/India/US) must not be conflated with domestic validation. Patient view hides numeric biomarkers/SHAP internals; zero direct PII logged.

## Chronic Kidney Disease Progression (Apollo Hospitals, India) (`ckd`)
- **Version:** `1.1.1` | **Synthetic Cohort:** `False`
- **Intended Use:** Offline CPU-only clinician screening & interpretable risk triage decision support; requires physician verification.
- **Out of Scope:** Autonomous medical diagnosis without bedside clinician examination; Medication prescribing, dosage titration, or emergency bypass decisions; Unsupervised community deployment prior to prospective Pakistani external validation
- **Data (`n=400`):** Apollo Hospitals, Tamil Nadu, India (regional South-Asian benchmark; UCI #336). (`sha256=cd558eff8dc13265...`)
- **Metrics (1-SE Winner `lr_l1`):** Log-Loss `0.0058` (±0.0023), ROC-AUC `1.0` `95% CI [1.0, 1.0]`, AUPRC `1.0`, `F2=1.0` @ `0.13`.
- **Calibration & DCA:** Brier `0.001`, ECE `0.0036`, DCA beneficial range `[0.2, 0.5]`.
- **Explainability & Latency:** TreeSHAP err `3.33e-16`, Concordance `100.0%` (`flagged=[]`), Surrogate AUROC `0.998`, `p95` CPU latency `19.8208 ms`.
- **Subgroups Tested:** sex_unavailable=INSUFFICIENT_EVIDENCE, age_lt_45=SUFFICIENT_POWER_FOR_REPORT, age_45_64=SUFFICIENT_POWER_FOR_REPORT, age_ge_65=SUFFICIENT_POWER_FOR_REPORT
- **Limitations & Ethics:** Nearly separable cohort (ROC-AUC ~1.0 -> Too-Good-to-Be-True audit flagged); missing biological sex column (CKD-EPI eGFR omitted). | Regional non-Pakistani datasets (Bangladesh/India/US) must not be conflated with domestic validation. Patient view hides numeric biomarkers/SHAP internals; zero direct PII logged.

## ED Triage Critical Acuity ESI<=2 [SYNTHETIC] (`ed_triage`)
- **Version:** `1.1.1` | **Synthetic Cohort:** `True`
- **Intended Use:** SYNTHETIC pipeline verification, UI responsiveness, and batch load testing only — NOT for clinical performance claims.
- **Out of Scope:** Autonomous medical diagnosis without bedside clinician examination; Medication prescribing, dosage titration, or emergency bypass decisions; Unsupervised community deployment prior to prospective Pakistani external validation
- **Data (`n=3827`):** SYNTHETIC/AUGMENTED 4,000-row expansion over 222 MIMIC-IV-ED US demo stays — never quote as clinical performance claims. (`sha256=da358b6e12d06d0a...`)
- **Metrics (1-SE Winner `xgb`):** Log-Loss `0.4233` (±0.0087), ROC-AUC `0.8913` `95% CI [0.8915, 0.9097]`, AUPRC `0.9235`, `F2=0.8949` @ `0.23`.
- **Calibration & DCA:** Brier `0.1293`, ECE `0.0581`, DCA beneficial range `[0.2, 0.5]`.
- **Explainability & Latency:** TreeSHAP err `5.55e-16`, Concordance `66.67%` (`flagged=['pain_score']`), Surrogate AUROC `0.9054`, `p95` CPU latency `11.9562 ms`.
- **Subgroups Tested:** sex_unavailable=INSUFFICIENT_EVIDENCE, age_unavailable=INSUFFICIENT_EVIDENCE
- **Limitations & Ethics:** Synthetic/augmented data; lacks sex/age demographics; edstays disposition missing; co-missing vital indicators drive ESI-1/2 priority. | Regional non-Pakistani datasets (Bangladesh/India/US) must not be conflated with domestic validation. Patient view hides numeric biomarkers/SHAP internals; zero direct PII logged.
