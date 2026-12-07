# Data Card: `triage_acuity` — Emergency Department Acuity Triage (MIMIC-IV ED Sample)

> [!IMPORTANT]
> **GEOGRAPHIC PROVENANCE CAVEAT (§3):** This cohort (`triage.csv`) originates from **MIMIC-IV ED (Beth Israel Deaconess Medical Center, Boston, USA)** — **NOT inside Pakistan**. Furthermore, no patient appears in any of the other 3 cohorts (strictly disjoint datasets). Claims of local deployment utility remain cross-institutional research hypotheses pending Pakistani ED validation.

---

## 1. Raw File Provenance & Integrity
- **Canonical Raw Path (Immutable):** `data/raw/triage_acuity/triage.csv` (mirrored from `datasets/triage.csv`, both gitignored)
- **File Size:** `290,164 bytes`
- **SHA-256:** `da358b6e12d06d0a96c2d806bacc616d0013648e47d9dd171d8b26f02eecce9c`
- **Dimensions:** `4,000 rows × 11 columns` (headerless raw export; **`4,000` unique `stay_id`** values — confirmed static point-of-care vital snapshots with zero repeated hourly rows per §2.1 #1)
- **Usable Labeled Subset:** `3,827` rows (`173` rows dropped for missing `acuity` outcome); binary escalation target: ESI Acuity `<= 2` (`55.79%` positive) vs `> 2`

---

## 2. Schema Reconciliation & Leakage Guard
- **Assigned Schema (`has_header: false`):** `[subject_id, stay_id, temperature, heartrate, resprate, o2sat, sbp, dbp, pain, acuity, chiefcomplaint]`
- **Strict Leakage Deny-List:** `subject_id`, `stay_id` (unique identifiers), and `acuity` (direct label) are forbidden from feature extraction.
- **Demographic Exclusion:** Neither `age` nor `sex` is present in this export; subgroup fairness is therefore explicitly reported as **`NOT AVAILABLE` (`TODO-VERIFY`)**.

---

## 3. Known Traps & Empirical Audits
- **Chief Complaint Extraction (`cc_*` flags):** Deterministic stateless text rules map unstructured complaints into clinical symptom flags (`cc_chest_pain`, `cc_dyspnea`, `cc_abd_pain`, `cc_altered_mental`, `cc_trauma`) inside the sklearn pipeline.
- **Pain Score Directionality (`REVIEW_NEEDED` under `§6 P7.6`):**
  - `o2sat` ↓ ⇒ ↑ ESI acuity (**Spearman $\rho = -0.8742$ — PASS**)
  - `heartrate` ↑ ⇒ ↑ ESI acuity (**Spearman $\rho = +0.7102$ — PASS**)
  - `pain_score` vs SHAP (**Spearman $\rho = -0.8245$ — `REVIEW_NEEDED`**): Critically unstable ESI-1/2 presentations (altered mental status, syncope, shock) frequently carry missing/`0` pain ratings compared to awake moderate-acuity musculoskeletal pain visits.
- **Calibration Sensitivity (`calibration_ablation.json`):** Inner-fold Platt Sigmoid calibration reduced LightGBM ECE from `0.0838` to `0.0221` (Brier `0.1344 -> 0.1267`).
