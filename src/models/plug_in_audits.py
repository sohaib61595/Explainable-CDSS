"""
Plug-in DiseaseModule Packager & §2.1 Scientific Audits Runner:
  - Discovers all adapters cleanly via src.adapters.registry.load_all_adapters()
  - Runs Optuna inner-CV hyperparameter tuning comparison (§2.3)
  - Runs Per-Disease Clinical Expectation Sanity Audit (§6 P7.6 & §2.1 #2)
  - Runs Too-Good-To-Be-True Audit (§6 P4.5 & §2.1 #3) for AUROC >= 0.98
  - Builds interactive Plotly HTML evaluation curves (§2.3)
  - Serializes versioned DiseaseModule bundles (models/bundles/{id}_v2.5.0.joblib) (§2.2)
"""

import os
import sys
import json
import joblib
from sklearn.model_selection import StratifiedShuffleSplit
from sklearn.metrics import roc_auc_score, brier_score_loss

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from src.config import SEED
from src.adapters.registry import load_all_adapters
from src.data.preprocessing import build_adapter_pipeline, get_transformed_feature_names
from src.core.model_spec import get_default_model_specs, tune_spec_inner_cv
from src.core.disease_module import (
    DiseaseModule,
    run_clinical_expectation_audit,
    run_too_good_to_be_true_audit,
)
from src.models.interactive_plots import save_interactive_calibration_dca_html
from src.evidence.retriever import OfflineEvidenceRetriever

MODELS_DIR = os.path.join(BASE_DIR, "models")
BUNDLES_DIR = os.path.join(MODELS_DIR, "bundles")
METRICS_DIR = os.path.join(BASE_DIR, "reports", "metrics")
FIGURES_DIR = os.path.join(BASE_DIR, "reports", "figures")


