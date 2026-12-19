# AI Care Labels — Per-Module Plain-Language Fact Sheets (Schwarz 2025)

> **Mandatory Disclaimer (§9):** Research prototype for educational and decision-support research purposes. Not a medical device. Not validated for clinical use. It does not diagnose, treat, or replace clinical judgement. Predictions come from models trained on small, non-Pakistani-primary-care datasets (see each module's training population) and may be inaccurate for your patient. Explanations show how the model reached a score, not why the patient is ill.

> Auto-generated from verified P5/P6/P7 metrics JSONs (`Rule #1`: zero hand-typed performance figures).

## Care Label: `heart_failure` (v1.1.1 | Updated `2026-12-08`)

| Care Label Field | Verified Disclosure |
| :--- | :--- |
| **What it does** | Estimates short-term heart failure decompensation risk from 11 bedside clinical variables and lab values. |
| **Who it was trained on** | 299 patients — Faisalabad Institute of Cardiology & Allied Hospital, Punjab, Pakistan (2015; UCI #519). |
| **Performance (plain words)** | In cross-validation, the 1-SE selected rf model ranks higher-risk cases above lower-risk cases 79.7% of the time (95% uncertainty 73.6%–84.7%), with mean calibration error 0.0794; single-patient explanation + narrative runs in 5.7672 ms on CPU (budget 50 ms). |
| **When NOT to use it** | Do NOT use as sole prognosis verdict or under missing/corrupted creatinine & LVEF labs; underpowered below age 45. |
| **Oversight & Compute** | Offline CPU-only laptop; clinician reviews risk, top drivers, and guideline cards marked 'pending clinician review'. |

## Care Label: `diabetes_early` (v1.1.1 | Updated `2026-12-08`)

| Care Label Field | Verified Disclosure |
| :--- | :--- |
| **What it does** | Screens early-stage Type 2 diabetes symptom patterns from 16 clinical questionnaire responses and age/sex. |
| **Who it was trained on** | 520 patients — Sylhet Diabetes Hospital outpatient survey, Bangladesh (regional South-Asian proxy, not Pakistani). |
| **Performance (plain words)** | In cross-validation, the 1-SE selected catboost model ranks higher-risk cases above lower-risk cases 97.1% of the time (95% uncertainty 95.9%–98.2%), with mean calibration error 0.0596; single-patient explanation + narrative runs in 12.1152 ms on CPU (budget 50 ms). |
| **When NOT to use it** | Do NOT use without confirmatory lab FPG/HbA1c; hospital prevalence differs from general BHU screening without prior-shift slider. |
| **Oversight & Compute** | Offline CPU-only laptop; clinician reviews risk, top drivers, and guideline cards marked 'pending clinician review'. |

## Care Label: `ckd` (v1.1.1 | Updated `2026-12-08`)

| Care Label Field | Verified Disclosure |
| :--- | :--- |
| **What it does** | Flags chronic kidney disease indicators from 24 routine blood, urine dipstick, and blood pressure measurements. |
| **Who it was trained on** | 400 patients — Apollo Hospitals, Tamil Nadu, India (regional South-Asian benchmark; UCI #336). |
| **Performance (plain words)** | In cross-validation, the 1-SE selected lr_l1 model ranks higher-risk cases above lower-risk cases 100.0% of the time (95% uncertainty 100.0%–100.0%), with mean calibration error 0.0036; single-patient explanation + narrative runs in 19.8208 ms on CPU (budget 50 ms). |
| **When NOT to use it** | Do NOT infer CKD-EPI eGFR where sex is unrecorded; confirm >3-month chronicity clinically rather than relying on cross-sectional separability. |
| **Oversight & Compute** | Offline CPU-only laptop; clinician reviews risk, top drivers, and guideline cards marked 'pending clinician review'. |

## Care Label: `ed_triage` [SYNTHETIC] (v1.1.1 | Updated `2026-12-08`)

| Care Label Field | Verified Disclosure |
| :--- | :--- |
| **What it does** | SYNTHETIC demo pipeline classifying ESI Level 1–2 acute vital-sign instability for load & UI testing only. |
| **Who it was trained on** | 3827 patients — SYNTHETIC/AUGMENTED 4,000-row expansion over 222 MIMIC-IV-ED US demo stays — never quote as clinical performance claims. |
| **Performance (plain words)** | In cross-validation, the 1-SE selected xgb model ranks higher-risk cases above lower-risk cases 89.1% of the time (95% uncertainty 89.1%–91.0%), with mean calibration error 0.0581; single-patient explanation + narrative runs in 11.9562 ms on CPU (budget 50 ms). |
| **When NOT to use it** | SYNTHETIC / AUGMENTED COHORT — NEVER use for clinical performance claims or live emergency diversion. |
| **Oversight & Compute** | Offline CPU-only laptop; clinician reviews risk, top drivers, and guideline cards marked 'pending clinician review'. |
