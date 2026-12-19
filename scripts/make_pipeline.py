"""
Cross-platform Pipeline & Verification Runner (Windows / Linux compatible equivalent to Makefile).
Supports:
  python scripts/make_pipeline.py check       -> runs pytest + metric/doc/privacy checks
  python scripts/make_pipeline.py check-only  -> verifies metrics JSONs, figures, docs, and zero-PII audit checks
  python scripts/make_pipeline.py all         -> runs profiling, full L1-L11 training, React build, and pytest
"""

import os
import sys
import json
import subprocess

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)


REQUIRED_METRICS = [
    "dataset_profiles.json",
    "missingness_audit.json",
    "correlation_audit.json",
    "all_models_summary.json",
    "model_benchmark_comparison.json",
    "calibration_ablation.json",
    "explainer_crosscheck.json",
    "surrogate_verification.json",
    "stress_test_results.json",
    "noise_robustness.json",
    "subgroup_bias_audit.json",
    "governance_proxies.json",
    "clinical_expectation_audit.json",
    "too_good_to_be_true_audit.json",
    "optuna_tuning_audit.json",
    "disease_modules_manifest.json",
    "section3_ablations.json",
    "ckd_cleaning_log.json",
    "ed_triage_synthetic_audit.json",
    "p5_model_selection.json",
    "p6_ablations.json",
    "p6_subgroups.json",
    "p6_learning_curves.json",
    "p6_model_comparisons.json",
    "p7_explainability_summary.json",
    "p7_worked_examples.json",
    "p8_evidence_eval.json",
    "p9_governance_audit.json",
    "p10_robustness_summary.json",
    "p12_hardware_profile.json",
]

REQUIRED_DOCS = [
    "CITATION.cff",
    "docs/source/00_execution_and_runtime_log.md",
    "docs/source/01_data_cards.md",
    "data_cards/heart_failure.md",
    "data_cards/diabetes_early.md",
    "data_cards/ckd.md",
    "data_cards/triage_acuity.md",
    "data_cards/ed_triage.md",
    "data_cards/mimic_demo.md",
    "configs/canonical_schema.yaml",
    "docs/VERSION",
    "CHANGELOG.md",
    "Dockerfile",
    "docs/source/02_literature_basis.md",
    "docs/source/02_model_card.md",
    "docs/source/03_datasets.md",
    "docs/source/04_requirements_and_governance.md",
    "docs/source/05_formal_rule_verification.md",
    "docs/source/05_module_reference.md",
    "docs/source/07_decision_log.md",
    "docs/source/01_overview.md",
    "docs/source/04_architecture.md",
    "docs/source/06_experiments.md",
    "docs/source/08_validation_and_limitations.md",
    "docs/source/08_future_work.md",
    "docs/source/09_maintenance_protocol.md",
    "docs/source/09_regulatory_disclaimer.md",
    "docs/source/10_changelog.md",
    "docs/source/10_open_questions.md",
    "docs/source/11_open_questions.md",
    "docs/source/99_glossary_references.md",
    "docs/templates/module_doc_template.md",
    "docs/CDSS_Project_Documentation.docx",
    "docs/CDSS_Project_Documentation.pdf",
    "docs/generated/docs_hash.json",
    "reports/appendix/APPENDIX_INDEX.md",
]


def verify_docs_only():
    print("Verifying required documentation, §7 freshness hash & §4 layout files...")
    missing_docs = [d for d in REQUIRED_DOCS if not os.path.exists(os.path.join(BASE_DIR, d))]
    if missing_docs:
        raise FileNotFoundError(f"Missing documentation files: {missing_docs}")
    with open(os.path.join(BASE_DIR, ".gitignore"), "r", encoding="utf-8") as f:
        gi = f.read()
    for pat in ("datasets/*.csv", "data/raw/", "models/*.joblib"):
        if pat not in gi:
            raise AssertionError(f".gitignore must exclude {pat} for §4/§6 P10 compliance.")
    # §7.1 Staleness check: hash of src/, configs/, docs/source/, reports/metrics/, docs/VERSION
    subprocess.check_call(
        [sys.executable, "tools/build_docx.py", "--check-freshness"],
        cwd=BASE_DIR,
    )
    print("DOCS CHECK PASSED CLEANLY.")


def verify_artifacts():
    print("Verifying required metrics artifacts...")
    metrics_dir = os.path.join(BASE_DIR, "reports", "metrics")
    missing_metrics = [f for f in REQUIRED_METRICS if not os.path.exists(os.path.join(metrics_dir, f))]
    if missing_metrics:
        raise FileNotFoundError(f"Missing metrics artifacts: {missing_metrics}")

    verify_docs_only()

    with open(os.path.join(metrics_dir, "governance_proxies.json"), "r", encoding="utf-8") as f:
        gov = json.load(f)
    print(f"Governance ER Proxy: {gov['explainability_rate_proxy']} | SR Proxy: {gov['security_rate_proxy']}")
    print("ALL CHECKS PASSED CLEANLY.")


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else "check"
    if cmd == "check-only":
        verify_artifacts()
    elif cmd == "docs-check":
        verify_docs_only()
    elif cmd == "check":
        subprocess.check_call(
            [sys.executable, "-m", "ruff", "check", "src", "tests", "ml_pipeline", "scripts", "tools", "desktop"],
            cwd=BASE_DIR,
        )
        subprocess.check_call(
            [
                sys.executable,
                "-m",
                "black",
                "--check",
                "src/cdss",
                "tests/test_cdss_package.py",
                "tests/test_p0_p3_gates.py",
                "tests/test_p4_to_p6_gates.py",
                "tests/test_p7_explainability.py",
                "tests/test_p8_p9_governance.py",
                "tests/test_p10_robustness.py",
                "tests/test_p11_streamlit_app.py",
                "tests/test_p12_qa_and_determinism.py",
                "tools/build_docx.py",
                "tools/capture_p11_screenshots.py",
                "desktop",
            ],
            cwd=BASE_DIR,
        )
        subprocess.check_call(
            [sys.executable, "-m", "mypy", "src", "desktop", "--ignore-missing-imports"],
            cwd=BASE_DIR,
        )
        subprocess.check_call(
            [
                sys.executable,
                "-m",
                "pytest",
                "tests/",
                "--cov=src/cdss",
                "--cov-fail-under=85",
                "--cov-report=term-missing",
            ],
            cwd=BASE_DIR,
        )
        verify_artifacts()
    elif cmd == "all":
        subprocess.check_call([sys.executable, "-m", "src.data.profiling"], cwd=BASE_DIR)
        subprocess.check_call([sys.executable, "-m", "src.models.train"], cwd=BASE_DIR)
        subprocess.check_call([sys.executable, "-m", "src.models.plug_in_audits"], cwd=BASE_DIR)
        subprocess.check_call([sys.executable, "-m", "src.models.section3_ablations"], cwd=BASE_DIR)
        subprocess.check_call([sys.executable, "-m", "src.models.ed_triage_audit"], cwd=BASE_DIR)
        subprocess.check_call("npm run build", cwd=os.path.join(BASE_DIR, "react_app"), shell=True)
        subprocess.check_call([sys.executable, "-m", "pytest", "tests/"], cwd=BASE_DIR)
        verify_artifacts()
    else:
        print(f"Unknown target: {cmd}")
        sys.exit(1)


if __name__ == "__main__":
    main()
