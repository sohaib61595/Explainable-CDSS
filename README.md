# Interpretable-CDSS: Offline CPU-Only Research Prototype (`v1.0.0` Docs / `v2.5.1` Runtime Bundles)

An offline, CPU-only, leakage-free clinical decision support system engineered for primary care & Basic Health Units (BHUs) without GPUs, cloud dependencies, or paid APIs. Traced end-to-end across Chapter 2 Literature Findings **L1–L11** ([`docs/source/08_future_work.md`](docs/source/08_future_work.md)).

> [!CAUTION]
> **RESEARCH PROTOTYPE ONLY — NOT A CERTIFIED MEDICAL DEVICE (§9)**  
> This software is an experimental academic prototype. It makes **no treatment recommendations** and no autonomous diagnostic claims. Only Heart Failure (`n = 299`, Faisalabad 2015) is Pakistani data; Early-Stage Diabetes is from Sylhet, Bangladesh, CKD is from Apollo Hospitals, Tamil Nadu, India, and the 4,000-row ED triage table is a **SYNTHETIC/AUGMENTED** expansion of 222 MIMIC-IV-ED demo stays (`NEVER` cited as clinical efficacy).

---

## 1. Quick Start (≤ 10 Commands)

```powershell
# 0. First run only: create accounts (no default passwords exist).
#    Set strong passwords (>=10 chars) before first launch; accounts are
#    seeded into gitignored data/interim/clinicians_store.json.
$env:CDSS_ADMIN_PASSWORD = "<choose-a-strong-admin-password>"
$env:CDSS_CLINICIAN_PASSWORD = "<choose-a-strong-clinician-password>"
# Optional ID overrides: CDSS_ADMIN_ID / CDSS_CLINICIAN_ID
# (defaults: admin@carepath.local / clinician@carepath.local)

# 1. Install package + Streamlit + dev tooling
pip install -e ".[streamlit_alt,dev]"

# 2. Validate config & inspect registered disjoint datasets
python -m cdss.cli check-config

# 3. Launch P11 9-page offline Streamlit clinician workspace (http://127.0.0.1:8501)
python -m streamlit run src/cdss/app/streamlit_app.py --server.port 8501

# 4. Run full QA verification suite (ruff, black, mypy, pytest >= 85% coverage, docs/artifact checks)
python scripts/make_pipeline.py check

# 5. Export FYP handover appendix CSVs/PNGs + hardware profile
python -m cdss.cli report

# 6. Build living documentation DOCX + PDF submission copy
python tools/build_docx.py

# 7. (Alternative) Launch FastAPI + React desktop API server (port 8000)
uvicorn ml_pipeline.server:app --host 127.0.0.1 --port 8000

# 8. (Optional) CPU-only Docker container (requires Docker CLI; not installed on build host)
docker build -t interpretable-cdss:1.0.0 .
docker run --rm -p 8501:8501 -p 8000:8000 interpretable-cdss:1.0.0
```

- **Windows Standalone Desktop App (`.exe`):** [`Interpretable-CDSS.exe`](Interpretable-CDSS.exe) (single-file launcher right in the project root — Edge WebView2 + embedded FastAPI server; run `make exe` to regenerate via `dist/Interpretable-CDSS.exe`). Rebuilding `react_app/` (`npm run build`) updates the UI **instantly** on the next `.exe` launch via live-first resolution (`_resolve_live_or_bundled`), while keeping a fresh bundled copy inside the `.exe` for standalone USB/offline use.
- **GNU `Makefile` Targets:** `setup`, `data`, `train`, `explain`, `evaluate`, `app`, `streamlit-app`, `test`, `test-int`, `check`, `docs`, `docs-check`, `ui`, `exe`, `docker-build`, `docker-run`, `all`.

---

## 2. Verified Empirical Performance & Hardware Profile

