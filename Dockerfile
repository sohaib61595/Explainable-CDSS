# CPU-Only Container Image for Interpretable-CDSS Research Prototype (§4, §6 P12)
# Runs strictly without GPU/CUDA dependencies.
# Exposes BOTH:
#   - Port 8501: P11 9-page Streamlit clinician workspace (`make docker-run`)
#   - Port 8000: FastAPI + React SPA backend/desktop server (override CMD)
FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    STREAMLIT_SERVER_HEADLESS=true \
    STREAMLIT_BROWSER_GATHER_USAGE_STATS=false \
    PORT=8501

WORKDIR /app

COPY pyproject.toml README.md CITATION.cff ./
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir ".[streamlit_alt]"

COPY configs/ ./configs/
COPY src/ ./src/
COPY ml_pipeline/ ./ml_pipeline/
COPY models/ ./models/
COPY reports/ ./reports/
COPY docs/ ./docs/
COPY data_cards/ ./data_cards/
COPY react_app/dist/ ./react_app/dist/

EXPOSE 8501 8000
CMD ["streamlit", "run", "src/cdss/app/streamlit_app.py", "--server.port=8501", "--server.address=0.0.0.0"]
