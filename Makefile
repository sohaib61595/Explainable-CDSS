# Makefile for Interpretable-CDSS (CPU-Only Research Prototype, §4)
PYTHON ?= python

.PHONY: setup data-profile data train explain evaluate robustness app streamlit-app test test-int lint typecheck check docs docs-check ui exe docker-build docker-run all clean

setup:
	$(PYTHON) -m pip install -e ".[streamlit_alt,dev]"

data-profile:
	$(PYTHON) -m src.data.profiling

data: data-profile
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

robustness:
	$(PYTHON) -c "import sys; sys.path.insert(0, 'src'); from cdss.eval.robustness import run_p10_robustness_suite; run_p10_robustness_suite()"

evaluate:
	$(PYTHON) -m src.models.section3_ablations
	$(PYTHON) -m src.models.ed_triage_audit
	$(PYTHON) -c "import sys; sys.path.insert(0, 'src'); from cdss.eval.ablations import run_all_p6_ablations; from cdss.eval.reporting import export_all_p5_p6_tables_and_figures; from cdss.eval.robustness import run_p10_robustness_suite; run_all_p6_ablations(); export_all_p5_p6_tables_and_figures(); run_p10_robustness_suite()"

app:
	uvicorn ml_pipeline.server:app --host 127.0.0.1 --port 8000

streamlit-app:
	$(PYTHON) -m streamlit run src/cdss/app/streamlit_app.py --server.port 8501

test:
	$(PYTHON) -m pytest tests/ --cov=src/cdss --cov-report=term-missing

test-int:
	$(PYTHON) -m pytest tests/test_p0_p3_gates.py tests/test_p4_to_p6_gates.py tests/test_p7_explainability.py tests/test_p8_p9_governance.py tests/test_p10_robustness.py tests/test_p11_streamlit_app.py tests/test_p12_qa_and_determinism.py tests/test_end_to_end_cdss.py tests/test_api.py -v

lint:
	$(PYTHON) -m ruff check src tests ml_pipeline scripts tools desktop
	$(PYTHON) -m black --check src/cdss desktop tools/build_docx.py tools/capture_p11_screenshots.py tools/export_run_records.py tools/run_doc_worked_examples.py tools/generate_module_reference.py tests/test_cdss_package.py tests/test_p0_p3_gates.py tests/test_p4_to_p6_gates.py tests/test_p7_explainability.py tests/test_p8_p9_governance.py tests/test_p10_robustness.py tests/test_p11_streamlit_app.py tests/test_p12_qa_and_determinism.py

typecheck:
	$(PYTHON) -m mypy src desktop --ignore-missing-imports

check: lint typecheck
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
	$(PYTHON) -c "import shutil; shutil.copy2('dist/Interpretable-CDSS.exe', 'Interpretable-CDSS.exe')"

docker-build:
	docker build -t interpretable-cdss:1.0.0 .

docker-run:
	docker run --rm -p 8501:8501 -p 8000:8000 interpretable-cdss:1.0.0

all: data train ui check docs
	@echo "Reproducible build (all) completed."

clean:
	$(PYTHON) -c "import shutil; [shutil.rmtree(d, ignore_errors=True) for d in ('build', '.pytest_cache', '.ruff_cache', '.mypy_cache')]"
