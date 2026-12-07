# Makefile for Interpretable-CDSS (CPU-Only Research Prototype, §4)
PYTHON ?= python

.PHONY: setup data train explain evaluate app test check docs docs-check ui exe all clean

setup:
	$(PYTHON) -m pip install -e ".[dev]"

data:
	$(PYTHON) -m src.data.profiling
	$(PYTHON) -m src.models.section3_ablations
	$(PYTHON) -m src.models.ed_triage_audit

train:
	$(PYTHON) -m src.models.train
	$(PYTHON) -m src.models.plug_in_audits

explain:
	$(PYTHON) -m src.models.plug_in_audits

evaluate:
	$(PYTHON) -m src.models.section3_ablations
	$(PYTHON) -m src.models.ed_triage_audit

app:
	uvicorn ml_pipeline.server:app --host 127.0.0.1 --port 8000

test:
	$(PYTHON) -m pytest tests/ --cov=src/cdss --cov-report=term-missing

check:
	$(PYTHON) -m ruff check src tests ml_pipeline scripts tools
	$(PYTHON) -m black --check src/cdss tests/test_cdss_package.py
	$(PYTHON) -m mypy src --ignore-missing-imports
	$(PYTHON) -m pytest tests/ --cov=src/cdss --cov-fail-under=85 --cov-report=term-missing
	$(PYTHON) scripts/make_pipeline.py check-only

docs:
	$(PYTHON) tools/build_docx.py

docs-check:
	$(PYTHON) scripts/make_pipeline.py docs-check

ui:
	cd react_app && npm run build

exe: ui
	$(PYTHON) -m PyInstaller --clean --noconfirm Interpretable-CDSS.spec

all: data train ui check docs
	@echo "Reproducible build (all) completed."

clean:
	$(PYTHON) -c "import shutil; [shutil.rmtree(d, ignore_errors=True) for d in ('build', '.pytest_cache', '.ruff_cache', '.mypy_cache')]"
