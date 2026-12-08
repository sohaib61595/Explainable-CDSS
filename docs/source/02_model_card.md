# Model Card & AI Care Label (L1, L2, L4, L8, L11)

**System Version:** Interpretable-CDSS v2.5-RESEARCH  
**Validation Protocol:** Repeated Stratified K-Fold CV ($5 \times 3 = 15$ independent folds) + 1,000 Bootstrap Resamples (95% CI)  
**Hardware Constraint:** 100% CPU-Only Commodity Execution (Seed = 42, Zero Cloud APIs, Zero GPUs)  
**Regulatory Status:** Research Prototype Only — Not a Certified Medical Device (§9)

---

## 1. AI Model Care Label (`L8`: Schwarz 2025)

| Care Label Field | Verified Specification |
| :--- | :--- |
| **Intended Setting** | Academic decision-support prototype & triage simulation for resource-constrained primary care / BHUs in Pakistan. |
| **Primary Model Architecture (`L1`)** | Calibrated gradient-boosted tree ensembles (`LightGBM`, `XGBoost`, `CatBoost`) benchmarked against `RandomForest` and a CPU `MLPClassifier` sanity baseline. |
| **Oversampling Policy (`L4`)** | **Zero SMOTE / synthetic oversampling** by default (preserves true event priors and probability calibration). |
| **Data Leakage Prevention (`L4`)** | `MissingnessThresholdFilter`, `SimpleImputer(median, add_indicator=True)`, and `StandardScaler` fit strictly inside `sklearn.pipeline.Pipeline` per training fold. |
| **Explainability Stack (`L2`, `L11`)** | Exact deterministic **TreeSHAP** (primary) cross-checked via **LIME** and **EBM-native** glassbox; **shallow depth-3 formal surrogate rules**. |
| **Safety Controls (`L3`, `L8`)** | Automated Data-Compliance Gate (blocks >50% missing or out-of-range inputs) + Manual/Auto **Kill-Switch Safe Fallback**. |
| **Out-of-Scope Contraindications** | Autonomous diagnosis, medication prescribing/dosing, emergency triage bypass, external prospective use without local calibration audit. |

---

## 2. Multi-Family CPU Model Benchmarking (`L1`: Chadaga 2024; Aiosa 2023; Gencer 2026; Schwarz 2025)

Evaluated identically via zero-leakage 15-fold Repeated Stratified CV (`reports/metrics/model_benchmark_comparison.json`):

