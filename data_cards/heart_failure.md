# Data Card: `heart_failure` — Heart Failure Clinical Records (UCI #519)

> [!IMPORTANT]
> **GEOGRAPHIC PROVENANCE CAVEAT (§3):** **Only this dataset (`heart_failure`) contains locally collected Pakistani clinical data** (Faisalabad Institute of Cardiology & Allied Hospital, Punjab, Pakistan; collected 2015; Chicco & Jurman, 2020, *BMC Medical Informatics and Decision Making*). The other three cohorts are from Sylhet (Bangladesh), Tamil Nadu (India), and MIMIC-IV ED (USA). Overall multi-disease claims must be framed as **regional / South-Asian relevance**, pending prospective multi-site Pakistani validation (e.g., HAAZIQ).

---

## 1. Raw File Provenance & Integrity
- **Canonical Raw Path (Immutable):** `data/raw/heart_failure/pakistan_heart_failure.csv` (mirrored from `datasets/pakistan_heart_failure.csv`, both gitignored)
- **File Size:** `13,788 bytes`
- **SHA-256:** `335c390332bfe6714816da530aa08718cac8be4e1444f3988864fe67c9a3a3c6`
- **Dimensions:** `299 rows × 13 columns` (`0` missing cells)
- **Target Distribution (`target`):** `96` positive death events (`32.11%`) / `203` negative (`67.89%`)
- **Sex Distribution (`sex`):** `1` (`194` rows) / `0` (`105` rows) — binary `1 = Male`, `0 = Female` per Chicco & Jurman (2020)

---

## 2. Schema Reconciliation (§3.1 Expected vs Actual CSV)
| Public UCI Documentation Name | Actual Raw CSV Column | Reconciliation & Disposition |
| :--- | :--- | :--- |
| `DEATH_EVENT` | `target` | Mapped directly as binary outcome `y ∈ {0, 1}`. |
| `time` (follow-up days) | `time` (range `4`–`285` days) | **STRICTLY EXCLUDED** via `leakage_deny_list` in deployable models; used only in documented non-deployable simulation. |
| All 11 other predictors | Identical (`age`, `anaemia`, `creatinine_phosphokinase`, `diabetes`, `ejection_fraction`, `high_blood_pressure`, `platelets`, `serum_creatinine`, `serum_sodium`, `sex`, `smoking`) | Retained for deployable inference (`platelets` stored in `kiloplatelets/mL` range). |

---

## 3. Known Traps & Documented Ablations (`reports/metrics/section3_ablations.json`)
1. **Temporal Leakage Trap (`time`):** Patients who die have shorter follow-up days by construction; `time` is unknown at point-of-care presentation.
   - **Deployable CatBoost (11 features, no `time`):** ROC-AUC **`0.7967`** `[0.7368–0.8517]`, Brier `0.1635`, ECE `0.0621`, Accuracy `0.7391`, Sens `0.4271`, Spec `0.8867`.
   - **With-`time` Simulation (`NOT DEPLOYABLE — TEMPORAL LEAKAGE SIMULATION`):** ROC-AUC jumps artificially to **`0.9137`** (`+0.1170` inflation), Brier `0.1095`, Accuracy `0.8528`. Strictly forbidden in production.
2. **Right-Skewed CPK (`creatinine_phosphokinase` skewness = `4.4631`):**
   - Fold-safe `np.log1p(CPK)` ablation left tree ensemble `CatBoost` invariant (`0.7967` vs `0.7967` AUC) and shifted `MLPClassifier` slightly (`0.7132` vs `0.7159`). Raw values retained for tree ensemble clinical interpretability.
3. **Small Sample Size (~96 events):** Kept trees shallow (`depth = 4`), zero SMOTE oversampling.
4. **2-Feature Parsimony Baseline (`serum_creatinine` + `ejection_fraction` only):**
   - Achieved ROC-AUC **`0.7809`** `[0.7190–0.8360]`, Brier **`0.1613`**, ECE `0.0605`, confirming Chicco & Jurman (2020) that these two cardiorenal markers carry nearly all predictive signal.

---

## 4. Clinical Expectations Audit (`§6 P7.6`)
- ↑ `serum_creatinine` ⇒ ↑ risk (**Observed Spearman $\rho = +0.9782$ — PASS**)
- ↓ `ejection_fraction` ⇒ ↑ risk (**Observed Spearman $\rho = -0.7985$ — PASS**)
- ↑ `age` ⇒ ↑ risk (**Observed Spearman $\rho = +0.9313$ — PASS**)
- ↓ `serum_sodium` ⇒ ↑ risk (**Observed Spearman $\rho = -0.7898$ — PASS**)
