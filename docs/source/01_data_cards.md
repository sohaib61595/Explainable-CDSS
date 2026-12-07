# Clinical Dataset Cards, Missingness & Correlation Audits (Phase 1, L2, L3)

> **Notice:** All statistics in this document come directly from executed workspace profiling and audit scripts (`reports/metrics/dataset_profiles.json`, `missingness_audit.json`, `correlation_audit.json`). Zero fabricated numbers. Raw datasets (`datasets/*.csv`) are excluded via `.gitignore` (§6 P10 Privacy by Design).

---

## 1. Chronic Kidney Disease Dataset (`chronic_kidney_disease.csv`)

- **Domain:** Renal function, diabetic nephropathy, and secondary hypertension (`N18.9` reference).
- **Shape:** 400 clinical rows × 25 columns (24 raw predictors + 1 target).
- **Target Distribution:** `ckd`: 250 cases (62.5%) | `notckd`: 150 cases (37.5%).
- **Data Quality Reconciliation:**
  - String whitespace/tab artifacts (`\t`, `?`, `\tyes`, `ckd\t`) sanitized statelessly by `CKDFeatureCleaner`.
- **Missingness Audit (`L3`: Li 2025; Nazar 2026):**
  - Columns exceeding the **25% high-missingness threshold** (filtered strictly inside training folds via `MissingnessThresholdFilter`):
    - `rbc`: 152 missing (**38.00%**), missingness-target correlation $r = +0.5107$
    - `rbcc`: 131 missing (**32.75%**), missingness-target correlation $r = +0.4635$
    - `wbcc`: 106 missing (**26.50%**), missingness-target correlation $r = +0.3832$
  - Retained biomarkers with informative moderate missingness (captured via leak-free `MissingIndicator` features): `pot` (22.00%, $r=+0.3490$), `sod` (21.75%, $r=+0.3458$), `pcv` (17.75%, $r=+0.3058$), `pc` (16.25%, $r=+0.2152$), `hemo` (13.00%), `sg` (11.75%), `al` (11.50%), `bgr` (11.00%), `sc` (4.25%).
- **Collinearity / Correlated Feature Audit (`L2`: Ortigossa 2024; Chadaga 2024):**
  - 10 feature pairs with $|\rho_{\text{Spearman}}| \ge 0.65$: top pairs `hemo`–`pcv` ($\rho = 0.8678$), `hemo`–`rbcc` ($\rho = 0.7769$), `pcv`–`rbcc` ($\rho = 0.7642$), `sc`–`hemo` ($\rho = -0.7265$), `bu`–`sc` ($\rho = 0.7030$). Because predictors exhibit strong biological collinearity, deterministic `tree_path_dependent` **TreeSHAP** is favored over permutation SHAP (which violates independence).

---

## 2. Early-Stage Diabetes Risk Dataset (`early_stage_diabetes.csv`)

- **Domain:** Symptomatic early screening for Type 2 Diabetes Mellitus (`E11.9` reference).
- **Shape:** 520 patients × 17 columns (16 clinical symptom/demographic features + 1 target).
- **Target Distribution:** `Positive`: 320 cases (61.54%) | `Negative`: 200 cases (38.46%).
- **Missingness Audit:** 0 missing cells (`0.0%` missingness across all 16 predictors).
- **Correlated Feature Audit:** 0 feature pairs exceed $|\rho_{\text{Spearman}}| \ge 0.65$.
- **Demographic Split (`L8`):** Male: 328 (63.08%), Female: 192 (36.92%); Age mean 48.03 ± 12.15 yrs.

---

## 3. Pakistan Heart Failure Clinical Cohort (`pakistan_heart_failure.csv`)

- **Domain:** Acute decompensation and inpatient mortality in regional South Asian heart failure care (Faisalabad cohort; `I50.9` reference).
- **Shape:** 299 patients × 13 raw columns; **11 features used** (the follow-up period column `time` is deliberately excluded prior to CV splitting to prevent target/temporal leakage!).
- **Target Distribution:** `1` (Event / Mortality): 96 cases (32.11%) | `0` (Survived): 203 cases (67.89%).
- **Missingness & Correlation Audits:** 0 missing cells; 0 collinear pairs above $|\rho| \ge 0.65$.
- **Clinical Baseline Summary:** Age 60.83 ± 11.89 yrs; LVEF 38.08 ± 11.83%; Serum Creatinine 1.39 ± 1.03 mg/dL; Serum Sodium 136.63 ± 4.41 mEq/L; Male: 194 (64.88%), Female: 105 (35.12%).

