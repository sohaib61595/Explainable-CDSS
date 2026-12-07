# Data Card: `ed_triage` — Emergency Department Triage (Synthetic / Augmented MIMIC-IV-ED Demo)

> [!CAUTION]
> **STRICT SYNTHETIC DATA RULE (§3.4):** This 4,000-row dataset is **SYNTHETIC / AUGMENTED**. It exists strictly for pipeline stress-testing, chief-complaint/vital preprocessing, UI batch queue testing, latency checks, and group-leakage auditing — **NEVER cite any metric from this file in abstracts or conclusions as evidence of real-world clinical performance.** Any reported metric carries the explicit **`[SYNTHETIC]`** tag alongside a tiny **`real-data sanity check (n = 207)`** on the unaugmented demo stays.

---

## 1. Synthetic provenance
- **Immutable Raw File:** `data/raw/triage_acuity/triage.csv` (`datasets/triage.csv`, both gitignored)
- **File Size / SHA-256:** `290,164 bytes` | `da358b6e12d06d0a96c2d806bacc616d0013648e47d9dd171d8b26f02eecce9c`
- **Headerless CSV Columns Reconciled:** `[subject_id, stay_id, temperature, heartrate, resprate, o2sat, sbp, dbp, pain, acuity, chiefcomplaint]` (`4,000 rows × 11 cols`; `edstays.csv` fields `intime`, `outtime`, `gender`, `race`, `arrival_transport`, `disposition` are **absent**).
- **Phase 1 Forensic Findings (`reports/metrics/ed_triage_synthetic_audit.json`):**
  1. **Original vs Augmented Row Boundary (`0..221` vs `222..3999`):** Rows `0..221` (`N = 222` stays, `207` with non-null `acuity`) have original MIMIC-IV-ED Demo `subject_id <= 10040025` sorted in clinical acuity blocks. Every row `222..3999` (`3,778` rows; `3,682` with synthetic `subject_id > 10040025` in `[10045000..10048099]`) breaks this block order and generates new `stay_id` keys.
  2. **Zero Unseen Chief Complaints (`0 / 181` unseen):** All `181` unique `chiefcomplaint` values across the `3,778` augmented rows are a strict subset of the `182` complaints in rows `0..221`.
  3. **Vital Jitter & Odd Respiratory Rate Signature:** In real clinical MIMIC demo rows (`0..221`), odd respiratory rates occur only in **`7.54%`** (`0.0754`) of rows (human nursing rounding predominantly records even counts `14, 16, 18, 20`); in augmented rows (`222..3999`), odd respiratory rates jump to **`47.73%`** (`0.4773`), with small jitter deltas around matched-complaint parent stays (mean $|{\Delta\text{temp}}| = 0.32^\circ\text{F}$, $|{\Delta\text{rr}}| = 1.11/\text{min}$, $|{\Delta\text{o2sat}}| = 0.69\%$, $|{\Delta\text{hr}}| = 4.06\text{ bpm}$).
  4. **Inferred Expansion Mechanism:** **Bootstrap resampling + Gaussian/integer jitter around the ~222 original MIMIC-IV-ED demo triage stays** with newly minted synthetic `subject_id`/`stay_id` keys. *(Awaiting user confirmation / generation script notes per §3.4 — marked `TODO-VERIFY` in `docs/source/10_open_questions.md`.)*

---

## 2. Vital-Sign Plausibility & Text Normalization Rules (§3.4)
- **Unit Detection & Vital Clipping (`VitalPlausibilityTransformer`):**
  - `temperature`: automatically detects Celsius values `< 50.0` (`>= 25.0`) and converts `C * 9/5 + 32` to `°F`, then clips to `[88.0, 110.0]` °F (`0` out-of-bounds in current CSV).
  - `o2sat`: `[40.0, 100.0]` % (`0` cells >100).
  - `sbp`: `[30.0, 300.0]` mmHg (`0` clipped). `dbp`: `[15.0, 200.0]` mmHg. `heartrate`: `[20.0, 250.0]` bpm. `resprate`: `[4.0, 65.0]` /min.
  - `pain`: clips numeric scores to `[0.0, 10.0]`; deterministic tokens (`unable`, `ua`, `uta`, `ett`, `critical`) mapped to `NaN` so train-fold `MissingIndicator` captures unassessable critical visits.
- **Chief Complaint Pipeline:** Lower-case, strip punctuation, apply deterministic clinical synonym map (`sob -> shortness_of_breath`, `cp -> chest_pain`, `n/v/d -> nausea_vomiting`, `ams -> altered_mental_status`, etc.), and fit top-20 binary vocabulary (`CountVectorizer`) **strictly inside training folds**.

---

## 3. Task Definitions, Leakage Deny-List & Group-Aware Evaluation (`reports/metrics/ed_triage_synthetic_audit.json`)
- **Strict Deny-List (`ED-A/B`):** `subject_id`, `stay_id`, `acuity` (for ED-B), `disposition`, `outtime`, any post-triage diagnosis/medication/vitals, length of stay, `hadm_id` outcomes.
- **ED-A (Primary — Hospital Admission `disposition == ADMITTED`):** **`BLOCKED_MISSING_EDSTAYS_CSV`** — `edstays.csv` is not present in the workspace; awaiting file from user rather than fabricating disposition targets.
- **ED-B (Secondary — High Acuity `ESI 1–2` without using `acuity`):**
  - **Naive Ungrouped 5×3 CV `[SYNTHETIC]` (clone straddling leak!):** ROC-AUC **`0.9254`** (`[0.9172–0.9331]`), Brier `0.1232`, ECE `0.1059`, Acc `0.8435`.
  - **`StratifiedGroupKFold` on Reconstructed `source_row_id` (`219` parent clusters) `[SYNTHETIC]`:** ROC-AUC **`0.7607`** (`-0.1647` leakage inflation removed!), Brier `0.1976`, ECE `0.0423`, Cal. Slope `0.7862`, Acc `0.6922`, Sens `0.7447`.
  - **Real-Data Sanity Check (`n = 207` labeled original demo rows `0..221` only):** ROC-AUC **`0.6621`** (`[0.5888–0.7392]`), Brier `0.2321`, ECE `0.0988`, Acc `0.5942`.