def run_plug_in_audits():
    adapters = load_all_adapters(base_dir=BASE_DIR)
    specs = get_default_model_specs()
    retriever = OfflineEvidenceRetriever(cards_path=os.path.join(BASE_DIR, "configs", "evidence_cards.json"))

    with open(os.path.join(METRICS_DIR, "all_models_summary.json"), "r", encoding="utf-8") as f:
        all_summary = json.load(f)
    with open(os.path.join(MODELS_DIR, "metadata.json"), "r", encoding="utf-8") as f:
        metadata = json.load(f)

    expectation_audits = {}
    too_good_audits = {}
    optuna_audits = {}
    bundle_manifest = {}

    for tid, adapter in adapters.items():
        print(f"--> Running §2.1/§2.2 Plug-in Audits & Packaging for {tid}...")
        X_clean, y = adapter.load_and_prepare()
        feat_cols = list(X_clean.columns)
        adapter.assert_no_leakage_columns(feat_cols)

        prod_pipe = joblib.load(os.path.join(MODELS_DIR, f"{tid}_pipeline.joblib"))
        surr_tree = joblib.load(os.path.join(MODELS_DIR, f"{tid}_surrogate.joblib"))
        summary_entry = all_summary[tid]
        meta_entry = metadata[tid]
        win_fam = summary_entry["selected_model_family"]
        spec = specs[win_fam]

        # 1. Optuna inner-CV tuning audit strictly on 80% training fold
        sss = StratifiedShuffleSplit(n_splits=1, test_size=0.20, random_state=SEED)
        tr_idx, val_idx = next(sss.split(X_clean, y))
        X_tr, y_tr = X_clean.iloc[tr_idx], y[tr_idx]
        X_val, y_val = X_clean.iloc[val_idx], y[val_idx]

        # Default spec evaluation on holdout
        def_pipe = build_adapter_pipeline(adapter, spec.build_estimator(seed=SEED))
        def_pipe.fit(X_tr, y_tr)
        def_probs = def_pipe.predict_proba(X_val)[:, 1]
        def_auc = float(roc_auc_score(y_val, def_probs))
        def_brier = float(brier_score_loss(y_val, def_probs))

        if adapter.cfg.get("model_spec", {}).get("optuna_tuning", {}).get("enabled", False):
            n_trials = int(adapter.cfg["model_spec"]["optuna_tuning"].get("n_trials", 4))

            def _pipe_builder(clf, a=adapter):
                return build_adapter_pipeline(a, clf)

            tuned_params = tune_spec_inner_cv(
                spec=spec,
                pipeline_factory=_pipe_builder,
                X_train=X_tr,
                y_train=y_tr,
                n_trials=n_trials,
                seed=SEED,
            )
            tun_pipe = build_adapter_pipeline(adapter, spec.build_estimator(tuned_params, seed=SEED))
            tun_pipe.fit(X_tr, y_tr)
            tun_probs = tun_pipe.predict_proba(X_val)[:, 1]
            optuna_audits[tid] = {
                "enabled": True,
                "model_family": win_fam,
                "n_trials": n_trials,
                "best_params": {k: v for k, v in tuned_params.items() if k in spec.search_space},
                "holdout_default_auc": round(def_auc, 4),
                "holdout_default_brier": round(def_brier, 4),
                "holdout_optuna_auc": round(float(roc_auc_score(y_val, tun_probs)), 4),
                "holdout_optuna_brier": round(float(brier_score_loss(y_val, tun_probs)), 4),
            }
        else:
            optuna_audits[tid] = {
                "enabled": False,
                "model_family": win_fam,
                "holdout_default_auc": round(def_auc, 4),
                "holdout_default_brier": round(def_brier, 4),
            }

        # 2. Clinical Expectation Sanity Audit (§6 P7.6)
        # Note: build adapter-native fitted pipeline so feature ordering & preprocessing match cleanly
        adapter_prod_pipe = build_adapter_pipeline(adapter, spec.build_estimator(seed=SEED))
        adapter_prod_pipe.fit(X_clean, y)
        trans_feats = get_transformed_feature_names(adapter_prod_pipe, feat_cols)
        X_trans = adapter_prod_pipe[:-1].transform(X_clean)
        fitted_clf = adapter_prod_pipe.named_steps["classifier"]

        exp_audit = run_clinical_expectation_audit(
            fitted_clf=fitted_clf,
            X_trans=X_trans,
            feature_names=trans_feats,
            expectations=adapter.clinical_expectations,
        )
        expectation_audits[tid] = exp_audit

        # 3. Too-Good-To-Be-True Audit (§6 P4.5)
        cv_auc = float(summary_entry["metrics"]["roc_auc"])
        tgtbt_audit = run_too_good_to_be_true_audit(
            pipeline=adapter_prod_pipe,
            X_raw_clean=X_clean,
            y=y,
            cv_roc_auc=cv_auc,
            feature_names_clean=feat_cols,
            threshold_auc=0.98,
            seed=SEED,
        )
        too_good_audits[tid] = tgtbt_audit

        # 4. Interactive Plotly HTML Figure (§2.3)
        html_path = save_interactive_calibration_dca_html(
            task_id=tid,
            model_label=win_fam,
            metrics=summary_entry["metrics"],
            out_dir=FIGURES_DIR,
        )

        # 5. Versioned DiseaseModule Bundle (§2.2)
        top_drivers = [{"feature": k} for k in list(summary_entry["shap_global_importances"].keys())[:4]]
        matched_cards = retriever.retrieve_for_drivers(top_drivers, condition_hint=adapter.display_name, top_k=3)

        module = DiseaseModule(
            disease_id=tid,
            version="v2.5.0",
            display_name=adapter.display_name,
            icd10_reference=adapter.icd10_reference,
            selected_family=win_fam,
            pipeline=prod_pipe,
            surrogate_tree=surr_tree,
            base_features=meta_entry["base_features"],
            transformed_features=meta_entry["transformed_features"],
            decision_threshold=0.50,
            metrics=summary_entry["metrics"],
            clinical_expectation_audit=exp_audit,
            too_good_to_be_true_audit=tgtbt_audit,
            evidence_cards=matched_cards,
            medians=meta_entry["medians"],
        )
        bundle_path = module.save(BUNDLES_DIR)
        bundle_manifest[tid] = {
            "version": "v2.5.0",
            "bundle_path": bundle_path,
            "interactive_plotly_html": html_path,
            "clinical_expectation_pass_rate": exp_audit["pass_rate"],
            "too_good_to_be_true_triggered": tgtbt_audit["triggered"],
        }
        print(
            f"    Clinical Expectations: {exp_audit['n_passed']}/{exp_audit['n_expectations_checked']} PASS | "
            f"Too-Good-Audit Triggered: {tgtbt_audit['triggered']}"
        )

    for fname, data in [
        ("clinical_expectation_audit.json", expectation_audits),
        ("too_good_to_be_true_audit.json", too_good_audits),
        ("optuna_tuning_audit.json", optuna_audits),
        ("disease_modules_manifest.json", bundle_manifest),
    ]:
        with open(os.path.join(METRICS_DIR, fname), "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)

    print("Plug-in audits and DiseaseModule bundles completed.")


if __name__ == "__main__":
    run_plug_in_audits()
