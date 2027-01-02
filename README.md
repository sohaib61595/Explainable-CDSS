# Interpretable-CDSS (CarePath CDSS) — Offline CPU-Only Research Prototype (`v2.5.1`)

An offline, CPU-only, leakage-free clinical decision support system built for primary care & Basic Health Units (BHUs) without GPUs, cloud dependencies, or paid APIs.

> [!CAUTION]
> **RESEARCH PROTOTYPE ONLY — NOT A CERTIFIED MEDICAL DEVICE (§9)**  
> This software is an experimental academic prototype. It makes **no treatment recommendations** and no autonomous diagnostic claims. Only Heart Failure (`n = 299`, Faisalabad 2015) is Pakistani data; Early-Stage Diabetes is from Sylhet, Bangladesh, CKD is from Apollo Hospitals, Tamil Nadu, India, and ED Triage is from Yale-New Haven Health System, USA (Hong et al., 2018, `CC BY 4.0`, `n = 270,814` complete-6-vitals visits).

---

## 1. Quick Start

```powershell
# 0. First run only: configure strong (>=10 char) credentials (no default passwords exist)
$env:CDSS_ADMIN_PASSWORD = "<choose-a-strong-admin-password>"
$env:CDSS_CLINICIAN_PASSWORD = "<choose-a-strong-clinician-password>"
# Optional ID overrides: CDSS_ADMIN_ID / CDSS_CLINICIAN_ID
# (defaults: admin@carepath.local / clinician@carepath.local)

# 1. Install dependencies (including dev + optional Streamlit UI)
pip install -e ".[streamlit_alt,dev]"

# 2. Run FastAPI + built React UI (http://127.0.0.1:8000)
python -m uvicorn ml_pipeline.server:app --host 127.0.0.1 --port 8000

# 3. Run security & API test suite
python -m pytest tests/test_auth_security.py tests/test_api.py tests/test_end_to_end_cdss.py tests/test_p8_p9_governance.py -q

# 4. Rebuild React frontend (live-loaded by Interpretable-CDSS.exe)
cd react_app; npm run build; cd ..

# 5. (Optional) Alternative 9-page Streamlit UI (http://127.0.0.1:8501)
python -m streamlit run src/cdss/app/streamlit_app.py --server.port 8501

# 6. (Optional) Retrain Yale ED triage model (requires local Yale_ED_Triage_Hong2018.parquet)
python -m src.models.train_triage_yale
```

- **Windows Desktop App:** Double-click `Interpretable-CDSS.exe` (single-file Edge WebView2 launcher; local/gitignored).
- **Hosted Deploy:** Frontend on Vercel (`react_app/vercel.json`) proxying `/api/*` and `/figures/*` to Docker backend (`Dockerfile.backend`, `railway.json`, `render.yaml`, `docker-entrypoint.sh`). Required env vars: `CDSS_ADMIN_PASSWORD`, `CDSS_CLINICIAN_PASSWORD`, `CDSS_CORS_ORIGINS`, optional persistent `CDSS_DATA_DIR=/data`.
- **Documentation & Reports:** Stored locally outside this code repository inside the sibling `cdss_docs/` folder (DOCX/PDF reports, data cards, changelog, citation metadata, and report builders).

---

## 2. Deployed Model Bundles (`models/`, `v2.5.1`)

All active `.joblib` pipelines and surrogates are committed directly (`~2.07 MiB` total) so fresh clones and Docker builds run immediately without raw datasets:

- **`heart_failure`** (`n = 299`, Faisalabad, Pakistan, no `time` leak): `CatBoost` (`v1.6.0` anti-overfit tuned)
- **`diabetes_early`** (`n = 520`, Sylhet, Bangladesh, GroupKFold): `XGBoost` (`v1.6.0` anti-overfit tuned; prior-shift adjustable)
- **`ckd`** (`n = 400`, Apollo Hospitals, India, circularity caveat): `LightGBM`
- **`ed_triage` / `triage_acuity`** (`n = 270,814` complete-6-vitals real adult visits, Yale-New Haven ED, Hong et al. 2018, `CC BY 4.0`, MNAR bypass mitigated): `LightGBM` (`5-fold CV AUC = 0.7442`, `gap = +0.0050`, `LL = 0.4839 ×1.01`, `ECE = 0.0116`, `Shuffled AUC = 0.4957`, Leave-One-Site-Out `A/B/C = 0.7155/0.7612/0.7834`, secondary `ED-A` admission AUC `0.7781`).

*Raw datasets (`datasets/*.csv`, `datasets/*.parquet`, `data/raw/`), local stores (`data/interim/`), audit chains (`*.jsonl`), and built `.exe` binaries remain strictly gitignored.*