| Dataset ($N$) | Model Family | ROC-AUC [95% CI] | Brier Score | ECE | Cal. Slope | Accuracy | Sens. / Spec. | Inference (ms/pt) |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **CKD** (400) | **LightGBM (Selected, L3 Filt+Ind)** | **0.9998** [0.9994–1.0] | **0.0044** | **0.0123** | 1.7200 | **0.9950** | 0.9960 / 0.9933 | 0.1250 |
| | LightGBM (All Features) | 0.9997 [0.9990–1.0] | 0.0051 | 0.0140 | 1.5461 | 0.9950 | 0.9960 / 0.9933 | 0.1035 |
| | XGBoost | 0.9995 [0.9987–1.0] | 0.0092 | 0.0213 | 1.5006 | 0.9875 | 0.9920 / 0.9800 | 0.1466 |
| | CatBoost | 0.9998 [0.9992–1.0] | 0.0062 | 0.0110 | 1.4059 | 0.9925 | 0.9920 / 0.9933 | 0.1556 |
| | RandomForest | 0.9998 [0.9993–1.0] | 0.0103 | 0.0416 | 3.9837 | 0.9900 | 0.9960 / 0.9800 | 0.2289 |
| | MLPClassifier (CPU Sanity) | 0.9987 [0.9965–0.9999] | 0.0762 | 0.2295 | 12.5420 | 0.9675 | 0.9480 / 1.0000 | 0.1267 |
| **Diabetes** (520) | **XGBoost (Selected)** | **0.9925** [0.9866–0.9969] | **0.0297** | **0.0450** | 1.5721 | **0.9692** | 0.9656 / 0.9750 | 0.0974 |
| | LightGBM | 0.9910 [0.9845–0.9960] | 0.0354 | 0.0467 | 1.6210 | 0.9596 | 0.9531 / 0.9700 | 0.1085 |
| | CatBoost | 0.9915 [0.9861–0.9957] | 0.0435 | 0.0688 | 2.0632 | 0.9462 | 0.9500 / 0.9400 | 0.1010 |
| | RandomForest | 0.9933 [0.9886–0.9973] | 0.0415 | 0.0879 | 2.5966 | 0.9615 | 0.9531 / 0.9750 | 0.1610 |
| | MLPClassifier (CPU Sanity) | 0.9703 [0.9568–0.9827] | 0.0992 | 0.1751 | 3.4446 | 0.9115 | 0.9219 / 0.8950 | 0.0855 |
| **Heart Failure** (299) | **CatBoost (Selected)** | **0.7967** [0.7368–0.8517] | **0.1635** | **0.0621** | 1.2242 | 0.7391 | 0.4271 / 0.8867 | 0.0463 |
| | XGBoost | 0.7770 [0.7132–0.8341] | 0.1707 | 0.0715 | 0.7639 | 0.7458 | 0.5208 / 0.8522 | 0.0472 |
| | LightGBM | 0.7755 [0.7102–0.8321] | 0.1724 | 0.0571 | 0.7663 | **0.7625** | 0.5208 / 0.8768 | 0.0378 |
| | RandomForest | 0.7940 [0.7338–0.8487] | 0.1661 | 0.0590 | 1.2385 | 0.7358 | 0.4062 / 0.8916 | 0.1420 |
| | MLPClassifier (CPU Sanity) | 0.6054 [0.5423–0.6760] | 0.2149 | 0.0740 | 1.6797 | 0.6923 | 0.0521 / 0.9951 | 0.0214 |
| **ED Triage `[SYNTHETIC]`** (3,827; orig `n=207`) | **LightGBM (Selected, L3 Filt+Ind)** | **0.9031** `[SYNTHETIC]` *(GroupKFold: 0.7607; real n=207: 0.6621)* | **0.1344** | **0.0838** | 1.8442 | **0.8147** | 0.8351 / 0.7890 | 0.0135 |
| | LightGBM (All Features) | 0.9026 [0.8932–0.9115] | 0.1345 | 0.0845 | 1.8103 | 0.8158 | 0.8393 / 0.7861 | 0.0148 |
| | XGBoost | 0.9024 [0.8930–0.9113] | 0.1348 | 0.0889 | 1.8248 | 0.8189 | 0.8370 / 0.7961 | 0.0125 |
| | CatBoost | 0.8795 [0.8688–0.8900] | 0.1532 | 0.1092 | 1.9799 | 0.8030 | 0.8609 / 0.7299 | 0.0123 |
| | RandomForest | 0.8772 [0.8666–0.8878] | 0.1665 | 0.1487 | 2.7179 | 0.8009 | 0.8778 / 0.7039 | 0.0268 |
| | MLPClassifier (CPU Sanity) | **0.9671** [0.9619–0.9715] | **0.0733** | **0.0415** | 1.4311 | **0.9033** | 0.9162 / 0.8871 | 0.0107 |

**Empirical L1 & L4 Findings:**
- On small clinical tabular cohorts ($N=299$–$520$), tree ensembles decisively outperform `MLPClassifier` in both discrimination and calibration (e.g., Pakistan Heart Failure CatBoost AUC **0.7967** vs MLP **0.6054**; Diabetes XGBoost Brier **0.0297** vs MLP **0.0992**).
- On larger triage vitals ($N=3,827$), depth-4 trees underfit multi-vital interactions compared to MLP (**0.9031** vs **0.9671**). Additionally, in `calibration_ablation.json`, inner-fold **Platt Sigmoid Calibration** on `triage_acuity` LightGBM improves calibration (`ECE: 0.0838 -> 0.0221`, `Brier: 0.1344 -> 0.1267`, `Slope: 1.8442 -> 1.1082`). Keeping the native tree ensemble yields exact deterministic TreeSHAP attributions and sub-0.15ms per-patient CPU inference latency.
- **Decision-Curve Analysis (DCA):** Selected models achieve positive Net Benefit superior to both `Treat All` and `Treat None` across `[0.05, 0.90]` (CKD & Diabetes) and `[0.10, 0.80]`–`[0.10, 0.90]` (Heart Failure & Triage) (`reports/figures/*_calibration_dca.png`).

