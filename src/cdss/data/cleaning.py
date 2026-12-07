"""Stateless deterministic cleaning utilities & rule count logger (`cdss.data.cleaning`, §3.3, §6 P2).

Purpose:
    Applies idempotent string, tab/whitespace, missing-token, and numeric coercion cleaning while
    recording deterministic per-rule substitution counts (`reports/tables/cleaning_<key>.json`).
Why:
    Enforces Operating Rule #3 & §6 P2 (logged deterministic cleaning that never silently drops rows).
"""

import json
from pathlib import Path
import re
from typing import Any, Dict, Optional, Tuple

import numpy as np
import pandas as pd

from cdss.config import PROJECT_ROOT


def normalize_cell_token(val: Any) -> Any:
    """Strip whitespace, stray tabs/newlines, and coerce missing tokens (`?`, `nan`, `null`) to `np.nan`.

    Purpose:
        Deterministically cleans string-corrupted cells such as CKD `'\\tno'` and `'ckd\\t'`.
    Why:
        Required by §3.3a deterministic substitution logging without fitting on test folds.

    Args:
        val: Raw scalar cell value from CSV ingestion.

    Returns:
        Cleaned lower-case string or `np.nan`.

    Raises:
        None.

    Example:
        >>> normalize_cell_token("\\tno ")
        'no'
    """
    if pd.isna(val):
        return np.nan
    s = str(val).strip().lower()
    s = re.sub(r"[\t\r\n]", "", s)
    if s in {"", "?", "nan", "none", "null"}:
        return np.nan
    return s


def normalize_column_names(df: pd.DataFrame) -> Tuple[pd.DataFrame, int]:
    """Return a copy of `df` with stripped snake_case column names and count renamed headers.

    Purpose:
        Enforces uniform snake_case predictor naming across heterogeneous raw CSV exports (§3.2).
    Why:
        Prevents column mismatch across adapters and canonical harmonisation.

    Args:
        df: Raw dataframe loaded from CSV.

    Returns:
        Tuple of `(renamed_df, number_of_headers_changed)`.

    Raises:
        None.

    Example:
        >>> out_df, n = normalize_column_names(pd.DataFrame({"sudden weight loss": [1]}))
    """
    copy_df = df.copy()
    new_cols = [re.sub(r"\s+", "_", str(c).strip().lower()) for c in copy_df.columns]
    n_changed = sum(1 for a, b in zip(copy_df.columns, new_cols) if str(a) != b)
    copy_df.columns = new_cols
    return copy_df, n_changed


def clean_dataframe_with_audit(
    df_raw: pd.DataFrame, dataset_key: str, save_json: bool = False, out_dir: Optional[Path] = None
) -> Tuple[pd.DataFrame, Dict[str, Any]]:
    """Deterministically sanitize string cells, preserve row counts, and emit a cleaning audit report (§6 P2).

    Purpose:
        Ensures cleaning transforms are idempotent (`clean(clean(x)) == clean(x)`), row-count-preserving,
        and quantitatively logged.
    Why:
        Required by §6 P2 (`cleaning.py` + `reports/tables/cleaning_<key>.json`).

    Args:
        df_raw: Unmodified dataframe loaded directly from CSV.
        dataset_key: Short dataset key (`heart_failure`, `diabetes_early`, `ckd`, `ed_triage`).
        save_json: Whether to persist JSON report to `reports/tables/cleaning_<key>.json`.
        out_dir: Optional output directory override.

    Returns:
        Tuple of `(cleaned_df, audit_report_dict)`.

    Raises:
        None.

    Example:
        >>> df_c, rpt = clean_dataframe_with_audit(pd.DataFrame({"a": ["\\tNo", "?"]}), "demo")
    """
    df_norm, n_headers_renamed = normalize_column_names(df_raw)
    tab_ws_count = 0
    missing_tok_count = 0
    yes_no_count = 0

    for col in df_norm.columns:
        if df_norm[col].dtype == object or str(df_norm[col].dtype).startswith("str"):
            cleaned_vals = []
            for v in df_norm[col].tolist():
                if not pd.isna(v):
                    raw_s = str(v)
                    if re.search(r"[\t\r\n]", raw_s) or raw_s != raw_s.strip():
                        tab_ws_count += 1
                nv = normalize_cell_token(v)
                if pd.isna(nv) and not pd.isna(v) and str(v).strip() != "":
                    missing_tok_count += 1
                if nv in {"yes", "no"}:
                    yes_no_count += 1
                cleaned_vals.append(nv)
            df_norm[col] = cleaned_vals

    report: Dict[str, Any] = {
        "dataset_key": dataset_key,
        "rows_in": int(len(df_raw)),
        "rows_out": int(len(df_norm)),
        "row_count_preserved": len(df_raw) == len(df_norm),
        "exact_duplicate_rows": int(df_norm.duplicated().sum()),
        "rules_applied": {
            "headers_normalized": int(n_headers_renamed),
            "whitespace_or_tab_trimmed": int(tab_ws_count),
            "missing_token_coerced_to_nan": int(missing_tok_count),
            "yes_no_tokens_detected": int(yes_no_count),
        },
    }

    if save_json:
        target_dir = (PROJECT_ROOT / "reports" / "tables") if out_dir is None else out_dir
        target_dir.mkdir(parents=True, exist_ok=True)
        out_path = target_dir / f"cleaning_{dataset_key}.json"
        out_path.write_text(json.dumps(report, indent=2), encoding="utf-8")

    return df_norm, report
