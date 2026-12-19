"""Execute tiny real Python calls to produce verified §7.2 worked examples for docs.

Purpose:
    Runs real functions across every `src/cdss/` subpackage (`config`, `seeds`, `data`,
    `features`, `models`, `explain`, `evidence`, `governance`, `eval`, `interop`, `app`)
    and saves stdout/JSON results into `docs/generated/worked_examples.json`.
Why:
    Satisfies §7.2 requirement that every worked example in `docs/source/05_module_reference.md`
    is produced by running the actual code, never invented.
"""

from __future__ import annotations

import json
from pathlib import Path
import sys
from typing import Any, Dict

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
for p in (str(ROOT), str(ROOT / "src")):
    if p not in sys.path:
        sys.path.insert(0, p)

OUT_FILE = ROOT / "docs" / "generated" / "worked_examples.json"


def _run_all() -> Dict[str, Any]:
    examples: Dict[str, Any] = {}

    from cdss.config import get_global_config, load_validated_global_config

    g = load_validated_global_config()
    examples["config_seeds"] = {
        "call": "load_validated_global_config().reproducibility.seed",
        "output": {
            "seed": g.reproducibility.seed,
            "latency_budget_ms": g.performance.max_inference_latency_ms_per_patient,
            "risk_bands_keys": list(get_global_config().get("risk_bands", {}).keys()),
        },
    }

    from cdss.data.provenance import compute_file_sha256
    from cdss.data.registry import load
    from cdss.data.schema import detect_unit_suspicion

    X_hf, y_hf, specs_hf = load("heart_failure")
    examples["data_registry"] = {
        "call": 'X, y, specs = cdss.data.registry.load("heart_failure")',
        "output": {
            "X_shape": list(X_hf.shape),
            "y_positives": int(np.sum(y_hf)),
            "n_specs": len(specs_hf),
            "deny_listed": [s.name for s in specs_hf if s.deny_reason],
            "version_file_sha256_prefix": compute_file_sha256(ROOT / "docs" / "VERSION")[:12],
        },
    }
    examples["data_unit_suspicion"] = {
        "call": 'detect_unit_suspicion({"creatinine": 180.0, "temperature": 37.2})',
        "output": detect_unit_suspicion({"creatinine": 180.0, "temperature": 37.2}),
    }

    from cdss.data.splits import make_cv

    cv_info = make_cv("heart_failure")
    examples["data_splits"] = {
        "call": 'make_cv("heart_failure")',
        "output": (
            {k: str(v) for k, v in cv_info.items()}
            if isinstance(cv_info, dict)
            else str(type(cv_info).__name__)
        ),
    }

    import pandas as pd
    from cdss.features.outliers import IQRWinsorizer

    win = IQRWinsorizer(k=1.5)
    sample_df = pd.DataFrame({"bp": [1.0, 2.0, 2.1, 2.2, 2.3, 100.0]})
    win.fit(sample_df)
    examples["features_winsor"] = {
        "call": 'IQRWinsorizer(k=1.5).fit_transform(pd.DataFrame({"bp":[1,2,2.1,2.2,2.3,100]}))',
        "output": np.round(win.transform(sample_df)["bp"].to_numpy(), 3).tolist(),
    }

    from cdss.models.calibration import adjust_probability_prior_shift
    from cdss.models.thresholds import assign_risk_band

    adj = adjust_probability_prior_shift(0.50, train_prevalence=0.6154, target_prevalence=0.10)
    examples["models_calibration"] = {
        "call": "adjust_probability_prior_shift(0.50, 0.6154, 0.10); assign_risk_band(0.62)",
        "output": {"shifted_prob": round(float(adj), 4), "band_at_0_62": assign_risk_band(0.62)},
    }

    from cdss.explain.narrative import generate_bilingual_narrative

    narr = generate_bilingual_narrative(
        [{"feature": "serum_creatinine", "value": 2.1, "unit": "mg/dL", "direction": "risk_elevating"}],
        0.74,
    )
    examples["explain_narrative"] = {
        "call": 'generate_bilingual_narrative([{"feature":"serum_creatinine","value":2.1,"unit":"mg/dL","direction":"risk_elevating"}], 0.74)',
        "output": {"en": narr["en"], "ur_len_chars": len(narr["ur"])},
    }

    from cdss.evidence.retriever import KBEvidenceRetriever

    ret = KBEvidenceRetriever(include_stubs=False)
    cards = ret.retrieve_for_top_drivers(
        top_drivers=[{"feature": "serum_creatinine", "value": 2.2}],
        condition_hint="Chronic Kidney Disease",
        top_k=2,
        max_drivers=4,
    )
    examples["evidence_retriever"] = {
        "call": 'KBEvidenceRetriever(include_stubs=False).retrieve_for_top_drivers([{"feature":"serum_creatinine"}], "Chronic Kidney Disease", top_k=2)',
        "output": [{"id": c["id"], "review_status": c["review_status"]} for c in cards],
    }

    import tempfile
    from cdss.governance.audit_log import CanonicalAuditLedger

    with tempfile.TemporaryDirectory() as td:
        led = CanonicalAuditLedger(Path(td) / "demo.jsonl")
        led.append_record(
            role="clinician",
            module="heart_failure",
            model_version="v2.5.1",
            model_hash="demo_hash",
            raw_inputs={"age": 64, "name": "REDACTED_CHECK"},
            prediction=0.42,
            band="moderate",
            top_k_drivers=[{"feature": "serum_creatinine", "value": 1.6}],
        )
        ver = led.verify_chain()
    examples["governance_audit"] = {
        "call": "CanonicalAuditLedger.append_event(...); verify_chain()",
        "output": ver,
    }

    from cdss.eval.metrics import compute_comprehensive_predictive_metrics

    m = compute_comprehensive_predictive_metrics(
        np.array([0, 0, 1, 1]), np.array([0.1, 0.4, 0.6, 0.9]), threshold=0.5, ece_bins=2
    )
    examples["eval_metrics"] = {
        "call": "compute_comprehensive_predictive_metrics([0,0,1,1], [0.1,0.4,0.6,0.9], threshold=0.5, ece_bins=2)",
        "output": {
            "roc_auc": m["roc_auc"],
            "auprc": m["auprc"],
            "brier_score": m["brier_score"],
            "ece": m["ece"],
        },
    }

    from cdss.interop.fhir import build_fhir_risk_assessment, validate_fhir_risk_assessment_structure
    from cdss.interop.icd10 import get_reference_icd10_map

    ra = build_fhir_risk_assessment(
        patient_id="DOC-DEMO",
        diseases=[{"name": "Heart Failure", "prob": 62.4, "icd10_reference": "I50.9"}],
        key_inputs=[{"feature": "serum_creatinine", "value": 1.9, "unit": "mg/dL"}],
        top_shap_drivers=[{"feature": "serum_creatinine", "log_odds_phi": 0.72}],
        model_version="v2.5.1",
    )
    examples["interop_fhir"] = {
        "call": "validate_fhir_risk_assessment_structure(build_fhir_risk_assessment(...))",
        "output": {
            "probabilityDecimal": ra["prediction"][0]["probabilityDecimal"],
            "valid_structure": validate_fhir_risk_assessment_structure(ra)["valid_structure"],
            "icd10_sample": dict(list(get_reference_icd10_map().items())[:2]),
        },
    }

    from cdss.app.components import get_accessible_band_info

    examples["app_components"] = {
        "call": "get_accessible_band_info(62.4)",
        "output": get_accessible_band_info(62.4),
    }

    OUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    OUT_FILE.write_text(json.dumps(examples, indent=2), encoding="utf-8")
    print(f"Saved {len(examples)} executed worked examples to {OUT_FILE}")
    return examples


if __name__ == "__main__":
    _run_all()