---

## 4. Emergency Department Triage Acuity Dataset (`triage.csv`)

- **Domain:** MIMIC-IV ED vital-sign & chief-complaint Emergency Severity Index triage (`R57.9` reference).
- **Shape:** 4,000 raw headerless rows; **3,827 rows** with valid ESI acuity label (173 missing-target rows excluded). Identifier columns (`subject_id`, `stay_id`) are strictly excluded from predictors.
- **Target Definition:** High Acuity (`ESI <= 2`, Emergent/Resuscitation): 2,135 (55.79%) vs Lower Acuity (`ESI 3–5`): 1,692 (44.21%).
- **Missingness Audit (`L3`):** Informative clinical missingness present in vitals (e.g., `pain_score`: 9.25% null, $r_{\text{miss},y}=+0.1644$; `temperature`: 8.02%, $r=+0.1118$; `o2sat`: 5.62%, $r=+0.1624$; `sbp`/`dbp`/`heartrate`: 6.04%). Retained with leak-free `MissingIndicator` features fitted inside training folds.
- **Correlated Feature Audit (`L2`):** 1 pair $|\rho| \ge 0.65$: `sbp`–`dbp` ($\rho = 0.8663$).


---

## Geographic Provenance Caveat, Raw SHA-256 Integrity & Individual Data Cards (§3)

> [!CAUTION]
> **GEOGRAPHIC PROVENANCE CAVEAT (§3):** **Only the Heart Failure cohort (`Faisalabad Institute of Cardiology & Allied Hospital, Punjab, Pakistan; Chicco & Jurman 2020`) contains locally collected Pakistani data.** Early Diabetes is from **Sylhet Diabetes Hospital, Bangladesh**; Chronic Kidney Disease is from **Apollo Hospitals, Tamil Nadu, India**; and ED Triage is from **MIMIC-IV ED (USA)**. Overall applicability to Pakistani primary care must be framed strictly as **regional / South-Asian relevance** pending local prospective validation (e.g., HAAZIQ).

| Dataset Key | Raw Path (Immutable) | Size (bytes) | Verified SHA-256 Digest | Dedicated Data Card |
| :--- | :--- | :---: | :--- | :--- |
| `heart_failure` | `data/raw/heart_failure/pakistan_heart_failure.csv` | 13,788 | `335c390332bfe6714816da530aa08718cac8be4e1444f3988864fe67c9a3a3c6` | [`data_cards/heart_failure.md`](../../data_cards/heart_failure.md) |
| `diabetes_early` | `data/raw/diabetes_early/early_stage_diabetes.csv` | 34,683 | `cbc2011de394ce74e33711b23174d4918dcb4e514829f68638fb3e2bf3bc55c0` | [`data_cards/diabetes_early.md`](../../data_cards/diabetes_early.md) |
| `ckd` | `data/raw/ckd/chronic_kidney_disease.csv` | 48,697 | `cd558eff8dc13265517706e71500810a9839a5bc99c4a3be780eb879b4a2e232` | [`data_cards/ckd.md`](../../data_cards/ckd.md) |
| `triage_acuity` (`ed_triage`) | `data/raw/triage_acuity/triage.csv` | 290,164 | `da358b6e12d06d0a96c2d806bacc616d0013648e47d9dd171d8b26f02eecce9c` | [`data_cards/ed_triage.md`](../../data_cards/ed_triage.md) & [`triage_acuity.md`](../../data_cards/triage_acuity.md) |
| `mimic_demo` (`100` pts ODbL) | `data/raw/mimic_demo/*.csv` *(awaiting files)* | — | `TODO-VERIFY` *(non-redistributable ODbL)* | [`data_cards/mimic_demo.md`](../../data_cards/mimic_demo.md) |

*(Note: Schema reconciliations vs §3 public docs — e.g. `target` column instead of `DEATH_EVENT`/`class`, `wbcc`/`rbcc` instead of `wc`/`rc`, CKD missing `sex` column forbidding dataset-level eGFR calculation — are logged inside each dedicated `data_cards/<key>.md` and `reports/metrics/ckd_cleaning_log.json`.)*
