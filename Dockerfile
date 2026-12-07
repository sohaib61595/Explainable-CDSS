# CPU-Only Container Image for Interpretable-CDSS Research Prototype (§4)
# Runs strictly without GPU/CUDA dependencies. Defaults to FastAPI + React UI (with optional Streamlit fallback).
FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=8000

WORKDIR /app

COPY pyproject.toml README.md ./
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir .

COPY configs/ ./configs/
COPY src/ ./src/
COPY ml_pipeline/ ./ml_pipeline/
COPY models/ ./models/
COPY reports/ ./reports/
COPY docs/ ./docs/
COPY data_cards/ ./data_cards/
COPY react_app/dist/ ./react_app/dist/

EXPOSE 8000
CMD ["uvicorn", "ml_pipeline.server:app", "--host", "0.0.0.0", "--port", "8000"]
