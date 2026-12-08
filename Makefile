# Makefile for Interpretable-CDSS (CPU-Only Research Prototype, §4)
PYTHON ?= python

.PHONY: setup data train explain evaluate app test check docs docs-check ui exe all clean

setup:
	$(PYTHON) -m pip install -e ".[dev]"

data:
	$(PYTHON) -m src.data.profiling
	$(PYTHON) -c "import sys; sys.path.insert(0, 'src'); from cdss.data.leakage_audit import run_all_leakage_audits; run_all_leakage_audits()"
	$(PYTHON) -m src.models.section3_ablations
	$(PYTHON) -m src.models.ed_triage_audit

train:
	$(PYTHON) -m src.models.train
	$(PYTHON) -m src.models.plug_in_audits
	$(PYTHON) -c "import sys; sys.path.insert(0, 'src'); from cdss.models.train import run_p5_training; run_p5_training()"

explain:
	$(PYTHON) -m src.models.plug_in_audits
	$(PYTHON) -c "import sys; sys.path.insert(0, 'src'); from cdss.explain.p7_runner import run_p7_explainability_suite; run_p7_explainability_suite()"

evaluate:
	$(PYTHON) -m src.models.section3_ablations
	$(PYTHON) -m src.models.ed_triage_audit
	$(PYTHON) -c "import sys; sys.path.insert(0, 'src'); from cdss.eval.ablations import run_all_p6_ablations; from cdss.eval.reporting import export_all_p5_p6_tables_and_figures; run_all_p6_ablations(); export_all_p5_p6_tables_and_figures()"

app:
	uvicorn ml_pipeline.server:app --host 127.0.0.1 --port 8000

test:
	$(PYTHON) -m pytest tests/ --cov=src/cdss --cov-report=term-missing

check:
	$(PYTHON) -m ruff check src tests ml_pipeline scripts tools desktop
	$(PYTHON) -m black --check src/cdss desktop tests/test_cdss_package.py tests/test_p0_p3_gates.py tests/test_p4_to_p6_gates.py tests/test_p7_explainability.py tests/test_p8_p9_governance.py
	$(PYTHON) -m mypy src desktop --ignore-missing-imports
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
