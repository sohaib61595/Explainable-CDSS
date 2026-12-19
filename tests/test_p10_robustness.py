"""Phase P10 robustness, unit-error injection, prior-shift & model spread tests (`tests/test_p10_robustness.py`)."""

import csv
import json
from pathlib import Path

from cdss.data.schema import detect_unit_suspicion
from cdss.eval.robustness import (
    evaluate_p10_diabetes_prior_shift,
    evaluate_p10_unit_error_injection,
    export_p10_cross_model_and_seed_sensitivity,
    export_p10_limitations_table,
)

BASE_DIR = Path(__file__).resolve().parents[1]


def test_p10_unit_error_injection_and_suspicion_detector(tmp_path: Path):
    """Verify creatinine mg/dL<->umol/L and C<->F injections are caught by compliance or suspicion checks."""
    rows = evaluate_p10_unit_error_injection(out_tables_dir=tmp_path)
    assert len(rows) >= 6
    assert all(r["caught_by_safety_layer"] is True for r in rows)

    susp = detect_unit_suspicion({"creatinine": 24.0, "temperature": 37.2, "platelets": 240.0})
    assert len(susp) == 3


def test_p10_diabetes_prior_shift_reduces_calibration_in_large_error(tmp_path: Path):
    """Verify Bayes prior-shift adjustment improves Diabetes calibration at 5% & 10% prevalence."""
    rows = evaluate_p10_diabetes_prior_shift(
        target_prevalences=(0.05, 0.10),
        out_tables_dir=tmp_path,
        out_figures_dir=tmp_path,
    )
    for prev in (5.0, 10.0):
        unadj = next(
            r for r in rows if r["target_prevalence_pct"] == prev and r["strategy"].startswith("Unadjusted")
        )
        adj = next(
            r for r in rows if r["target_prevalence_pct"] == prev and r["strategy"].startswith("Prior-Shift")
        )
        assert adj["calibration_in_the_large_abs_err"] < unadj["calibration_in_the_large_abs_err"]
        assert adj["weighted_brier_score"] < unadj["weighted_brier_score"]


def test_p10_cross_model_spread_and_limitations(tmp_path: Path):
    """Verify cross-seed spread and 7-row limitations table export cleanly."""
    spread = export_p10_cross_model_and_seed_sensitivity(out_tables_dir=tmp_path)
    lims = export_p10_limitations_table(out_tables_dir=tmp_path)
    assert len(spread) == 37
    assert any("SYNTHETIC" in r["dataset_key"] for r in spread)
    assert len(lims) == 7
    assert (tmp_path / "robustness_model_family_spread.csv").exists()
    assert (tmp_path / "robustness_limitations.csv").exists()


def test_p10_generated_robustness_tables_and_figures_exist():
    """Assert P10 summary JSON, robustness_*.csv tables, and figures exist cleanly on disk."""
    sum_path = BASE_DIR / "reports" / "metrics" / "p10_robustness_summary.json"
    assert sum_path.exists()
    summary = json.loads(sum_path.read_text(encoding="utf-8"))
    assert summary["unit_errors_caught_count"] == summary["unit_error_scenarios_tested"]
    assert summary["mcar_50pct_compliance_block_pct"] >= 40.0

    # Verify deterministic strict >50% compliance threshold (5+ missing of 9 core fields -> blocked)
    from src.data.missingness import check_data_compliance

    assert check_data_compliance({"age": 55, "sys": 120, "dia": 80, "hr": 75})["compliant"] is False

    for tbl_rel in summary["generated_tables"]:
        p = BASE_DIR / tbl_rel
        assert p.exists() and p.stat().st_size > 100
        with p.open("r", encoding="utf-8") as handle:
            rows = list(csv.DictReader(handle))
            assert len(rows) > 0

    for fig_rel in summary["generated_figures"]:
        img = BASE_DIR / fig_rel
        assert img.exists() and img.stat().st_size > 5000
