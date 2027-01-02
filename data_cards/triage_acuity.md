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

---

## 4. Deployed Artifact Replacement — Yale New Haven ED (2027-01-02)
The hosted deployment's triage artifact was retrained on the **Yale New Haven
Health ED dataset** (Hong, Haimovich & Taylor 2018, PLOS ONE
13(7):e0201016; data DOI 10.5281/zenodo.1308993): 560,486 adult ED visits
(3 EDs, Mar 2014–Jul 2017), 558,029 with ESI recorded, stratified training
sample of 80,000. This replaces the interim MIMIC-IV-ED Demo 2.2 artifact
(207 rows, AUROC 0.6203). The original 4,000-row credentialed MIMIC-IV-ED
cohort above remains the historical research cohort; its metrics (e.g.
nested-CV AUROC 0.887) describe that cohort, NOT the deployed Yale artifact.
Deployed metrics/provenance: `reports/metrics/triage_acuity_metrics.json`
(`retrain_provenance`), script `scripts/retrain_triage_yale.py`.

- **Geography:** Yale New Haven, Connecticut, USA — still NOT Pakistan;
  cross-institutional caveat above applies unchanged.
- **Features:** triage vitals (`triage_vital_*`, temp °F) + 5 chief-complaint
  flags mapped from Yale `cc_*` one-hots (mapping in retrain script).
  At-triage only; disposition/labs/imaging/history excluded (leakage guard).
- **Pain:** Yale has no pain field. `pain_score` is constant 0 in training,
  the model cannot split on it, and API pain input does not affect the
  deployed triage score. The pain-directionality audit above is MIMIC-only.
- **Missingness:** Yale triage vitals are 30–48% missing, so the >25%
  missingness filter is disabled for this artifact (it would drop all
  vitals); median imputation + missingness indicators are used.
- **Citation required** for any use of the Yale data; do not redistribute
  the raw dataset.