- **Build Host Hardware Profile (`reports/metrics/p12_hardware_profile.json`):** `Windows-11-10.0.26300-SP0`, `AMD64 Family 25 Model 80 Stepping 0, AuthenticAMD`, `12` logical CPUs, **`7.41` GB RAM**, Python `3.13.14`, process RSS `~169.7 MB` at idle import, **`gpu_required: false`**.
- **Environment Tooling Note:** `docker`, `libreoffice`/`soffice`, and `pandoc` CLIs are absent on the Windows build host; DOCX builds via `python-docx` and PDF export falls back automatically to MS Word COM (`ExportAsFixedFormat`).
- **Pre-Selected P5 Nested-CV / 1-SE Bundles (`models/<key>/v2.5.1/`, `D-018`):**
  - `heart_failure` (`n = 299`, Faisalabad 2015, no `time` leak): `rf` (`log_loss 0.5043`, `AUC 0.7973`)
  - `diabetes_early` (`n = 520`, Sylhet Bangladesh, GroupKFold): `catboost` (`log_loss 0.2214`, `AUC 0.9708`; prior-shift adjustable)
  - `ckd` (`n = 400`, Apollo India, circularity caveat): `lr_l1` (`log_loss 0.0058`, `AUC 1.0000`)
  - `ed_triage` `[SYNTHETIC]` (`4,000` expanded from `222` MIMIC-IV-ED stays): `xgb` (`log_loss 0.4233`, `AUC 0.8913 [SYNTHETIC]`)
- **Governance Proxies (`L7`):** Project-defined `ER` / `SR` proxies audited in `reports/metrics/p9_governance_audit.json` & `reports/metrics/governance_proxies.json`.

---

## 3. Dataset Licenses & Citation (`CITATION.cff`)

See [`CITATION.cff`](CITATION.cff) for software citation metadata and dataset attribution:
- **Heart Failure (UCI #519):** `CC-BY-4.0` (Chicco & Jurman, 2020; Faisalabad, Pakistan).
- **Early-Stage Diabetes (UCI #529):** `CC-BY-4.0` (Sylhet Diabetes Hospital, Bangladesh).
- **Chronic Kidney Disease (UCI #336):** `CC-BY-4.0` (Apollo Hospitals, Tamil Nadu, India).
- **MIMIC-IV / MIMIC-IV-ED Demo:** `ODbL-1.0` (US hospital demo; 4,000-row ED file is synthetic/augmented — pipeline & latency test only).

*Raw data files and trained binary model weights are excluded from git via `.gitignore`; reproduce locally via `Makefile` / `scripts/make_pipeline.py`.*

---

## 4. Key Documentation & FYP Handover (`docs/source/`, `reports/appendix/`)

- [`reports/appendix/APPENDIX_INDEX.md`](reports/appendix/APPENDIX_INDEX.md) — Curated CSV tables + PNG figures drop-in guide for FYP chapters.
- [`docs/source/00_execution_and_runtime_log.md`](docs/source/00_execution_and_runtime_log.md) — Chronological execution & failure/fix log.
- [`docs/source/02_literature_basis.md`](docs/source/02_literature_basis.md) — Literature Review basis (`L1`–`L11`).
- [`docs/source/04_requirements_and_governance.md`](docs/source/04_requirements_and_governance.md) — GORE goals, Fault Tree, FIXAIH checklist, ER/SR proxies.
- [`docs/source/05_module_reference.md`](docs/source/05_module_reference.md) — Full `P0`–`P13` status table & `src/cdss/` inventory.
- [`docs/source/07_decision_log.md`](docs/source/07_decision_log.md) — `ADR-001`–`ADR-007` & Decisions `D-001`–`D-022`.
- [`docs/source/08_future_work.md`](docs/source/08_future_work.md) — End-to-end traceability matrix & Future Work roadmap.
- [`docs/source/09_regulatory_disclaimer.md`](docs/source/09_regulatory_disclaimer.md) & [`docs/source/10_open_questions.md`](docs/source/10_open_questions.md) — §9 disclaimer & `TODO-VERIFY` items.