---

## 3. Multi-Explainer Cross-Check & Global TreeSHAP (`L2`, `L11`)

From `reports/metrics/explainer_crosscheck.json` (12 held-out evaluation cases per task):

| Task | TreeSHAP vs LIME (Top-3 Jaccard / Spearman $\rho$) | TreeSHAP vs EBM-Native (Top-3 Jaccard / Spearman $\rho$) | Top Global TreeSHAP Drivers |
| :--- | :---: | :---: | :--- |
| **CKD** | 0.4667 / 0.1021 | 0.7417 / 0.7623 | `hemo` (1.549), `sg` (1.353), `sc` (0.960), `al` (0.865), `dm` (0.194) |
| **Diabetes** | 0.8333 / 0.7225 | 0.8333 / 0.6417 | `polyuria` (1.523), `polydipsia` (1.487), `gender` (0.585), `irritability` (0.276) |
| **Heart Failure** | 0.6167 / 0.4955 | 0.6833 / 0.7439 | `ejection_fraction` (0.510), `serum_creatinine` (0.421), `age` (0.283), `serum_sodium` (0.097) |
| **ED Triage** | 0.1833 / 0.3175 | 0.5917 / 0.7070 | `pain_score` (0.365), `heartrate` (0.331), `o2sat` (0.280), `dbp` (0.272) |

*(Note: LIME exhibits higher perturbation variance on correlated or binary-threshold domains like CKD/Triage, whereas EBM-native additive attributions corroborate TreeSHAP rankings cleanly with Spearman $\rho = 0.64\text{–}0.76$.)*

---

## 4. Robustness, Missingness Stress Tests & Subgroup Fairness (`L3`, `L8`)

### A. MCAR Missingness Stress Tests (`reports/metrics/stress_test_results.json`)
| Dataset | 0% Dropout AUC | 10% Dropout AUC | 25% Dropout AUC | 50% Dropout AUC | 75% Dropout AUC |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **CKD** | 0.9998 | 0.9991 | 0.9942 | 0.9711 | 0.8884 |
| **Diabetes** | 0.9935 | 0.9593 | 0.9288 | 0.8478 | 0.6734 |
| **Heart Failure** | 0.7834 | 0.7730 | 0.7193 | 0.7174 | 0.6564 |
| **ED Triage** | 0.9002 | 0.8586 | 0.7974 | 0.6989 | 0.5856 |

*(Echoing Nazar 2026: severe unmitigated missingness degrades ED Triage AUC from 0.9002 down to 0.5856, confirming why our pre-inference Data-Compliance Gate blocks records >50% missing!)*

### B. Gaussian Noise Perturbation Robustness (`reports/metrics/noise_robustness.json`, $\sigma = 0.10 \times \text{std}$, 15 MC runs)
- **CKD:** Flip rate = `0.0022`, Mean $|\Delta p| = 0.0080$, Top-3 SHAP stability = `0.9050`
- **Heart Failure:** Flip rate = `0.0489`, Mean $|\Delta p| = 0.0312$, Top-3 SHAP stability = `0.8464`
- **ED Triage:** Flip rate = `0.0144`, Mean $|\Delta p| = 0.0252$, Top-3 SHAP stability = `0.8511`
- **Diabetes:** Flip rate = `0.1611`, Top-3 SHAP stability = `0.7367` *(expected split sensitivity when continuous Gaussian noise perturbs discrete binary symptom flags `0`/`1` across decision boundary `0.5`)*.

