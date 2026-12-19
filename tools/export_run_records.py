"""Export canonical §7.5 machine-readable experiment records into `reports/metrics/runs/`.

Purpose:
    Converts the 37 executed P5 multi-seed `*_run.json` artifacts plus P6 key ablation runs
    (`hf_with_time [NOT DEPLOYABLE]`, `hf_parsimony_2feat`, `ckd_without_direct_renal`) into the
    exact §7.5 JSON schema consumed by `tools/build_docx.py` to auto-inject Chapter 06 tables.
Why:
    Satisfies §7.5 so every metric quoted in `docs/source/06_experiments.md` and the generated
    `.docx`/`.pdf` traces directly back to a machine-readable JSON run record. Unstored bootstrap
    CIs are explicitly written as `null` (never fabricated).
"""

from __future__ import annotations

import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

BASE_DIR = Path(__file__).resolve().parents[1]
METRICS_DIR = BASE_DIR / "reports" / "metrics"
RUNS_DIR = METRICS_DIR / "runs"

DATASET_META: Dict[str, Dict[str, Any]] = {
    "heart_failure": {
        "task": "DEATH_EVENT",
        "n_rows": 299,
        "n_features": 11,
        "cv": "5x5 repeated stratified nested CV (Platt inner)",
        "synthetic": False,
    },
    "diabetes_early": {
        "task": "class (Positive/Negative)",
        "n_rows": 520,
        "n_features": 16,
        "cv": "5x5 duplicate-group StratifiedGroupKFold nested CV",
        "synthetic": False,
    },
    "ckd": {
        "task": "class (ckd/notckd)",
        "n_rows": 400,
        "n_features": 24,
        "cv": "5x5 repeated stratified nested CV (Platt inner)",
        "synthetic": False,
    },
    "ed_triage": {
        "task": "esi_1_2 (high acuity)",
        "n_rows": 4000,
        "n_features": 9,
        "cv": "5-seed lineage-cluster StratifiedGroupKFold [SYNTHETIC]",
        "synthetic": True,
    },
}


def _git_short_head() -> str:
    try:
        out = subprocess.check_output(
            ["git", "rev-parse", "--short", "HEAD"], cwd=str(BASE_DIR), text=True
        ).strip()
        return out or "unknown"
    except Exception:
        return "unknown"


def _metric_block(
    mean_val: Optional[float],
    ci_pair: Optional[List[float]] = None,
) -> Dict[str, Optional[float]]:
    if mean_val is None:
        return {"mean": None, "ci_low": None, "ci_high": None}
    lo = float(ci_pair[0]) if ci_pair and len(ci_pair) == 2 else None
    hi = float(ci_pair[1]) if ci_pair and len(ci_pair) == 2 else None
    return {
        "mean": round(float(mean_val), 4),
        "ci_low": round(lo, 4) if lo is not None else None,
        "ci_high": round(hi, 4) if hi is not None else None,
    }


def _build_ablation_record(
    *,
    run_id: str,
    dataset: str,
    task: str,
    synthetic: bool,
    model: str,
    ablation: str,
    n_rows: int,
    n_features: int,
    cv: str,
    metrics_dict: Dict[str, Any],
    git_commit: str,
    ts_utc: str,
    deployable: bool,
    notes: str,
) -> Dict[str, Any]:
    return {
        "run_id": run_id,
        "dataset": dataset,
        "task": task,
        "synthetic": synthetic,
        "model": model,
        "ablation": ablation,
        "n_rows": n_rows,
        "n_features": n_features,
        "cv": cv,
        "seeds": [42, 101, 202, 303, 404],
        "metrics": {
            "auroc": _metric_block(metrics_dict.get("roc_auc")),
            "auprc": _metric_block(metrics_dict.get("auprc")),
            "brier": _metric_block(metrics_dict.get("brier_score")),
            "ece": _metric_block(metrics_dict.get("ece")),
            "log_loss": _metric_block(metrics_dict.get("log_loss")),
        },
        "git_commit": git_commit,
        "timestamp_utc": ts_utc,
        "deployable": deployable,
        "notes": notes,
    }


