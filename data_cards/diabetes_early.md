# Data Card: `diabetes_early` — Early-Stage Diabetes Risk Prediction (UCI #529)

> [!IMPORTANT]
> **GEOGRAPHIC PROVENANCE CAVEAT (§3):** This dataset was collected via symptom questionnaires at **Sylhet Diabetes Hospital, Bangladesh** — **NOT inside Pakistan**. Applicability to Pakistani primary care is framed strictly as **regional / South-Asian relevance**, pending prospective Pakistani validation (e.g., HAAZIQ).

---

## 1. Raw File Provenance & Integrity
- **Canonical Raw Path (Immutable):** `data/raw/diabetes_early/early_stage_diabetes.csv` (mirrored from `datasets/early_stage_diabetes.csv`, both gitignored)
- **File Size:** `34,683 bytes`
- **SHA-256:** `cbc2011de394ce74e33711b23174d4918dcb4e514829f68638fb3e2bf3bc55c0`
- **Dimensions:** `520 rows × 17 columns` (`0` missing cells)
- **Target Distribution (`target`):** `320` Positive (`61.54%`) / `200` Negative (`38.46%`)
- **Sex Distribution (`gender`):** `328` Male (`44.82%` Positive) / `192` Female (**`90.10%` Positive**)

---

## 2. Schema Reconciliation (§3.2 Expected vs Actual CSV)
| Public UCI Documentation Name | Actual Raw CSV Column | Reconciliation |
| :--- | :--- | :--- |
| `Age`, `Gender`, `sudden weight loss`, ..., `class` | Pre-normalized `snake_case`: `age`, `gender`, `sudden_weight_loss`, ..., `target` | Binary `Yes`/`No` and `Male`/`Female` encoded via train-fold `DiabetesFeatureEncoder`. Target normalized cleanly to `target`. |

---

## 3. Known Traps, Duplicate GroupKFold & Prior-Shift Recalibration (`reports/metrics/section3_ablations.json`)
1. **Trap (a) — Hospital Sample Prevalence Enrichment (`61.54%` Positive):**
   - Training prevalence (`0.6154`) far exceeds community primary-care screening prevalence (`~10%–15%`). Unadjusted probabilities overestimate absolute disease risk in general BHU screening.
   - **Mitigation Implemented:** Log-odds Bayes **Prior-Shift Recalibration (`adjust_probability_prior_shift`)** exposed interactively in React UI (`PatientIntake.jsx` Section 4 slider + `/api/predict` `expectedDiabetesPrevalence` parameter) with an explicit calibration warning.
2. **Trap (b) — Subjective Self-Reported Symptom Questionnaire:** All non-age predictors are binary self-reported symptoms rather than confirmatory glucose/HbA1c assays; UI cards display non-prescriptive ADA 2024 diagnostic confirmation prompts.
3. **Trap (c) — Exact Duplicate Symptom Profiles (`269 / 520` rows duplicated; `251` unique vectors):**
   - Standard ungrouped 5×3 CV (`XGBoost`) gets **ROC-AUC `0.9925`** (`[0.9866–0.9969]`) because identical rows straddle train and test splits (`Too-Good-to-Be-True` audit §6 P4.5 triggered!).
   - **`GroupKFold` grouped by SHA-256 profile hash (zero train/test straddling):** ROC-AUC drops realistically to **`0.9528`** (Brier `0.0806`, Acc `0.9000`, Sens `0.9000`).
   - **Deduplicated 5×3 CV (`251` unique profiles):** ROC-AUC **`0.9568`** (`[0.9307–0.9777]`, Brier `0.0744`, Acc `0.9084`).
   - *Logged Decision (`D-009`):* Keep all 520 raw rows untouched as immutable source and default benchmark compatibility while reporting `GroupKFold` & deduplicated evaluations explicitly alongside ungrouped metrics.
4. **Gender Sampling Skew Fairness Flag (§3.2):**
   - In this hospital sample, **`90.10%` of female respondents** vs **`44.82%` of male respondents** were positive, causing `gender` to account for **`11.73%` (`0.6155` mean |SHAP|)** of global XGBoost attribution magnitude (`flagged_excessive_reliance = True`). Clinicians must **not** over-interpret sex biologically during community screening.

---

## 4. Clinical Expectations Audit (`§6 P7.6`)
- ↑ `polyuria` ⇒ ↑ risk (**Observed Spearman $\rho = +0.8485$ — PASS**)
- ↑ `polydipsia` ⇒ ↑ risk (**Observed Spearman $\rho = +0.8580$ — PASS**)
- ↑ `age` ⇒ ↑ risk (**Observed Spearman $\rho = -0.5061$ — `REVIEW_NEEDED`**: reflects Sylhet clinic sampling/gender confounding rather than epidemiological age effect).
