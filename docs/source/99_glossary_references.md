# Chapter 99: Glossary & References (`docs/source/99_glossary_references.md`, §7.3)

## 99.1 Glossary of Technical & Clinical Terms

- **Brier Score:** Mean squared error between predicted probabilities and binary outcomes (`0` = perfect, `0.25` = uninformative `0.5` predictor).
- **Calibration-in-the-Large:** Difference between mean predicted probability and observed event prevalence.
- **Compliance Gate:** Pre-inference validation layer combining Pandera schema checks, physiologic range checks, and unit-suspicion alerts (`Nazar 2026`).
- **Decision-Curve Analysis (DCA):** Evaluation of clinical Net Benefit across probability thresholds compared with treat-all and treat-none strategies.
- **Expected Calibration Error (ECE):** Weighted average absolute gap between binned mean predicted probability and empirical event frequency.
- **Kill-Switch / Safe Fallback:** Automated or manual suppression of ML probability outputs when integrity, compliance, or out-of-distribution checks fail.
- **Label Circularity:** Condition where predictor features (`sc`, `bu`, `sg`, `al` in CKD) directly encode the clinical definition of the target label.
- **Nested Cross-Validation:** Outer resampling folds estimate generalization error while inner folds perform hyperparameter tuning and calibration without test leakage.
- **One-SE Rule:** Pre-registered selection policy choosing the simplest model whose mean CV log-loss lies within one standard error of the best model.
- **Prior-Shift Adjustment:** Bayes log-odds shift correcting probability estimates when deployment population prevalence differs from training hospital prevalence.
- **Sparsity Index:** Minimum number of top features required to account for `80%` of cumulative `|SHAP|` attribution mass for a patient.
- **StratifiedGroupKFold:** Group-aware CV splitter preventing duplicate profiles or synthetic copies of the same source patient from straddling train and test folds.
- **TreeSHAP:** Exact polynomial-time Shapley attribution algorithm for tree ensembles satisfying local additivity (`sum(phi_i) + base = f(x)`).

## 99.2 Datasets (Verified Repository Provenance)

1. **Heart Failure Clinical Records (UCI #519):** Chicco & Jurman (2020), *BMC Medical Informatics and Decision Making*. Faisalabad Institute of Cardiology & Allied Hospital, Punjab, Pakistan (`n = 299`, `CC-BY-4.0`).
2. **Early Stage Diabetes Risk Prediction (UCI #529):** Sylhet Diabetes Hospital, Bangladesh (`n = 520`, `CC-BY-4.0`).
3. **Chronic Kidney Disease (UCI #336):** Apollo Hospitals, Tamil Nadu, India (`n = 400`, `CC-BY-4.0`).
4. **MIMIC-IV Clinical Database Demo & MIMIC-IV-ED Demo:** Open Data Commons Open Database License (`ODbL-1.0`). The `4,000`-row ED triage table used here is a synthetic/augmented expansion for pipeline & latency testing only.

## 99.3 Clinical Guidelines & Regulatory References (Opened Sources)

1. **KDIGO (2024):** *Clinical Practice Guideline for the Evaluation and Management of Chronic Kidney Disease.* DOI: `10.1016/j.kint.2023.10.018`.
2. **ADA (2024):** *Standards of Care in Diabetes — 2024.* DOI: `10.2337/dc24-S002`.
3. **WHO (2020):** *WHO Package of Essential Noncommunicable (PEN) Disease Interventions for Primary Health Care.* ISBN: `978-92-4-000922-6`.
4. **ESC (2021):** *ESC Guidelines for the Diagnosis and Treatment of Acute and Chronic Heart Failure.* DOI: `10.1093/eurheartj/ehab368`.
5. **EU AI Act (`2024/1689`)**, **US FDA CDS Guidance (`§520(o)(1)(E)`)**, **Pakistan DRAP (`Medical Devices Rules 2017`)** — cited for factual awareness (non-legal-advice).

## 99.4 Chapter 2 Literature Review Keys (`TODO-VERIFY` Full DOIs)

Per Operating Rule #1, exact author-year keys supplied in the project specification are listed without inventing missing journal details: `Chadaga 2024`, `Aiosa 2023`, `Gencer 2026`, `Schwarz 2025`, `Ortigossa 2024`, `Li 2025`, `Nazar 2026`, `Khan 2024`, `Alghamdi 2025`, `Qazi 2026` (all tracked under `OQ-001` in `docs/source/11_open_questions.md`).
