# CarePath CDSS — hosted deployment (Vercel frontend + Docker backend)

Architecture:

- **Frontend:** React app (`react_app/`) on Vercel — https://explainable-cdss.vercel.app
- **Backend:** FastAPI (`ml_pipeline/server.py`) in Docker (`Dockerfile.backend`)
  on a container host (Render / Railway / Hugging Face Spaces).
- The frontend calls same-origin `/api/...`; Vercel rewrites proxy those
  requests to the backend, so no CORS setup is needed for the browser
  (`CDSS_CORS_ORIGINS` is still set for direct API access).

## Backend environment variables

| Variable | Required | Notes |
|---|---|---|
| `CDSS_ADMIN_PASSWORD` | yes | ≥10 chars. Seeds `admin@carepath.local` on first launch. No default exists. |
| `CDSS_CLINICIAN_PASSWORD` | yes | ≥10 chars. Seeds `clinician@carepath.local` on first launch. |
| `CDSS_CORS_ORIGINS` | yes | `https://explainable-cdss.vercel.app` |
| `CDSS_DATA_DIR` | recommended | Persistent volume path (e.g. `/data`) for patient/clinician stores + audit log. Without a volume these reset on restart/redeploy. |
| `PORT` | host-injected | Defaults to 8000. |

## Model files (required for real predictions)

Trained pipelines are gitignored and **not** in this repo. Without them the
backend runs and login/patients/metrics work, but `/api/predict` returns the
safe-fallback state. To enable real inference, place these files in `models/`
before building the image (or mount them):

- `chronic_kidney_disease_pipeline.joblib` + `_surrogate.joblib`
- `early_stage_diabetes_pipeline.joblib` + `_surrogate.joblib`
- `pakistan_heart_failure_pipeline.joblib` + `_surrogate.joblib`
- `triage_acuity_pipeline.joblib` + `_surrogate.joblib`

## Host notes (checked 2027-01-02)

- **Render free:** Docker web service, 512 MB RAM / 0.1 CPU, sleeps after
  15 min idle (~1 min wake), no persistent disk. `render.yaml` is included.
  512 MB is tight for pandas/scikit-learn/SHAP — watch for OOM restarts.
- **Railway free:** $5 usage/month, up to 0.5 GB RAM / 1 vCPU per service,
  0.5 GB volume (mount at `/data`, set `CDSS_DATA_DIR=/data`), sleeps when idle.
- **Hugging Face Spaces:** Docker Spaces now require PRO ($9/mo); CPU Basic
  gives 2 vCPU / 16 GB RAM, the most comfortable fit, disk is ephemeral.
  Space must listen on port 7860 (`PORT=7860`).

## Wiring the frontend

After the backend URL is known, add rewrites to the Vercel project
(`react_app/vercel.json` if the project root is `react_app/`):

```json
{
  "rewrites": [
    { "source": "/api/(.*)", "destination": "https://<backend-host>/api/$1" },
    { "source": "/figures/(.*)", "destination": "https://<backend-host>/figures/$1" }
  ]
}
```

Then deploy the frontend from the same branch as the backend
(`deploy/docker-backend`, which includes the server-side auth UI from
`fix/security-auth`) so login matches the backend API.

## Verify

1. `GET https://<backend-host>/api/health` → `{"status":"healthy",...}`
2. `GET https://explainable-cdss.vercel.app/api/health` → same, via rewrite
3. Log in on the Vercel site as admin/clinician with the seeded passwords.
4. Run a prediction: with model files present it returns probabilities +
   TreeSHAP; without them it must show the safe-fallback banner, not numbers.
