# Data Card: `ckd` — Chronic Kidney Disease (UCI #336)

> [!IMPORTANT]
> **GEOGRAPHIC PROVENANCE CAVEAT (§3):** This dataset was collected at **Apollo Hospitals, Tamil Nadu, India** (~2-month window, 2015) — **NOT inside Pakistan**. Applicability to Pakistani primary care is framed strictly as **regional / South-Asian relevance**, pending local prospective validation (e.g., HAAZIQ).

---

## 1. Raw File Provenance & Integrity
- **Canonical Raw Path (Immutable):** `data/raw/ckd/chronic_kidney_disease.csv` (mirrored from `datasets/chronic_kidney_disease.csv`, both gitignored)
- **File Size:** `48,697 bytes`
- **SHA-256:** `cd558eff8dc13265517706e71500810a9839a5bc99c4a3be780eb879b4a2e232`
- **Dimensions:** `400 rows × 25 columns` (`24` features + `target`)
- **Target Distribution (`target`):** `250` CKD (`62.50%`: `248` `'ckd'` + `2` `'ckd\t'`) / `150` Not-CKD (`37.50%`: `'notckd'`)
- **Sex Column Present:** **`False`** (`CKD-EPI eGFR` **cannot** be computed on this dataset; never fabricated!)

---

## 2. Schema Reconciliation & Deterministic Cleaning Log (`reports/metrics/ckd_cleaning_log.json`)
| Public UCI Documentation Name | Actual Raw CSV Column | Deterministic Cleaning Substitutions Logged |
| :--- | :--- | :--- |
| `wc`, `rc`, `class` | `wbcc`, `rbcc`, `target` | Header difference recorded cleanly in YAML & schema. |
| String fields (`dm`, `target`, etc.) | Contains stray tabs (`\tno`, `ckd\t`) | Exact substitutions counted deterministically: **`3` tab/whitespace trims** (row 188 `dm`: `'\tno'`->`'no'`; rows 37 & 230 `target`: `'ckd\t'`->`'ckd'`), **`0` `'?'` tokens**, **`1,012` empty strings coerced to `NaN`**. |

---

## 3. Known Traps & Documented Ablations (`reports/metrics/section3_ablations.json`)
1. **Trap (b) — Heavy Structured Missingness (`L3` Filter + Indicator Ablation):**
   - `rbc` (`38.0%`), `rbcc` (`32.75%`), `wbcc` (`26.5%`) exceed 25% missing; `pot` (`22.0%`), `sod` (`21.75%`), `pcv` (`17.75%`) exceed 15%.
   - Applying train-fold `MissingnessThresholdFilter(0.25)` + `MissingIndicator` improved selected LightGBM calibration (Brier `0.0051 -> 0.0044`, ECE `0.0140 -> 0.0123`, ROC-AUC `0.9998`).
2. **Trap (c) — Label Circularity & "No Direct Renal Markers" Ablation:**
   - `hemo` alone separates `ckd` vs `notckd` at univariate ROC-AUC **`0.9688`** (`pcv` `0.9524`, `rbcc` `0.9243`, `sc` `0.9227`, `sg` `0.9213`), triggering the **"Too-Good-to-Be-True" audit (`§6 P4.5`)**.
   - **Drop direct renal markers (`sc, bu, sg, al, su`; 19 remaining features):** ROC-AUC **`0.9987`** `[0.9970–0.9998]`, Brier `0.0148`, Acc `0.9800` (vs full 24 features `0.9997`, Brier `0.0040`, Acc `0.9975`).
   - **Drop renal + hematologic circular markers (`sc, bu, sg, al, su, hemo, pcv, rbcc`; 16 soft features):** ROC-AUC **`0.9980`** `[0.9954–0.9995]`, Brier `0.0183`, Acc `0.9800`. This reveals that in Apollo's clean case-control sample, healthy controls (`notckd`) also cleanly separate on softer comorbidities (`htn`, `dm`, `pe`, `ane`, `bgr`), warning against naive external generalization.
3. **Traps (d)–(e) — Expert Label & Absent Sex Column:** Outcome `target` is a hospital clinical label (not eGFR-staged ground truth), and because `sex` is absent, CKD-EPI eGFR is never backfilled for CKD training rows (the intake UI only estimates eGFR live when a clinician/user enters intake `age` + `sex` + `creatinine`).

---

## 4. Clinical Expectations Audit (`§6 P7.6`)
- ↑ `sc` ⇒ ↑ risk (**Spearman $\rho = +0.5932$ — PASS**)
- ↓ `hemo` ⇒ ↑ risk (**Spearman $\rho = -0.5716$ — PASS**)
- ↑ `al` ⇒ ↑ risk (**Spearman $\rho = +0.6909$ — PASS**)
- ↓ `sg` ⇒ ↑ risk (**Spearman $\rho = -0.6860$ — PASS**)
