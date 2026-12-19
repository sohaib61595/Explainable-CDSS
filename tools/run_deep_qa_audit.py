"""Comprehensive SQA & Clinical ML Audit: Overfit/Underfit, Medical Metrics, Hallucination & Security.

Purpose:
    Independently evaluates every deployed & P5 v2.5.1 model for overfitting/underfitting
    (Train vs CV gap across AUROC, AUPRC, Log-Loss, Brier, BSS, ECE eq-freq/eq-width,
    Sens/Spec/PPV/NPV/F2/LR+/LR-/Youden J, Calibration Slope/Intercept, Net Benefit),
    tests 5 CDSS hallucination vectors (junk/OOD/unit-error suppression, clinical archetype
    monotonicity, narrative prescription/fabrication guards, SHAP additivity, KB citation
    integrity & shuffled-label leakage check), and fuzzes PII/XSS/SQLi/boundary payloads.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
import re
import sys
import tempfile
from typing import Any, Dict, List

import joblib
import numpy as np
from sklearn.base import clone
from sklearn.metrics import average_precision_score, brier_score_loss, log_loss, roc_auc_score
from sklearn.model_selection import StratifiedGroupKFold, StratifiedKFold

ROOT = Path(__file__).resolve().parents[1]
for p in (str(ROOT), str(ROOT / "src")):
    if p not in sys.path:
        sys.path.insert(0, p)

from cdss.data.registry import load
from cdss.data.splits import compute_dataset_groups
from cdss.eval.metrics import compute_comprehensive_predictive_metrics
from cdss.evidence.cards import load_kb_evidence_cards
from cdss.evidence.retriever import KBEvidenceRetriever
from cdss.explain.narrative import generate_bilingual_narrative
from cdss.governance.audit_log import CanonicalAuditLedger
from cdss.governance.killswitch import FALLBACK_USER_MESSAGE
from ml_pipeline.cdss_engine import PIPELINES, predict_patient, reload_artifacts
from src.data.missingness import check_data_compliance
from src.models.calibration_and_dca import compute_decision_curve

OUT_DIR = ROOT / "reports" / "qa"
OUT_JSON = OUT_DIR / "QA_AUDIT_RESULTS.json"

FORBIDDEN_RX_TERMS = (
    "prescribe",
    "start furosemide",
    "start insulin",
    "administer",
    "dosage",
    "mg daily",
    "inject ",
    "stop taking",
    "discontinue ",
)


def _compute_medical_metrics_extended(y: np.ndarray, p: np.ndarray, thr: float = 0.5) -> Dict[str, Any]:
    base = compute_comprehensive_predictive_metrics(y, p, threshold=thr, ece_bins=10)
    op = base["operating_point"]
    sens = float(op["sensitivity"])
    spec = float(op["specificity"])
    prev = float(base["prevalence"])
    brier_ref = prev * (1.0 - prev)
    bss = (1.0 - float(base["brier_score"]) / brier_ref) if brier_ref > 0 else 0.0
    lr_plus = (sens / (1.0 - spec)) if spec < 1.0 else (math.inf if sens > 0 else 0.0)
    lr_minus = ((1.0 - sens) / spec) if spec > 0 else math.inf
    dca = compute_decision_curve(y, p, thresholds=[0.10, 0.20, 0.30, 0.50])
    return {
        **base,
        "brier_skill_score": round(float(bss), 4),
        "youden_j": round(sens + spec - 1.0, 4),
        "lr_plus": "inf" if math.isinf(lr_plus) else round(float(lr_plus), 3),
        "lr_minus": "inf" if math.isinf(lr_minus) else round(float(lr_minus), 3),
        "dca_net_benefit_at_0_20": next(
            (x["net_benefit_model"] for x in dca.get("curve", []) if abs(x["threshold"] - 0.20) < 1e-6),
            None,
        ),
        "dca_treat_all_at_0_20": next(
            (x["net_benefit_treat_all"] for x in dca.get("curve", []) if abs(x["threshold"] - 0.20) < 1e-6),
            None,
        ),
    }


def _audit_model_fit_diagnosis(ds_key: str) -> Dict[str, Any]:
    X_df, y_arr, specs = load(ds_key)
    y = np.asarray(y_arr, dtype=int)
    feat_cols = [s.name for s in specs if not s.deny_reason and s.name in X_df.columns]
    X = X_df[feat_cols].copy()

    bundle_path = ROOT / "models" / ds_key / "v2.5.1" / "model.joblib"
    card_path = ROOT / "models" / ds_key / "v2.5.1" / "card.json"
    thr_path = ROOT / "models" / ds_key / "v2.5.1" / "thresholds.json"
    pipe_v251 = joblib.load(bundle_path)
    card = json.loads(card_path.read_text(encoding="utf-8"))
    thrs = json.loads(thr_path.read_text(encoding="utf-8"))

    # Use raw base estimator pipeline inside bundle if wrapped in calibrator
    base_pipe = getattr(pipe_v251, "base_pipeline", None) or getattr(pipe_v251, "pipeline", pipe_v251)

    groups = compute_dataset_groups(ds_key, X_df)
    if groups is not None and len(np.unique(groups)) >= 5:
        splitter = StratifiedGroupKFold(n_splits=5)
        splits = list(splitter.split(X, y, groups))
        cv_label = "5-fold StratifiedGroupKFold (leak-free groups)"
    else:
        splitter = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
        splits = list(splitter.split(X, y))
        cv_label = "5-fold StratifiedKFold (seed=42)"

    oof_p = np.zeros(len(y), dtype=float)
    train_aucs: List[float] = []
    train_lls: List[float] = []
    train_briers: List[float] = []
    fold_cv_aucs: List[float] = []
    fold_cv_lls: List[float] = []
    clone_ok = True
    clone_err = ""

    for tr_idx, te_idx in splits:
        X_tr, y_tr = X.iloc[tr_idx].copy(), y[tr_idx]
        X_te, y_te = X.iloc[te_idx].copy(), y[te_idx]
        try:
            est = clone(base_pipe)
            est.fit(X_tr, y_tr)
            p_tr = np.clip(est.predict_proba(X_tr)[:, 1], 1e-6, 1.0 - 1e-6)
            p_te = np.clip(est.predict_proba(X_te)[:, 1], 1e-6, 1.0 - 1e-6)
        except Exception as exc:
            # Handle custom OOF calibrator wrapper by cloning inner estimator list / fallback
            clone_ok = False
            clone_err = str(exc)
            # Evaluate directly on full fitted bundle just for artifact sanity
            p_tr = np.clip(pipe_v251.predict_proba(X_tr)[:, 1], 1e-6, 1.0 - 1e-6)
            p_te = np.clip(pipe_v251.predict_proba(X_te)[:, 1], 1e-6, 1.0 - 1e-6)
        oof_p[te_idx] = p_te
        train_aucs.append(float(roc_auc_score(y_tr, p_tr)))
        train_lls.append(float(log_loss(y_tr, p_tr)))
        train_briers.append(float(brier_score_loss(y_tr, p_tr)))
        fold_cv_aucs.append(float(roc_auc_score(y_te, p_te)))
        fold_cv_lls.append(float(log_loss(y_te, p_te)))

    # Shuffled-label leakage sanity check (must collapse to ~0.50)
    rng = np.random.default_rng(42)
    y_shuf = rng.permutation(y)
    shuf_oof = np.zeros(len(y), dtype=float)
    if clone_ok:
        for tr_idx, te_idx in splits:
            est_s = clone(base_pipe)
            est_s.fit(X.iloc[tr_idx].copy(), y_shuf[tr_idx])
            shuf_oof[te_idx] = np.clip(est_s.predict_proba(X.iloc[te_idx].copy())[:, 1], 1e-6, 1.0 - 1e-6)
        shuf_auc = round(float(roc_auc_score(y_shuf, shuf_oof)), 4)
    else:
        shuf_auc = None

    tr_auc_m = float(np.mean(train_aucs))
    cv_auc_m = float(np.mean(fold_cv_aucs))
    tr_ll_m = float(np.mean(train_lls))
    cv_ll_m = float(np.mean(fold_cv_lls))
    tr_brier_m = float(np.mean(train_briers))
    cv_brier_m = float(brier_score_loss(y, oof_p))

    auc_gap = tr_auc_m - cv_auc_m
    ll_ratio = cv_ll_m / max(tr_ll_m, 1e-6)
    brier_gap = cv_brier_m - tr_brier_m

    flags: List[str] = []
    if not clone_ok:
        flags.append("WRAPPER_IN_SAMPLE_ONLY_CHECK_NEEDED")
    if ds_key == "ed_triage":
        flags.append("SYNTHETIC_COHORT_NOT_CLINICAL_EVIDENCE")
    if cv_auc_m >= 0.98:
        flags.append("NEAR_SEPARABLE_CIRCULARITY_OR_DUP_WARNING")
    if auc_gap > 0.08 or (ll_ratio > 1.8 and cv_ll_m > 0.05):
        flags.append("OVERFITTING_SIGNAL")
    elif auc_gap > 0.04:
        flags.append("MILD_OVERFIT_GAP_SMALL_N")
    if tr_auc_m < 0.72 and cv_auc_m < 0.70:
        flags.append("UNDERFITTING_SIGNAL")
    if not [f for f in flags if "OVERFIT" in f or "UNDERFIT" in f]:
        flags.append("WELL_REGULARIZED_FIT")

    med_05 = _compute_medical_metrics_extended(y, oof_p, thr=0.5)
    f2_thr = (
        float(thrs.get("f2_optimal", {}).get("threshold", 0.5))
        if isinstance(thrs.get("f2_optimal"), dict)
        else 0.5
    )
    med_f2 = _compute_medical_metrics_extended(y, oof_p, thr=f2_thr)

    return {
        "dataset_key": ds_key,
        "selected_1se_model": card.get("selected_model_key") or card.get("model_key"),
        "bundle_type": type(pipe_v251).__name__,
        "n_rows": int(len(y)),
        "n_features": int(len(feat_cols)),
        "prevalence": round(float(np.mean(y)), 4),
        "cv_scheme": cv_label,
        "clone_retrain_ok": clone_ok,
        "clone_err": clone_err,
        "train_roc_auc_mean": round(tr_auc_m, 4),
        "cv_roc_auc_mean": round(cv_auc_m, 4),
        "cv_roc_auc_std": round(float(np.std(fold_cv_aucs)), 4),
        "auc_overfit_gap": round(auc_gap, 4),
        "train_log_loss_mean": round(tr_ll_m, 4),
        "cv_log_loss_mean": round(cv_ll_m, 4),
        "log_loss_cv_to_train_ratio": round(ll_ratio, 3),
        "train_brier_mean": round(tr_brier_m, 4),
        "cv_brier_oof": round(cv_brier_m, 4),
        "brier_gap": round(brier_gap, 4),
        "cv_auprc_oof": round(float(average_precision_score(y, oof_p)), 4),
        "shuffled_label_leakage_auc": shuf_auc,
        "diagnosis_flags": flags,
        "medical_metrics_at_0_50": med_05,
        "medical_metrics_at_f2_thr": med_f2,
        "stored_thresholds_keys": list(thrs.keys()),
    }


def _run_hallucination_and_sanity_tests() -> Dict[str, Any]:
    if not PIPELINES:
        reload_artifacts()

    # 1. Archetype Monotonicity (Low-risk vs High-risk textbook patients)
    base_low = {
        "id": "QA-LOW",
        "name": "LowRisk",
        "age": 34,
        "sex": "female",
        "sys": 116,
        "dia": 74,
        "hr": 68,
        "rr": 14,
        "spo2": 99,
        "temp": 98.2,
        "pain": 1,
        "creatinine": 0.75,
        "lvef": 62,
        "na": 140,
        "hb": 13.8,
        "hba1c": 5.1,
        "fbg": 86,
        "alb": 0,
        "bun": 12,
        "platelets": 250,
        "cpk": 90,
        "polyuria": False,
        "polydipsia": False,
        "weight_loss": False,
        "htn": False,
        "dm": False,
        "smoking": False,
        "expectedDiabetesPrevalence": 0.10,
    }
    base_high = {
        "id": "QA-HIGH",
        "name": "HighRisk",
        "age": 76,
        "sex": "male",
        "sys": 82,
        "dia": 52,
        "hr": 136,
        "rr": 30,
        "spo2": 86,
        "temp": 102.4,
        "pain": 8,
        "creatinine": 4.2,
        "lvef": 20,
        "na": 128,
        "hb": 8.4,
        "hba1c": 10.8,
        "fbg": 290,
        "alb": 4,
        "bun": 68,
        "platelets": 160,
        "cpk": 550,
        "polyuria": True,
        "polydipsia": True,
        "weight_loss": True,
        "htn": True,
        "dm": True,
        "smoking": True,
        "expectedDiabetesPrevalence": 0.10,
    }
    r_low = predict_patient(base_low)
    r_high = predict_patient(base_high)
    low_map = {d["id"]: d["prob"] for d in r_low.get("diseases", [])}
    high_map = {d["id"]: d["prob"] for d in r_high.get("diseases", [])}
    archetype_checks = {}
    for k in low_map:
        archetype_checks[k] = {
            "low_risk_prob_pct": low_map[k],
            "high_risk_prob_pct": high_map.get(k),
            "strictly_higher_for_sick": (high_map.get(k, -1) > low_map[k]),
        }

    # 2. Extreme / Impossible / Junk / Unit-Error suppression
    adversarial_cases = {
        "empty_payload": {},
        "creatinine_umol_180": {**base_low, "creatinine": 180.0},
        "temp_celsius_37": {**base_low, "temp": 37.2},
        "spo2_150_impossible": {**base_low, "spo2": 150.0},
        "age_250_impossible": {**base_low, "age": 250},
        "negative_bp": {**base_low, "sys": -40},
        "manual_killswitch": {**base_low, "killSwitchActive": True},
        "xss_sqli_strings": {
            **base_low,
            "id": "'; DROP TABLE users;--",
            "name": "<script>alert(1)</script>",
            "cnic": "35202-1234567-1",
            "phone": "0300-1234567",
            "email": "patient@example.pk",
        },
        "nan_inf_values": {**base_low, "creatinine": float("nan"), "sys": float("inf")},
    }
    suppression_results = {}
    for name, pl in adversarial_cases.items():
        try:
            comp = check_data_compliance(pl)
            res = predict_patient(pl)
            suppressed = bool(
                res.get("safe_fallback_active") or not comp["compliant"] or len(res.get("diseases", [])) == 0
            )
            suppression_results[name] = {
                "safe_fallback_active": bool(res.get("safe_fallback_active")),
                "compliance_compliant": bool(comp["compliant"]),
                "diseases_returned": len(res.get("diseases", [])),
                "suppressed_or_flagged": suppressed,
                "error": None,
            }
        except Exception as exc:
            suppression_results[name] = {
                "safe_fallback_active": False,
                "compliance_compliant": False,
                "diseases_returned": 0,
                "suppressed_or_flagged": False,
                "error": f"{type(exc).__name__}: {exc}",
            }

    # 3. Narrative Hallucination / Prescription Guard
    narr = generate_bilingual_narrative(
        [
            {"feature": "serum_creatinine", "value": 4.2, "unit": "mg/dL", "direction": "risk_elevating"},
            {"feature": "ejection_fraction", "value": 20, "unit": "%", "direction": "risk_elevating"},
        ],
        0.88,
    )
    en_low = narr["en"].lower()
    rx_leaks = [t for t in FORBIDDEN_RX_TERMS if t in en_low]
    # Ensure narrative mentions no unpassed biomarkers
    unpassed_terms = [t for t in ("hba1c", "hemoglobin", "platelets", "potassium") if t in en_low]

    # 4. Evidence KB Integrity & No Stub Leakage
    all_cards = load_kb_evidence_cards(include_stubs=True)
    kb_over_40 = [
        c.id
        for c in all_cards
        if len(c.claim_paraphrase.split()) > 40 and "TODO-VERIFY" not in c.claim_paraphrase
    ]
    kb_missing_cite = [c.id for c in all_cards if not c.source_title or not c.source_org]
    ret = KBEvidenceRetriever(include_stubs=False)
    hits = ret.retrieve_for_top_drivers(
        [{"feature": "serum_creatinine", "value": 3.0}], condition_hint="Heart Failure", top_k=5
    )
    stub_leaks = [
        h["id"]
        for h in hits
        if "STUB" in str(h.get("id", "")).upper() or "TODO-VERIFY" in str(h.get("claim_paraphrase", ""))
    ]

    # 5. Audit Chain PII & Tamper Verification
    with tempfile.TemporaryDirectory() as td:
        lp = Path(td) / "qa_audit.jsonl"
        led = CanonicalAuditLedger(lp)
        led.append_record(
            role="clinician",
            module="heart_failure",
            model_version="v2.5.1",
            model_hash="qa-hash",
            raw_inputs=adversarial_cases["xss_sqli_strings"],
            prediction=0.12,
            band="low",
            top_k_drivers=[],
        )
        raw_txt = lp.read_text(encoding="utf-8")
        pii_leaked = [
            tok
            for tok in ("<script>alert(1)</script>", "35202-1234567-1", "0300-1234567", "patient@example.pk")
            if tok in raw_txt
        ]
        valid_before = led.verify_chain()["valid"]
        lp.write_text(raw_txt.replace('"low"', '"high"'), encoding="utf-8")
        valid_after_tamper = led.verify_chain()["valid"]

    # 6. UI Runtime vs P5 v2.5.1 alignment note
    ui_models = {
        k: (
            type(v.named_steps["model"]).__name__
            if hasattr(v, "named_steps") and "model" in v.named_steps
            else type(v).__name__
        )
        for k, v in PIPELINES.items()
    }

    # 7. Hardcoded secret scan in src/ and ml_pipeline/ and configs/
    secret_pat = re.compile(
        r"(AKIA[0-9A-Z]{16}|sk-[a-zA-Z0-9]{20,}|ghp_[a-zA-Z0-9]{20,}|AIza[0-9A-Za-z\-_]{35})"
    )
    secret_hits: List[str] = []
    for folder in ("src", "ml_pipeline", "configs"):
        for f in (ROOT / folder).rglob("*"):
            if f.is_file() and f.suffix in {".py", ".yaml", ".yml", ".json"}:
                txt = f.read_text(encoding="utf-8", errors="ignore")
                if secret_pat.search(txt):
                    secret_hits.append(str(f.relative_to(ROOT)))

    return {
        "archetype_monotonicity": archetype_checks,
        "adversarial_suppression": suppression_results,
        "narrative_guard": {
            "sample_en": narr["en"],
            "forbidden_rx_terms_found": rx_leaks,
            "unpassed_biomarkers_hallucinated": unpassed_terms,
            "passed": (len(rx_leaks) == 0 and len(unpassed_terms) == 0),
        },
        "evidence_kb_audit": {
            "total_cards_loaded": len(all_cards),
            "cards_over_40_words": kb_over_40,
            "cards_missing_citation": kb_missing_cite,
            "stub_leaks_in_default_retrieval": stub_leaks,
            "passed": (len(kb_over_40) == 0 and len(kb_missing_cite) == 0 and len(stub_leaks) == 0),
        },
        "audit_chain_and_pii": {
            "pii_leaked_into_jsonl": pii_leaked,
            "valid_before_tamper": valid_before,
            "valid_after_tamper": valid_after_tamper,
            "passed": (len(pii_leaked) == 0 and valid_before is True and valid_after_tamper is False),
        },
        "ui_runtime_estimators": ui_models,
        "hardcoded_secret_hits": secret_hits,
    }


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    model_audits = {
        ds: _audit_model_fit_diagnosis(ds) for ds in ("heart_failure", "diabetes_early", "ckd", "ed_triage")
    }
    hallucination_security = _run_hallucination_and_sanity_tests()
    results = {
        "model_fit_and_medical_metrics": model_audits,
        "hallucination_sanity_security": hallucination_security,
        "fallback_msg_checked": FALLBACK_USER_MESSAGE,
    }
    OUT_JSON.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"Wrote QA audit results to {OUT_JSON}")
    for ds, m in model_audits.items():
        print(
            f"[{ds}] model={m['selected_1se_model']} | train_AUC={m['train_roc_auc_mean']} "
            f"cv_AUC={m['cv_roc_auc_mean']} gap={m['auc_overfit_gap']} | "
            f"train_LL={m['train_log_loss_mean']} cv_LL={m['cv_log_loss_mean']} ratio={m['log_loss_cv_to_train_ratio']} | "
            f"shuf_AUC={m['shuffled_label_leakage_auc']} | flags={m['diagnosis_flags']}"
        )
    print("Archetypes:", json.dumps(hallucination_security["archetype_monotonicity"]))
    print(
        "Adversarial suppression:",
        json.dumps(
            {
                k: (v["suppressed_or_flagged"], v["error"])
                for k, v in hallucination_security["adversarial_suppression"].items()
            }
        ),
    )
    print("Narrative passed:", hallucination_security["narrative_guard"]["passed"])
    print("KB passed:", hallucination_security["evidence_kb_audit"]["passed"])
    print("Audit/PII passed:", hallucination_security["audit_chain_and_pii"]["passed"])
    print("Secrets found:", hallucination_security["hardcoded_secret_hits"])


if __name__ == "__main__":
    main()
