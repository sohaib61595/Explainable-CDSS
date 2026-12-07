# Datasets Discovery, Provenance, Schema & Splitting Summary (`docs/source/03_datasets.md`)

**Phase Reference:** P1 (`GATE G1`), P2 (`GATE G2`), P3 (§3.1–§3.6)  
**Provenance Notice (§3):** **Only `heart_failure` (Faisalabad, Pakistan) contains locally collected Pakistani clinical data.** `diabetes_early` (Sylhet, Bangladesh), `ckd` (Apollo Hospitals, India), and `ed_triage` (`[SYNTHETIC]` MIMIC-IV-ED demo expansion, USA) represent regional or synthetic development cohorts pending prospective local HAAZIQ validation.

---

## 1. Cohort Summary & Immutable SHA-256 Registry

| Key | Source Origin | Rows × Cols | Missing Cells | Target Positivity | Raw SHA-256 Digest | Individual Card |
| :--- | :--- | :---: | :---: | :---: | :--- | :--- |
| `heart_failure` | Faisalabad, Punjab, Pakistan | `299 × 13` | `0` | `32.11%` (`96/299`) | `335c390332bfe6714816da530aa08718cac8be4e1444f3988864fe67c9a3a3c6` | [`heart_failure.md`](../../data_cards/heart_failure.md) |
| `diabetes_early` | Sylhet Diabetes Hosp., Bangladesh | `520 × 17` | `0` | `61.54%` (`320/520`) | `cbc2011de394ce74e33711b23174d4918dcb4e514829f68638fb3e2bf3bc55c0` | [`diabetes_early.md`](../../data_cards/diabetes_early.md) |
| `ckd` | Apollo Hospitals, Tamil Nadu, India | `400 × 25` | `1,012` empty->NaN | `62.50%` (`250/400`) | `cd558eff8dc13265517706e71500810a9839a5bc99c4a3be780eb879b4a2e232` | [`ckd.md`](../../data_cards/ckd.md) |
| `ed_triage` (`[SYNTHETIC]`) | MIMIC-IV-ED Demo (`222` -> `4,000` bootstrap+jitter) | `4,000 × 11` | Vital ~`8.7%–10.6%`; acuity `173` null | `55.79%` ESI `1–2` (`2,135/3,827`) | `da358b6e12d06d0a96c2d806bacc616d0013648e47d9dd171d8b26f02eecce9c` | [`ed_triage.md`](../../data_cards/ed_triage.md) |
| `mimic_demo` | MIMIC-IV Clinical Demo (`100` pts, ODbL) | `Awaiting raw CSVs` | — | Relational linkage only | `TODO-VERIFY` | [`mimic_demo.md`](../../data_cards/mimic_demo.md) |

---

## 2. Generated Reproducible Profiling, Cleaning & Splitting Artifacts
- **Per-Column Profiles (`P1`):** `reports/tables/profile_{heart_failure,diabetes_early,ckd,ed_triage}.csv` & [`reports/figures/data_missingness_overview.png`](../../reports/figures/data_missingness_overview.png).
- **Deterministic Cleaning Logs (`P2`):** `reports/tables/cleaning_{heart_failure,diabetes_early,ckd,ed_triage}.json` verifying zero silent row drops and exact tab/whitespace counts.
- **Zero-Overlap Split Diagnostics (`P3`):** `reports/tables/splits_{heart_failure,diabetes_early,ckd,ed_triage}.csv` proving `index_overlap == 0` and `group_overlap == 0` across every CV fold (`make_cv()` + `StratifiedGroupKFold` for duplicate/synthetic clone cohorts).
