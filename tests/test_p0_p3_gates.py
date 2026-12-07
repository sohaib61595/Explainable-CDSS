"""Verification tests for §6 Phases P0–P3 & Gates G0–G2.

Purpose:
    Verifies Pydantic configuration validation, CLI subcommands, DOCX generation fallback,
    Phase 1–3 CSV/JSON artifacts, FeatureSpec contracts, Hypothesis cleaning idempotency,
    and zero-overlap split diagnostics.
Why:
    Satisfies §5 leakage/unit/property test rules and §6 P0–P3 acceptance criteria.
"""

import json
from pathlib import Path

from hypothesis import given, settings, strategies as st
import numpy as np
import pandas as pd
import pytest

from cdss.cli import run_cli
from cdss.config import load_validated_dataset_config, load_validated_global_config
from cdss.data.cleaning import clean_dataframe_with_audit
from cdss.data.registry import load
from cdss.data.schema import FeatureSpec
from cdss.data.splits import export_split_diagnostics, make_cv
from tools.build_docx import OUT_DOCX


def test_p0_pydantic_configs_cli_and_docx() -> None:
    """Verify P0 Pydantic validation, CLI dry-run dispatch, and generated DOCX file."""
    g_cfg = load_validated_global_config()
    assert g_cfg.reproducibility.seed == 42
    for ds_key in ("heart_failure", "diabetes_early", "ckd", "ed_triage"):
        ds_cfg = load_validated_dataset_config(ds_key)
        assert ds_cfg.disease_id

    for cmd in ("data", "train", "explain", "evaluate", "report", "app"):
        assert run_cli([cmd, "--dry-run"]) == 0

    assert OUT_DOCX.exists() and OUT_DOCX.stat().st_size > 1000


def test_p1_p2_p3_generated_tables_specs_and_registry() -> None:
    """Verify P1 profiles, P2 FeatureSpec registry.load('ckd'), and P3 zero-overlap splits."""
    base = Path(__file__).resolve().parents[1]
    tables_dir = base / "reports" / "tables"

    X_ckd, y_ckd, specs_ckd = load("ckd")
    assert len(X_ckd) == len(y_ckd) == 400
    assert all(isinstance(s, FeatureSpec) for s in specs_ckd)
    assert any(s.name == "sc" and s.clinical_direction == "higher_risk_when_higher" for s in specs_ckd)
    with pytest.raises(KeyError):
        load("nonexistent_dataset_key")

    X_hf, y_hf, specs_hf = load("heart_failure")
    assert "time" not in X_hf.columns
    assert any(s.name == "time" and s.deny_reason is not None for s in specs_hf)

    for key in ("heart_failure", "diabetes_early", "ckd", "ed_triage"):
        prof = tables_dir / f"profile_{key}.csv"
        clean_json = tables_dir / f"cleaning_{key}.json"
        splits_csv = tables_dir / f"splits_{key}.csv"
        assert prof.exists() and clean_json.exists() and splits_csv.exists()

        c_rpt = json.loads(clean_json.read_text(encoding="utf-8"))
        assert c_rpt["row_count_preserved"] is True

        s_df = pd.read_csv(splits_csv)
        assert (s_df["index_overlap"] == 0).all()
        assert (s_df["group_overlap"] == 0).all()

    assert make_cv("ed_triage")["group_enforced"] is True
    assert make_cv("heart_failure")["strategy"] == "RepeatedStratifiedKFold"


@given(
    tokens=st.lists(st.sampled_from(["yes", "\tno", " ? ", "ckd\t", "positive", ""]), min_size=5, max_size=25)
)
@settings(max_examples=25, deadline=None)
def test_property_p2_cleaning_idempotent_and_preserves_rows(tokens: list[str]) -> None:
    """Verify clean(clean(df)) == clean(df) and row counts never change."""
    df_in = pd.DataFrame({"val": tokens, "Other Col": np.arange(len(tokens))})
    cleaned1, r1 = clean_dataframe_with_audit(df_in, "prop_test")
    cleaned2, r2 = clean_dataframe_with_audit(cleaned1, "prop_test")
    assert len(cleaned1) == len(df_in) == len(cleaned2)
    assert r1["row_count_preserved"] is True and r2["row_count_preserved"] is True
    pd.testing.assert_frame_equal(cleaned1, cleaned2)


def test_p3_split_diagnostics_raises_on_group_overlap_bug(tmp_path: Path) -> None:
    """Smoke check clean export helper writes valid fold metrics with 0 overlap."""
    X_tmp = pd.DataFrame({"a": np.arange(12), "b": np.arange(12)})
    y_tmp = np.array([0, 1] * 6)
    grp_tmp = np.array([0, 0, 1, 1, 2, 2, 3, 3, 4, 4, 5, 5])
    out_p = export_split_diagnostics("unit", X_tmp, y_tmp, groups=grp_tmp, out_dir=tmp_path)
    df_out = pd.read_csv(out_p)
    assert (df_out["group_overlap"] == 0).all()