### C. Demographic Subgroup Bias Audit (`reports/metrics/subgroup_bias_audit.json`)
- **CKD:** Age `<55` (AUC 0.9995, FNR 0.0102) vs `>=55` (AUC 1.0000, FNR 0.0000); Max AUC gap = `0.0005`, Max FNR gap = `0.0102`.
- **Diabetes:** Male (AUC 0.9904, FNR 0.0680) vs Female (AUC 0.9854, FNR 0.0058); Age `<55` (AUC 0.9931) vs `>=55` (AUC 0.9882); Max AUC gap = `0.0077`, Max FNR gap = `0.0622`.
- **Pakistan Heart Failure:** Male (AUC 0.7890, FNR 0.5484) vs Female (AUC 0.8194, FNR 0.6176); Age `<55` (AUC 0.7771, FNR 0.5909) vs `>=55` (AUC 0.7901, FNR 0.5676); Max AUC gap = `0.0423`, Max FNR gap = `0.0692`. *(Clinical Limitation Warning: Overall sensitivity on inpatient HF mortality at threshold 0.50 is 42.71%, so clinicians must never rely on a low score to rule out acute decompensation.)*
- **ED Triage:** Demographic columns absent in anonymized source export — subgroup fairness recorded as `NOT AVAILABLE` (`TODO-VERIFY`).

---

## 5. Clinical Expectation Audit (§6 P7.6), "Too-Good-to-Be-True" Audit (§6 P4.5) & Optuna Search (§2.1–§2.3)

All four cohorts are **completely disjoint** (no shared patients across datasets); therefore the multi-disease panel aggregates four independent per-disease `DiseaseModule` bundles (`models/bundles/*_v2.5.0.joblib`, generated by `python -m src.models.plug_in_audits`) rather than a joint multi-label classifier. Interactive offline Plotly calibration/DCA charts are generated at `reports/figures/*_calibration_dca.html`.

| Cohort | Clinical Expectations (§6 P7.6) | Key Spearman $(X, \text{SHAP})$ Findings | "Too-Good-to-Be-True" Audit (§6 P4.5, $\ge 0.98$) | Optuna Inner-CV Search (4 Trials, Holdout AUC / Brier) |
| :--- | :---: | :--- | :--- | :--- |
| **CKD** | **4/4 PASS** | `sc` `+0.5932`, `hemo` `-0.5716`, `al` `+0.6909`, `sg` `-0.6860` | **TRIGGERED** (`0.9998`): `0` duplicate feature rows; near-deterministic single predictors `hemo` (AUC `0.9688`) & `pcv` (AUC `0.9524`) | Default `1.0` / `0.0025` vs Optuna `1.0` / `0.0055` |
| **Early Diabetes** | **2/3 PASS** (`age` `REVIEW_NEEDED`) | `polyuria` `+0.8485`, `polydipsia` `+0.8580`, **`age` `-0.5061`** *(reflects Sylhet clinic sample confounding, not epidemiology)* | **TRIGGERED** (`0.9925`): **`269` exact duplicate feature rows** out of 520 (`polyuria` AUC `0.8422`, `polydipsia` AUC `0.8316`) | Default `0.9980` / `0.0222` vs Optuna `0.9977` / `0.0142` |
| **Pakistan HF** | **4/4 PASS** | `ejection_fraction` `-0.7985`, `serum_creatinine` `+0.9782`, `age` `+0.9313`, `serum_sodium` `-0.7898` | Not triggered (`0.7967`, `0` duplicate rows; realistic clinical separability) | Default `0.8023` / `0.1759` vs Optuna `0.7972` / `0.1747` |
| **ED Triage** | **2/3 PASS** (`pain_score` `REVIEW_NEEDED`) | `o2sat` `-0.8742`, `heartrate` `+0.7102`, **`pain_score` `-0.8245`** *(critical ESI-1/2 patients frequently lack/under-report pain vs stable pain visits)* | Not triggered (`0.9031`, `144` duplicate feature vectors in discretized vitals) | Disabled (default `LightGBM` `0.8980` / `0.1368`) |