def export_canonical_run_records() -> List[Path]:
    """Generate §7.5 JSON experiment records in `reports/metrics/runs/` from executed JSONs."""
    RUNS_DIR.mkdir(parents=True, exist_ok=True)
    # Clean stale files only inside runs/
    for old_f in RUNS_DIR.glob("*.json"):
        old_f.unlink()

    git_commit = _git_short_head()
    ts_utc = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    written: List[Path] = []

    p5_sel_path = METRICS_DIR / "p5_model_selection.json"
    p5_selected: Dict[str, str] = {}
    if p5_sel_path.exists():
        p5_sel = json.loads(p5_sel_path.read_text(encoding="utf-8"))
        for ds_k, obj in p5_sel.items():
            sel = obj.get("selection", {})
            p5_selected[ds_k] = str(sel.get("selected_1se_model", ""))

    for run_file in sorted(METRICS_DIR.glob("*_run.json")):
        raw = json.loads(run_file.read_text(encoding="utf-8"))
        ds_key = str(raw["dataset_key"])
        meta = DATASET_META.get(
            ds_key,
            {
                "task": "binary",
                "n_rows": int(raw.get("pooled_metrics", {}).get("n_samples", 0)),
                "n_features": 0,
                "cv": f"{raw.get('n_folds_total', 0)} total nested CV folds",
                "synthetic": bool(raw.get("synthetic_cohort", False)),
            },
        )
        pm = raw.get("pooled_metrics", {})
        ci = raw.get("bootstrap_95ci", {})
        model_key = str(raw["model_key"])
        n_feat = 2 if model_key == "hf_parsimony" else int(meta["n_features"])
        is_sel = p5_selected.get(ds_key) == model_key
        ablation_tag = "parsimony_2_feat" if model_key == "hf_parsimony" else "baseline_no_smote"
        notes = (
            "1-SE selected deployable model (D-018)."
            if is_sel
            else (
                "SYNTHETIC/AUGMENTED cohort — pipeline & latency test only."
                if meta["synthetic"]
                else "P5 nested-CV candidate. Unstored AUPRC/Brier/ECE CIs set to null."
            )
        )
        rec = {
            "run_id": str(raw["run_id"]),
            "dataset": ds_key,
            "task": meta["task"],
            "synthetic": bool(raw.get("synthetic_cohort", meta["synthetic"])),
            "model": model_key,
            "ablation": ablation_tag,
            "n_rows": int(meta["n_rows"]),
            "n_features": n_feat,
            "cv": f"{meta['cv']} ({raw.get('n_folds_total', 0)} folds total)",
            "seeds": list(raw.get("seeds", [])),
            "metrics": {
                "auroc": _metric_block(pm.get("roc_auc"), ci.get("roc_auc")),
                "auprc": _metric_block(pm.get("auprc"), None),
                "brier": _metric_block(pm.get("brier_score"), None),
                "ece": _metric_block(pm.get("ece"), None),
                "log_loss": _metric_block(pm.get("log_loss"), ci.get("log_loss")),
            },
            "git_commit": git_commit,
            "timestamp_utc": ts_utc,
            "deployable": not bool(meta["synthetic"]),
            "notes": notes,
        }
        out_path = RUNS_DIR / f"{rec['run_id']}.json"
        out_path.write_text(json.dumps(rec, indent=2), encoding="utf-8")
        written.append(out_path)

    # Also export key P6 non-deployable / circularity / parsimony ablation records
    p6_path = METRICS_DIR / "p6_ablations.json"
    if p6_path.exists():
        p6 = json.loads(p6_path.read_text(encoding="utf-8"))
        hf_ab = p6.get("hf_time_leak_and_parsimony", {})
        for key, run_id, abl, n_f, dep, note in (
            (
                "deployable_11_features_lgbm",
                "hf_lgbm_ablation-no-time_p6",
                "no_time_deployable",
                11,
                True,
                "Deployable P6 reference without follow-up duration `time`.",
            ),
            (
                "parsimony_2_features_ef_scr",
                "hf_lgbm_ablation-parsimony-2feat_p6",
                "parsimony_ef_scr_only",
                2,
                True,
                "2-feature parsimony baseline (ejection_fraction + serum_creatinine).",
            ),
            (
                "NOT_DEPLOYABLE_with_time_leak",
                "hf_lgbm_ablation-with-time-LEAK_p6",
                "with_time_LEAKAGE",
                12,
                False,
                "NOT DEPLOYABLE: includes follow-up duration `time` solely to demonstrate leakage inflation.",
            ),
        ):
            if key in hf_ab and isinstance(hf_ab[key], dict):
                rec = _build_ablation_record(
                    run_id=run_id,
                    dataset="heart_failure",
                    task="DEATH_EVENT",
                    synthetic=False,
                    model="lgbm",
                    ablation=abl,
                    n_rows=299,
                    n_features=n_f,
                    cv="P6 ablation CV (5x5 repeated stratified)",
                    metrics_dict=hf_ab[key],
                    git_commit=git_commit,
                    ts_utc=ts_utc,
                    deployable=dep,
                    notes=note,
                )
                out_path = RUNS_DIR / f"{run_id}.json"
                out_path.write_text(json.dumps(rec, indent=2), encoding="utf-8")
                written.append(out_path)

        ckd_ab = p6.get("ckd_without_direct_renal_markers", {})
        for key, run_id, abl, n_f, note in (
            (
                "full_24_features",
                "ckd_lgbm_ablation-full-24feat_p6",
                "full_with_renal_markers",
                24,
                "Full CKD feature set including near-definitional renal markers (sc, bu, sg, al, su).",
            ),
            (
                "without_direct_renal_19_features",
                "ckd_lgbm_ablation-no-direct-renal_p6",
                "drop_sc_bu_sg_al_su",
                19,
                "Drops direct renal markers (sc, bu, sg, al, su) to measure softer systemic signal.",
            ),
        ):
            if key in ckd_ab and isinstance(ckd_ab[key], dict):
                rec = _build_ablation_record(
                    run_id=run_id,
                    dataset="ckd",
                    task="class (ckd/notckd)",
                    synthetic=False,
                    model="lgbm",
                    ablation=abl,
                    n_rows=400,
                    n_features=n_f,
                    cv="P6 ablation CV (5x5 repeated stratified)",
                    metrics_dict=ckd_ab[key],
                    git_commit=git_commit,
                    ts_utc=ts_utc,
                    deployable=True,
                    notes=note,
                )
                out_path = RUNS_DIR / f"{run_id}.json"
                out_path.write_text(json.dumps(rec, indent=2), encoding="utf-8")
                written.append(out_path)

    print(f"Exported {len(written)} §7.5 experiment JSON records to {RUNS_DIR}")
    return written


if __name__ == "__main__":
    export_canonical_run_records()
