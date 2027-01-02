# Data Card: `ed_triage` — Yale-New Haven Emergency Department Triage (Hong et al., 2018)

> [!IMPORTANT]
> **GEOGRAPHIC PROVENANCE CAVEAT (§3):** This cohort is **real, non-synthetic US hospital data** from **Yale-New Haven Health System** (1 academic ED + 2 community EDs, 2014–2017) — **NOT Pakistani primary care**. Only `heart_failure` (Faisalabad, `n = 299`) is Pakistani. All cohorts are strictly disjoint.

---

## 1. Raw File Provenance & Integrity
- **Source File (gitignored, >50 MiB):** `datasets/Yale_ED_Triage_Hong2018.parquet` (`64,801,521` bytes / `61.80 MiB`)
- **SHA-256:** `3c02a367a2b74af11d5cf1ad11ab552ef6d31b16a1b2272ea6704bc674d5fada`
- **Citation & License:** Hong, W. S., Haimovich, A. D., & Taylor, R. A. (2018). *Predicting hospital admission at emergency department triage using machine learning.* PLoS ONE, 13(7): e0201016. DOI: `https://doi.org/10.1371/journal.pone.0201016`. License: **CC BY 4.0**.
- **Dimensions:** `560,486` adult ED visits × `972` columns (`558,029` with labeled `esi`; `2,457` missing `esi` dropped).
- **Replaces:** Deprecated synthetic 4,000-row MIMIC-IV-ED demo expansion (`datasets/triage.csv`, removed by user).

---

## 2. MNAR Missing-Vitals Audit & Deployed Cohort Selection
Missing triage vital signs in Hong et al. (2018) are strongly **Missing Not At Random (MNAR)** because critically unstable resuscitation patients bypass desk vital entry:
- **ESI 1 (most critical):** `86.5%` missing HR, `86.6%` missing SBP, **`91.0%` missing SpO2**, **`91.4%` missing Temp**
- **ESI 4 (least urgent):** `17.3%` missing HR, `17.6%` missing SBP, `40.6%` missing SpO2, `18.7%` missing Temp
- **All 6 vitals missing (`n = 162,792`):** `42.40%` ESI 1–2 (`43.45%` Admit)
- **Complete 6 triage vitals (`n = 270,814`):** **`25.28%` ESI 1–2** (`68,466` positive; `24.52%` Admit)
  - Site `A` (academic): `161,412` visits (`34.49%` ESI 1–2)
  - Site `B` (community): `68,135` visits (`16.27%` ESI 1–2)
  - Site `C` (community): `41,267` visits (`4.13%` ESI 1–2)

**Design Decision:** Deployed bedside model trains strictly on the **`270,814` complete-6-vitals visits** to prevent missingness-as-resuscitation shortcuts at point-of-care entry. An all-labeled MNAR sensitivity run (`n = 558,029`, native NaN LightGBM) yielded holdout AUC **`0.7552`** vs **`0.7442`** (`+0.0110` inflation from missing-vital bypass).

---

## 3. Feature Contract & Strict Leakage Deny-List
- **13 Pure Triage-Time Bedside Features:** `age`, `sex`, `temperature` (°F), `heartrate` (bpm), `resprate` (/min), `o2sat` (%), `sbp` (mmHg), `dbp` (mmHg), `cc_chest_pain`, `cc_dyspnea`, `cc_abd_pain`, `cc_altered_mental`, `cc_trauma`.
- **No numeric pain score:** Hong (2018) has no 0–10 pain column; removed cleanly (zero fabricated pain proxy).
- **Deny-Listed (Never Used as Features):** `esi`, `disposition`, `dep_name` (cross-site audit only), `ethnicity`, `race`, `lang`, `religion`, `maritalstatus`, `employstatus`, `insurance_status`, `previousdispo`, ALL `*_last`/`*_min`/`*_max`/`*_median` ED vitals/labs, urinalysis/cultures, imaging/procedures (`cxr_count`, `ekg_count`, `n_surgeries`, etc.), `n_edvisits`, `n_admissions`, `meds_*`, and ICD comorbidity history.

---

## 4. Verified Model & Audit Summary (`reports/metrics/ed_triage_yale_audit.json`)
- **Primary Target (`ED-B`):** `esi <= 2` (`25.28%` positive across `n = 270,814`).
- **Pre-Registered 1-SE Winner & Deployed TreeSHAP Model:** **`LightGBM`** (`n_estimators=160, max_depth=5, num_leaves=23, min_child_samples=100, reg_lambda=5.0`)
  - **5-Fold Stratified CV AUC-ROC:** **`0.7442`** (`train=0.7492`, **`gap=+0.0050`**, `WELL_FITTED`)
  - **Log-Loss:** **`0.4839`** (`×1.01` Train/CV ratio) | **ECE (eq-width):** **`0.0116`** | **Cal. Slope:** **`1.092`**
  - **Comparator Families (5-fold CV AUC):** `XGBoost 0.7441` · `CatBoost 0.7439` · `MLP (60k) 0.7349` · `RandomForest (60k) 0.7254` · `LR-L1 0.7068` · `CART 0.6692` · `Dummy 0.5000`
- **Leakage & Sanity Audits:**
  - Single-feature max AUROC: **`0.6193`** (`age` — zero circularity)
  - Shuffled-label 5-fold CV AUC: **`0.4957`** (zero target leakage)
  - Archetype monotonicity: Healthy **`8.7%`** < Moderate **`44.6%`** < Critical **`98.4%`** (**PASS**)
  - Surrogate rule verification (`depth <= 4`): **`VERIFIED`**, fidelity **`93.41%`**
- **Leave-One-ED-Out Cross-Site External Validation:**
  - Holdout Site `A` (`n = 161,412`, prev `0.345`): AUC **`0.7155`**, Brier `0.2490`
  - Holdout Site `B` (`n = 68,135`, prev `0.163`): AUC **`0.7612`**, Brier `0.1188`
  - Holdout Site `C` (`n = 41,267`, prev `0.041`): AUC **`0.7834`**, Brier `0.1167`
- **Secondary `ED-A` Admission Benchmark (`disposition == 'Admit'`, `n = 270,814`):** Holdout AUC **`0.7781`**, Brier `0.1468`.