---

## 6. Geographic Provenance Caveat & §3 Empirical Trap Ablations (`reports/metrics/section3_ablations.json`)

> [!IMPORTANT]
> **Provenance Caveat (§3):** Only **Pakistan Heart Failure** (Faisalabad) contains locally collected Pakistani clinical data. **Early Diabetes** (Sylhet, Bangladesh), **CKD** (Apollo Hospitals, India), and **ED Triage** (MIMIC-IV ED, USA) provide regional/cross-institutional benchmarks; local clinical deployment across Pakistan remains subject to prospective validation (e.g., HAAZIQ).

### A. Heart Failure (§3.1 — Temporal Leakage, Skewness & Parsimony)
| Model Variant (`N=299`, 96 death events) | Deployable? | ROC-AUC [95% CI] | Brier | ECE | Sensitivity / Spec. | Finding |
| :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| **Full Deployable `CatBoost` (11 features, no `time`)** | **Yes** | **0.7967** [0.7368–0.8517] | **0.1635** | 0.0621 | 0.4271 / 0.8867 | Honest point-of-care baseline |
| **With-`time` Simulation (12 features)** | **NO (LEAK)** | **0.9137** [0.8784–0.9431] | 0.1095 | 0.0666 | 0.6875 / 0.9310 | **`+0.1170` artificial inflation** from post-baseline follow-up `time` |
| **2-Feature Parsimony (`serum_creatinine` + `ejection_fraction`)** | Yes | **0.7809** [0.7190–0.8360] | **0.1613** | **0.0605** | 0.4792 / 0.8719 | Confirming Chicco & Jurman (2020) parsimony within `0.0158` AUC |
| **`log1p(CPK)` Transform Ablation (`skew=4.4631`)** | Yes | CatBoost `0.7967` vs `0.7967`; MLP `0.7132` vs `0.7159` | — | — | — | Tree ensemble invariant to monotonic log transform |

### B. Early-Stage Diabetes (§3.2 — Duplicate Straddling, Gender Skew & Prior Shift)
- **Duplicate Leakage Impact (`269 / 520` duplicate feature profiles; `251` unique):** Standard ungrouped 5×3 CV (`XGBoost`) scores **AUC `0.9925`** (`Brier 0.0297`); enforcing **`GroupKFold` on duplicate hashes** (zero train/test straddling) yields **AUC `0.9528`** (`Brier 0.0806`, `Acc 0.9000`); strict **deduplicated `251`-row 5×3 CV** yields **AUC `0.9568`** (`[0.9307–0.9777]`, `Acc 0.9084`).
- **Gender Sampling Fairness Flag:** Female positivity in Sylhet (`90.10%`) vs Male (`44.82%`) pushes `gender` to **`11.73%` (`0.6155` mean |SHAP|)** of global attribution (`flagged_excessive_reliance = True`) — clinicians must not interpret sex biologically when screening general populations.
- **Hospital Prevalence Enrichment (`61.54%` positive):** Interactive Bayes log-odds prior-shift adjustment calibrated in UI (`PatientIntake.jsx` Section 4 slider) & `/api/predict`.

### C. Chronic Kidney Disease (§3.3 — Deterministic Cleaning, No-Sex eGFR & Non-Circularity Ablation)
- **Deterministic Cleaning (`reports/metrics/ckd_cleaning_log.json`):** `3` whitespace/tab trims logged (`row 188 dm='\tno'`, `rows 37 & 230 target='ckd\t'`), `1,012` empty strings coerced to `NaN`, `0` `'?'` tokens; **`sex` column absent (`ckd_epi_egfr_computable_on_csv = False`)**.
- **Non-Circularity Ablations (`LightGBM`, 5×3 CV):** Full 24 features (**AUC `0.9997`**, Brier `0.0040`, Acc `0.9975`) → dropping direct renal markers `sc, bu, sg, al, su` (**AUC `0.9987`**, Brier `0.0148`, Acc `0.9800`) → dropping renal + hematology `hemo, pcv, rbcc` (**AUC `0.9980`**, Brier `0.0183`, Acc `0.9800`), demonstrating that non-CKD hospital controls in this 400-row sample also cleanly separate via absence of comorbid hypertension/diabetes/anemia.

### D. ED Triage Synthetic Provenance, Mandatory GroupKFold & Canonical Harmonisation (§3.4–§3.6)
- **Strict `[SYNTHETIC]` Label (`reports/metrics/ed_triage_synthetic_audit.json`):** `triage.csv` (`4,000` rows) was expanded via bootstrap resampling + vital jitter from **`222` original MIMIC-IV-ED demo rows** (`207` labeled; `0` unseen complaints out of `181`; odd respiratory rate rises `7.54% -> 47.73%`). **Metrics are strictly non-clinical (`SYNTHETIC`) and used solely for pipeline, batch queue, latency, and group-leakage testing.**
- **ED-B Lineage Leakage (`ESI 1–2` without `acuity` feature, train-fold CC normalizer + plausibility clipping):**
  - **Naive Ungrouped 5×3 CV `[SYNTHETIC]` (clone leak):** ROC-AUC **`0.9254`** (`Brier 0.1232`, `ECE 0.1059`)
  - **`StratifiedGroupKFold` (`source_row_id`, 219 parent stays) `[SYNTHETIC]`:** ROC-AUC **`0.7607`** (`Brier 0.1976`, `ECE 0.0423`, `Acc 0.6922`) — revealing **`-0.1647` AUC clone leakage**!
  - **Real-data sanity check (`n = 207` original rows `0..221` only):** ROC-AUC **`0.6621`** (`[0.5888–0.7392]`, `Brier 0.2321`).
- **ED-A (`disposition == ADMITTED`):** Marked `BLOCKED_MISSING_EDSTAYS_CSV` (awaiting `edstays.csv`).
- **§3.5–§3.6 Integration:** Implemented `MimicDemoRelationalAdapter` (with ODbL non-redistribution guard; zero headline models trained) and `configs/canonical_schema.yaml` (`null` unverified LOINC/SNOMED codes).

---

## 7. P4.5–P6 Multi-Seed Pre-Registered Selection, Operating Points & Ablation Matrix (`GATE G3–G4`)

> All metrics below are taken directly from executed JSON/CSV artifacts: `reports/audit/leakage_*.json`, `reports/metrics/p5_model_selection.json`, `reports/metrics/p6_ablations.json`, `reports/metrics/p6_model_comparisons.json`, `reports/metrics/p6_subgroups.json`, and `reports/tables/p*.csv`.

### A. P4.5 Automated Leakage Audits (`GATE G3`, `reports/audit/leakage_<key>.json`)
| Dataset Key | Overall Status | Permuted Null AUC (5 perms) | Univariate Scan `> 0.95` | Clinical Derived Columns Added (`ClinicalDerivedTransformer`) | Group Straddle Folds |
| :--- | :---: | :---: | :--- | :--- | :---: |
| **`heart_failure`** | **PASS** | `0.4923` | None (`[]`) | `['egfr_ckd_epi_2021']` *(age, sex, serum_creatinine verified)* | `0` |
| **`diabetes_early`** | **PASS** | `0.4964` | None (`[]`) | `[]` | `0` *(GroupKFold)* |
| **`ckd`** | **PASS** | `0.4903` | `['hemo', 'pcv']` | `[]` *(`sex` absent; `bu` skipped as `TODO-VERIFY`)* | `0` |
| **`ed_triage [SYNTHETIC]`** | **PASS** | `0.5018` | None (`[]`) | `['shock_index', 'pulse_pressure', 'mean_arterial_pressure']` | `0` *(207-stay groups)* |

### B. P5 5-Seed Nested/Group CV, Pre-Registered 1-SE Winners & Operating Points (`v2.5.1`)
*(5 seeds `[42, 101, 202, 303, 404]`, Optuna `TPESampler` log-loss inner CV, Platt sigmoid OOF calibration, 2,000-bootstrap percentile CIs)*

| Dataset | Best Raw Log-Loss Model | Pre-Registered 1-SE Winner | Log-Loss (± SE) | ROC-AUC [95% CI] | AUPRC | Brier / ECE | `F2` Thr (`F2`) | `Sens>=0.90` Thr (`Spec`) | Selected Tree vs MLP (`Nadeau–Bengio t, p`) |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **`heart_failure`** | `catboost` (`0.5025`) | **`rf`** | `0.5043` (`±0.0103`) | `0.7973` `[0.7356–0.8473]` | `0.6612` | `0.1639` / `0.0794` | `0.27` (`0.7596`) | `0.15` (`0.3941`) | `catboost` vs `mlp`: `t = -3.9071, p = 0.000666` *(sig.)* |
| **`diabetes_early`** | `catboost` (`0.2214`) | **`catboost`** | `0.2214` (`±0.0169`) | `0.9708` `[0.9590–0.9823]` | `0.9841` | `0.0640` / `0.0596` | `0.25` (`0.9544`) | `0.67` (`0.9550`) | `catboost` vs `mlp`: `t = -2.0059, p = 0.056265` |
| **`ckd`** | `lr_l1` (`0.0058`) | **`lr_l1`** | `0.0058` (`±0.0023`) | `1.0000` `[1.0000–1.0000]` | `1.0000` | `0.0010` / `0.0036` | `0.13` (`1.0000`) | `0.95` (`1.0000`) | `xgb` vs `mlp`: `t = -1.3317, p = 0.195482` |
| **`ed_triage [SYNTHETIC]`** | `xgb` (`0.4233`) | **`xgb`** | `0.4233` (`±0.0087`) | `0.8913` `[0.8915–0.9097]` | `0.9235` | `0.1293` / `0.0581` | `0.23` (`0.8949`) | `0.43` (`0.7128`) | `xgb` vs `mlp`: `t = -2.4500, p = 0.021956` *(sig.)* |

### C. Key P6 Empirical Ablation & Subgroup Findings (`reports/tables/p6_*.csv`, `reports/figures/p6_*.png`)
1. **Oversampling (SMOTE / Borderline-SMOTE inside CV folds) Hurts Calibration (`Gencer 2026`):** On `heart_failure` (`lr_l1`), SMOTE shifts intercept (`-0.1223 -> -0.6554`), more than doubles ECE (`0.0584 -> 0.1240`), raises log-loss (`0.5363 -> 0.5932`), and lowers ROC-AUC (`0.7622 -> 0.7536`). Similar ECE increases occur on `diabetes_early` (`lgbm`: `0.0291 -> 0.0436`) and `ed_triage` (`lgbm`: `0.0451 -> 0.0634`).
2. **Small-N Calibration (`n < 1000`):** Platt `sigmoid` (`log_loss 0.5243, ECE 0.0555`) outperforms unguarded `isotonic` (`0.5522, ECE 0.0696`) on HF (`n=299`) and on CKD (`0.0452` vs `0.0838` log-loss, isotonic slope overfitting down to `0.5722`).
3. **Native-NaN vs Median Imputation:** Native missingness handling improves GBDT discrimination and log-loss wherever missingness is structured/informative (`ed_triage` LGBM AUC `0.8202 -> 0.8384`, XGB `0.8213 -> 0.8402`; `ckd` LGBM log-loss `0.0271 -> 0.0149`).
4. **Honest Subgroup Power Reporting (`reports/metrics/p6_subgroups.json`):** HF `age < 45` (`n=18, 1 positive`) is explicitly flagged `INSUFFICIENT_EVIDENCE` rather than claiming fairness parity; CKD `sex` & ED `sex/age` are absent in source exports (`INSUFFICIENT_EVIDENCE`).
5. **Learning Curves (`reports/figures/p6_learning_curves.png`):** HF AUC climbs monotonically from `0.7278` (30% sample, `n=72`) to `0.7791` (100%, `n=239`), confirming larger prospective local recruitment is likely to improve HF mortality modeling.
