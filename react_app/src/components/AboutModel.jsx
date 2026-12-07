import React, { useEffect, useState } from "react";
import {
  Award,
  CheckCircle2,
  ShieldCheck,
  AlertTriangle,
  Cpu,
  Activity,
  GitBranch,
  BarChart2,
  RefreshCw,
  Info,
  ExternalLink
} from "lucide-react";
import { fetchModelsInfo, getApiBase } from "../services/api";

export default function AboutModel() {
  const [info, setInfo] = useState(null);
  const [loading, setLoading] = useState(true);
  const [activeTask, setActiveTask] = useState("chronic_kidney_disease");
  const apiBase = getApiBase();

  const loadData = async () => {
    setLoading(true);
    const data = await fetchModelsInfo();
    setInfo(data);
    setLoading(false);
  };

  useEffect(() => {
    loadData();
  }, []);

  const fixaihChecklist = [
    {
      pillar: "1. Data Quality",
      status: "VERIFIED",
      detail: "Automated missingness profiling, train-fold-only imputation, L3 missingness-indicator features, and pre-inference compliance gating (Nazar 2026; Li 2025)."
    },
    {
      pillar: "2. Transparency",
      status: "VERIFIED",
      detail: "Open documentation of Repeated Stratified 5x3 CV (15 folds) + 1,000-bootstrap 95% CIs, calibration slope/ECE/Brier, and decision-curve analysis (Gencer 2026)."
    },
    {
      pillar: "3. Interpretability-by-Design",
      status: "VERIFIED",
      detail: "TreeSHAP primary explanations cross-checked via LIME + glassbox EBM, plus formally verified shallow surrogate rule trees with 0 rule conflicts (Khan 2024)."
    },
    {
      pillar: "4. Stakeholder Education",
      status: "VERIFIED",
      detail: "Role-specific views (Clinician / CHW / Patient), natural frequency 10x10 waffle framing, bilingual EN/Urdu voice synthesis, and offline guideline cards."
    },
    {
      pillar: "5. Regulatory Compliance",
      status: "VERIFIED",
      detail: "Persistent §9 non-medical-device disclaimer, zero treatment prescriptions, manual + automatic safety kill-switch fallback, and PII-redacted SHA-256 audit chain."
    },
    {
      pillar: "6. Continuous Real-World Evaluation",
      status: "PROSPECTIVE_PENDING",
      detail: "Synthetic noise & MCAR stress audits completed; external multi-BHU prospective Pakistani validation queued for Phase 2 (marked TODO-VERIFY)."
    }
  ];

  const tasks = [
    { id: "chronic_kidney_disease", label: "CKD Progression" },
    { id: "early_stage_diabetes", label: "Type 2 Diabetes" },
    { id: "pakistan_heart_failure", label: "Heart Failure (Pakistan)" },
    { id: "triage_acuity", label: "ED Triage Acuity [SYNTHETIC]" }
  ];

  const benchmarks = info?.benchmarks?.[activeTask] || {};
  const taskSummary = info?.summary?.[activeTask] || {};
  const surr = info?.surrogate_verification?.[activeTask] || {};
  const cross = info?.explainer_crosscheck?.[activeTask] || {};
  const stress = info?.stress_tests?.[activeTask]?.stress_curve || {};
  const noise = info?.noise_robustness?.[activeTask] || {};
  const bias = info?.subgroup_bias?.[activeTask] || {};
  const gov = info?.governance_proxies || {};
  const clinExp = info?.clinical_expectation_audit?.[activeTask] || {};
  const tooGood = info?.too_good_to_be_true_audit?.[activeTask] || {};
  const optuna = info?.optuna_tuning_audit?.[activeTask] || {};

  return (
    <div className="flex flex-col gap-6 w-full">
      {/* Header */}
      <div className="bg-white p-5 rounded-lg border border-outline-variant shadow-xs flex flex-wrap items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2">
            <Award className="w-5 h-5 text-primary" />
            <h1 className="text-xl font-bold text-on-surface">
              About This Model: AI Care Label, FIXAIH Governance &amp; Empirical Audits
            </h1>
          </div>
          <p className="text-xs text-on-surface-variant mt-1">
            Live metrics loaded from verified code artifacts (`reports/metrics/*.json`). Traceable to Literature Findings L1–L11.
          </p>
        </div>

        <button
          onClick={loadData}
          className="flex items-center gap-1.5 px-3 py-2 rounded bg-surface-container-low hover:bg-surface-container text-primary border border-outline-variant text-xs font-semibold"
        >
          <RefreshCw className={`w-3.5 h-3.5 ${loading ? "animate-spin" : ""}`} />
          <span>Refresh Live Artifacts</span>
        </button>
      </div>

      {/* Top Row: AI Care Label (L8) + Governance ER/SR Proxies (L7) */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* AI Care Label (Schwarz 2025) */}
        <div className="lg:col-span-7 bg-white p-5 rounded-lg border-2 border-on-surface shadow-xs text-xs">
          <div className="border-b-4 border-on-surface pb-2 mb-3 flex items-center justify-between">
            <div>
              <h2 className="text-lg font-extrabold tracking-tight uppercase">AI Model Care Label (L8)</h2>
              <p className="text-[11px] text-on-surface-variant">
                Interpretable-CDSS v2.5-RESEARCH | Standardized Audit Card (Schwarz 2025)
              </p>
            </div>
            <Cpu className="w-6 h-6 text-primary" />
          </div>

          <div className="grid grid-cols-2 gap-3 pb-3 border-b border-outline-variant">
            <div>
              <span className="font-bold block text-[10px] uppercase text-outline">Compute Footprint</span>
              <span className="font-mono font-bold text-primary">CPU-Only · Zero Cloud API</span>
            </div>
            <div>
              <span className="font-bold block text-[10px] uppercase text-outline">Validation Rigor</span>
              <span className="font-mono font-bold">5×3 Rep. Strat. CV + 1,000 Bootstrap CIs</span>
            </div>
            <div>
              <span className="font-bold block text-[10px] uppercase text-outline">Intended Use Boundary</span>
              <span>Academic primary-care CDSS &amp; triage research prototype (§9).</span>
            </div>
            <div>
              <span className="font-bold block text-[10px] uppercase text-outline">Prohibited Actions</span>
              <span className="text-rose-700 font-semibold">Autonomous diagnosis, emergency deferral, or prescribing.</span>
            </div>
          </div>

          <div className="pt-3 text-[11px] text-on-surface-variant space-y-1">
            <div>
              <strong>Known Failure Modes:</strong> Small training cohorts (299–520 rows for chronic conditions); single-center Pakistan HF sensitivity limitations; unmeasured biomarkers trigger missingness imputation.
            </div>
            <div>
              <strong>Federated / Differential Privacy Scope (L10 — Qazi 2026):</strong> Deliberately excluded from implementation (requires multi-site infrastructure &amp; GPUs); documented as Future Work.
            </div>
          </div>
        </div>

        {/* L7 Governance Proxies Card */}
        <div className="lg:col-span-5 bg-white p-5 rounded-lg border border-outline-variant shadow-xs flex flex-col justify-between text-xs">
          <div>
            <h3 className="text-xs font-bold uppercase tracking-wider text-outline mb-3">
              Engineered Requirements Proxies (L7: Nazar 2026)
            </h3>
            <div className="grid grid-cols-2 gap-3 mb-4">
              <div className="p-3 rounded bg-primary/5 border border-primary/30">
                <div className="text-[11px] text-on-surface-variant">Explainability Rate (ER)</div>
                <div className="text-2xl font-mono font-bold text-primary mt-1">
                  {gov.explainability_rate_proxy ? `${Math.round(gov.explainability_rate_proxy * 100)}%` : "N/A"}
                </div>
                <div className="text-[10px] text-outline mt-0.5">
                  SHAP + LIME/EBM + Surrogate Fidelity + Evidence
                </div>
              </div>
              <div className="p-3 rounded bg-emerald-50 border border-emerald-300">
                <div className="text-[11px] text-on-surface-variant">Security / Privacy Rate (SR)</div>
                <div className="text-2xl font-mono font-bold text-emerald-800 mt-1">
                  {gov.security_rate_proxy ? `${Math.round(gov.security_rate_proxy * 100)}%` : "N/A"}
                </div>
                <div className="text-[10px] text-outline mt-0.5">
                  Aspect PII Redaction + SHA-256 + Compliance Gate
                </div>
              </div>
            </div>
          </div>

          <div className="p-3 rounded bg-surface-container-low border border-outline-variant text-[11px] text-on-surface-variant leading-relaxed">
            <strong>Live Probe Results:</strong> PII redaction scan passed (<code>{String(gov?.sr_breakdown?.aspect_pii_redaction_pass)}</code>), SHA-256 tamper probe passed (<code>{String(gov?.sr_breakdown?.sha256_tamper_detection_pass)}</code>), mean surrogate rule fidelity <code>{gov?.er_breakdown?.mean_surrogate_rule_fidelity ?? "N/A"}</code>.
          </div>
        </div>
      </div>

      {/* L9 FIXAIH Six-Guideline Checklist */}
      <div className="bg-white p-5 rounded-lg border border-outline-variant shadow-xs">
        <div className="flex items-center gap-2 mb-3 pb-2 border-b border-outline-variant">
          <ShieldCheck className="w-4 h-4 text-primary" />
          <h2 className="text-sm font-bold text-on-surface">
            FIXAIH Six-Guideline Interpretability &amp; Governance Checklist (L9: Alghamdi 2025)
          </h2>
        </div>
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3 text-xs">
          {fixaihChecklist.map((item, idx) => (
            <div key={idx} className="p-3 rounded bg-surface-container-low border border-outline-variant">
              <div className="flex items-center justify-between gap-2 mb-1">
                <span className="font-bold text-on-surface">{item.pillar}</span>
                <span
                  className={`text-[10px] font-bold px-2 py-0.5 rounded ${
                    item.status === "VERIFIED"
                      ? "bg-emerald-100 text-emerald-800"
                      : "bg-amber-100 text-amber-800"
                  }`}
                >
                  {item.status}
                </span>
              </div>
              <p className="text-[11px] text-on-surface-variant leading-snug">{item.detail}</p>
            </div>
          ))}
        </div>
      </div>

      {/* Disjoint-Cohort Architecture Disclosure (§2.1 #4) & Provenance Caveat (§3) */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4 text-xs">
        <div className="bg-primary/5 border border-primary/30 rounded-lg p-4 flex items-start gap-3">
          <Info className="w-5 h-5 text-primary shrink-0 mt-0.5" />
          <div className="text-on-surface-variant leading-relaxed">
            <strong className="text-primary block mb-0.5 uppercase tracking-wide text-[11px]">
              Modular Plug-In Architecture (§2.1 #4 &amp; §2.2)
            </strong>
            {info?.disjoint_cohorts_disclosure ||
              "Independent per-disease cohorts with zero shared patients across conditions. Adding a disease requires only a new YAML spec + DatasetAdapter."}
          </div>
        </div>
        <div className="bg-amber-50 border border-amber-300 rounded-lg p-4 flex items-start gap-3">
          <AlertTriangle className="w-5 h-5 text-amber-700 shrink-0 mt-0.5" />
          <div className="text-amber-950 leading-relaxed">
            <strong className="text-amber-900 block mb-0.5 uppercase tracking-wide text-[11px]">
              Geographic Provenance Caveat (§3)
            </strong>
            {info?.provenance_caveat ||
              "Only Heart Failure (Faisalabad) is locally collected Pakistani data. Early Diabetes is Bangladesh (Sylhet), CKD is India (Apollo Tamil Nadu), and ED Triage is USA (MIMIC-IV ED). Applicability is regional/South-Asian relevance pending local HAAZIQ/BHU prospective validation."}
          </div>
        </div>
      </div>

      {/* Dataset Selector Tabs for Deep-Dive Audit */}
      <div className="bg-white p-5 rounded-lg border border-outline-variant shadow-xs flex flex-col gap-5">
        <div className="flex flex-wrap items-center justify-between gap-3 pb-3 border-b border-outline-variant">
          <h2 className="text-sm font-bold text-on-surface">
            Per-Condition Model Benchmarks, Calibration, Formal Rules &amp; Stress Audits
          </h2>
          <div className="flex flex-wrap gap-1.5 text-xs">
            {tasks.map((t) => (
              <button
                key={t.id}
                onClick={() => setActiveTask(t.id)}
                className={`px-3 py-1.5 rounded font-semibold transition-all ${
                  activeTask === t.id
                    ? "bg-primary text-white shadow-xs"
                    : "bg-surface-container-low text-on-surface-variant hover:bg-surface-container"
                }`}
              >
                {t.label}
              </button>
            ))}
          </div>
        </div>

        {/* L1 Benchmark Table */}
        <div className="overflow-x-auto">
          <table className="w-full text-xs text-left border-collapse">
            <thead>
              <tr className="bg-surface-container-low border-b border-outline-variant text-[11px] uppercase text-outline">
                <th className="p-2.5">Model Family (L1)</th>
                <th className="p-2.5">ROC-AUC [95% CI]</th>
                <th className="p-2.5">Brier Score</th>
                <th className="p-2.5">ECE</th>
                <th className="p-2.5">Cal. Slope</th>
                <th className="p-2.5">Sensitivity / Spec.</th>
                <th className="p-2.5">CPU Latency</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-outline-variant font-mono">
              {Object.entries(benchmarks).map(([fam, m]) => {
                const isSelected = taskSummary.selected_model_family === fam;
                return (
                  <tr key={fam} className={isSelected ? "bg-primary/5 font-bold" : ""}>
                    <td className="p-2.5 font-sans">
                      {fam}{" "}
                      {isSelected && (
                        <span className="ml-1 text-[10px] bg-primary text-white px-1.5 py-0.5 rounded">
                          SELECTED
                        </span>
                      )}
                    </td>
                    <td className="p-2.5">
                      {m.roc_auc} [{m.roc_auc_95ci?.[0]}–{m.roc_auc_95ci?.[1]}]
                    </td>
                    <td className="p-2.5">{m.brier_score}</td>
                    <td className="p-2.5">{m.ece}</td>
                    <td className="p-2.5">{m.calibration_slope}</td>
                    <td className="p-2.5">
                      {m.sensitivity_recall} / {m.specificity}
                    </td>
                    <td className="p-2.5">{m.inference_latency_ms_per_patient} ms</td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>

        {/* Calibration/DCA Plot + Global Beeswarm Plot */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
          <div className="p-3 rounded bg-surface-container-low border border-outline-variant">
            <div className="flex items-center justify-between gap-2 mb-2">
              <div className="text-xs font-bold text-on-surface">
                Calibration Reliability &amp; Decision-Curve Analysis (L4)
              </div>
              <a
                href={`${apiBase}/figures/${activeTask}_calibration_dca.html`}
                target="_blank"
                rel="noreferrer"
                className="inline-flex items-center gap-1 text-[11px] font-bold text-primary hover:underline"
              >
                <span>Interactive Plotly HTML</span>
                <ExternalLink className="w-3 h-3" />
              </a>
            </div>
            <img
              src={`${apiBase}/figures/${activeTask}_calibration_dca.png`}
              alt={`Calibration and DCA for ${activeTask}`}
              className="w-full rounded bg-white border border-outline-variant"
            />
          </div>
          <div className="p-3 rounded bg-surface-container-low border border-outline-variant">
            <div className="text-xs font-bold text-on-surface mb-2">
              Global TreeSHAP Beeswarm Attribution (L11)
            </div>
            <img
              src={`${apiBase}/figures/${activeTask}_shap_beeswarm.png`}
              alt={`SHAP Beeswarm for ${activeTask}`}
              className="w-full rounded bg-white border border-outline-variant"
            />
          </div>
        </div>

        {/* L2 Cross-check + L6 Surrogate Rules + L3 Stress + L8 Noise & Subgroup Bias */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
          {/* L6 Surrogate & L2 Cross-check */}
          <div className="p-4 rounded bg-surface-container-low border border-outline-variant space-y-2">
            <div className="font-bold text-primary uppercase tracking-wider text-[11px]">
              L6 Surrogate Rule Verification &amp; L2 Explainer Agreement
            </div>
            <div className="grid grid-cols-2 gap-2 font-mono text-[11px]">
              <div>Status: <strong>{surr.formal_verification_status}</strong></div>
              <div>Rule Count: <strong>{surr.n_rules}</strong> (Depth {surr.max_depth})</div>
              <div>Completeness: <strong>{surr.completeness_coverage}</strong></div>
              <div>Conflicts: <strong>{surr.conflicting_rule_pairs}</strong></div>
              <div>Teacher Fidelity: <strong>{surr.teacher_fidelity_accuracy}</strong></div>
              <div>Cohen Kappa: <strong>{surr.teacher_cohen_kappa}</strong></div>
            </div>
            {cross.treeshap_vs_lime && (
              <div className="pt-2 border-t border-outline-variant text-[11px] font-mono">
                <div>TreeSHAP vs LIME Top-3 Jaccard: <strong>{cross.treeshap_vs_lime.mean_top3_jaccard_overlap}</strong> (Spearman {cross.treeshap_vs_lime.mean_spearman_rank_corr})</div>
                <div>TreeSHAP vs EBM Top-3 Jaccard: <strong>{cross.treeshap_vs_ebm_native.mean_top3_jaccard_overlap}</strong> (Spearman {cross.treeshap_vs_ebm_native.mean_spearman_rank_corr})</div>
              </div>
            )}
          </div>

          {/* L3 MCAR Stress & L8 Noise / Bias */}
          <div className="p-4 rounded bg-surface-container-low border border-outline-variant space-y-2">
            <div className="font-bold text-tertiary uppercase tracking-wider text-[11px]">
              L3 MCAR Missingness Stress, L8 Noise &amp; Subgroup Bias Audit
            </div>
            <div className="font-mono text-[11px] space-y-1">
              <div>
                <strong>MCAR Dropout AUC:</strong>{" "}
                {Object.entries(stress)
                  .map(([k, v]) => `${k.replace("dropout_", "")}: ${v.roc_auc}`)
                  .join(" | ")}
              </div>
              <div>
                <strong>Gaussian Noise (σ=0.10):</strong>{" "}
                Flip Rate={noise["sigma_0.10"]?.mean_prediction_flip_rate ?? "N/A"}, SHAP Top-3 Stability={noise["sigma_0.10"]?.mean_top3_shap_jaccard_stability ?? "N/A"}
              </div>
              <div>
                <strong>Subgroup Disparity:</strong> Max AUC Gap={bias.disparity_summary?.max_auc_gap ?? "N/A"}, Max FNR Gap={bias.disparity_summary?.max_fnr_gap ?? "N/A"}
              </div>
            </div>
          </div>
        </div>

        {/* §6 P7.6 Clinical Expectation + §6 P4.5 Too-Good Audit + Optuna Comparison */}
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-4 text-xs">
          {/* §6 P7.6 Clinical Expectation Sanity Checks */}
          <div className="p-4 rounded bg-surface-container-low border border-outline-variant space-y-2">
            <div className="font-bold text-primary uppercase tracking-wider text-[11px]">
              Clinical Expectation Audit (§6 P7.6): {clinExp.n_passed ?? 0}/{clinExp.n_expectations_checked ?? 0} PASS
            </div>
            <div className="space-y-1.5 text-[11px]">
              {(clinExp.checks || []).map((chk, i) => (
                <div key={i} className="p-2 rounded bg-white border border-outline-variant">
                  <div className="flex items-center justify-between gap-1 font-mono">
                    <strong>{chk.feature}</strong>
                    <span
                      className={`px-1.5 py-0.5 rounded text-[10px] font-bold ${
                        chk.status === "PASS_MATCHES_CLINICAL_DIRECTION"
                          ? "bg-emerald-100 text-emerald-800"
                          : "bg-amber-100 text-amber-800"
                      }`}
                    >
                      {chk.status === "PASS_MATCHES_CLINICAL_DIRECTION" ? "PASS" : "REVIEW"}
                    </span>
                  </div>
                  <div className="text-[10px] text-outline mt-0.5 font-mono">
                    Expected: {chk.expected} | Spearman(X, SHAP): {chk.observed_spearman_x_vs_shap}
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* §6 P4.5 Too-Good-to-Be-True Audit */}
          <div className="p-4 rounded bg-surface-container-low border border-outline-variant space-y-2">
            <div className="font-bold text-amber-800 uppercase tracking-wider text-[11px]">
              &ldquo;Too-Good-to-Be-True&rdquo; Audit (§6 P4.5)
            </div>
            <div className="font-mono text-[11px] space-y-1">
              <div>
                Triggered (&ge;{tooGood.trigger_threshold_auc ?? 0.98}):{" "}
                <strong className={tooGood.triggered ? "text-amber-800" : "text-emerald-800"}>
                  {String(tooGood.triggered ?? false)}
                </strong>{" "}
                (CV AUC={tooGood.observed_cv_auc ?? "N/A"})
              </div>
              <div>Exact Duplicate Feature Rows: <strong>{tooGood.exact_duplicate_feature_rows ?? 0}</strong></div>
              <div>
                Near-Deterministic Predictors:{" "}
                <strong>
                  {tooGood.near_deterministic_single_predictors?.length
                    ? tooGood.near_deterministic_single_predictors.join(", ")
                    : "None"}
                </strong>
              </div>
            </div>
            <p className="text-[11px] text-on-surface-variant leading-snug bg-white p-2 rounded border border-outline-variant">
              {tooGood.interpretation_warning || "Awaiting metrics JSON."}
            </p>
          </div>

          {/* Optuna Inner-CV Tuning Comparison (§2.3) */}
          <div className="p-4 rounded bg-surface-container-low border border-outline-variant space-y-2">
            <div className="font-bold text-secondary uppercase tracking-wider text-[11px]">
              Optuna Bounded Search Comparison (§2.3)
            </div>
            <div className="font-mono text-[11px] space-y-1">
              <div>Family: <strong>{optuna.model_family ?? "N/A"}</strong> | Enabled: <strong>{String(optuna.enabled ?? false)}</strong></div>
              <div>Default Holdout AUC: <strong>{optuna.holdout_default_auc ?? "N/A"}</strong> (Brier {optuna.holdout_default_brier ?? "N/A"})</div>
              <div>Optuna Holdout AUC: <strong>{optuna.holdout_optuna_auc ?? "N/A"}</strong> (Brier {optuna.holdout_optuna_brier ?? "N/A"})</div>
            </div>
            {optuna.best_params && (
              <div className="text-[10px] font-mono bg-white p-2 rounded border border-outline-variant overflow-x-auto">
                Best Params: {JSON.stringify(optuna.best_params)}
              </div>
            )}
          </div>
        </div>

        {/* §3 Dataset Traps, Temporal Leakage Demo, GroupKFold, Gender Flag & CKD Ablation */}
        {info?.section3_ablations && (
          <div className="p-4 rounded bg-surface-container-low border border-outline-variant space-y-3 text-xs">
            <div className="font-bold text-primary uppercase tracking-wider text-[11px]">
              §3 Dataset Trap Audits &amp; Empirical Ablations (Heart Failure, Early Diabetes, CKD)
            </div>
            <div className="grid grid-cols-1 lg:grid-cols-3 gap-4 text-[11px]">
              {/* §3.1 Heart Failure */}
              <div className="p-3 rounded bg-white border border-outline-variant space-y-1.5">
                <div className="font-bold text-on-surface">§3.1 Pakistan Heart Failure (N=299, 96 events)</div>
                <div className="font-mono space-y-0.5">
                  <div>Deployable (11 feat, no time): <strong>AUC {info.section3_ablations.heart_failure_section_3_1.deployable_11_features_catboost.roc_auc}</strong></div>
                  <div className="text-rose-700">With `time` LEAK (NOT DEPLOYABLE): <strong>AUC {info.section3_ablations.heart_failure_section_3_1.not_deployable_with_time_leak_catboost.roc_auc} (+{info.section3_ablations.heart_failure_section_3_1.not_deployable_with_time_leak_catboost.auc_inflation_from_time_leak})</strong></div>
                  <div>2-Feature Parsimony (SC+LVEF): <strong>AUC {info.section3_ablations.heart_failure_section_3_1.parsimony_2_feature_baseline.roc_auc}</strong></div>
                  <div>log(CPK) transform delta: CatBoost {info.section3_ablations.heart_failure_section_3_1.cpk_log1p_ablation.catboost_raw_cpk_auc} vs {info.section3_ablations.heart_failure_section_3_1.cpk_log1p_ablation.catboost_log1p_cpk_auc} (MLP {info.section3_ablations.heart_failure_section_3_1.cpk_log1p_ablation.mlp_raw_cpk_auc} vs {info.section3_ablations.heart_failure_section_3_1.cpk_log1p_ablation.mlp_log1p_cpk_auc})</div>
                </div>
              </div>

              {/* §3.2 Early Diabetes */}
              <div className="p-3 rounded bg-white border border-outline-variant space-y-1.5">
                <div className="font-bold text-on-surface">§3.2 Sylhet Diabetes (N=520, {info.section3_ablations.diabetes_early_section_3_2.cohort_stats.exact_duplicate_feature_rows} duplicates)</div>
                <div className="font-mono space-y-0.5">
                  <div>Ungrouped CV: <strong>AUC {info.section3_ablations.diabetes_early_section_3_2.ungrouped_5x3_cv.roc_auc}</strong></div>
                  <div>GroupKFold (no dup straddling): <strong>AUC {info.section3_ablations.diabetes_early_section_3_2.groupkfold_no_duplicate_straddling.roc_auc}</strong></div>
                  <div>Deduplicated (251 unique): <strong>AUC {info.section3_ablations.diabetes_early_section_3_2.deduplicated_unique_rows_5x3_cv.roc_auc}</strong></div>
                  <div className="text-amber-900">
                    Fairness Flag: Female <strong>{Math.round(info.section3_ablations.diabetes_early_section_3_2.cohort_stats.gender_positive_rates.Female * 100)}%</strong> vs Male <strong>{Math.round(info.section3_ablations.diabetes_early_section_3_2.cohort_stats.gender_positive_rates.Male * 100)}%</strong> pos ({Math.round(info.section3_ablations.diabetes_early_section_3_2.gender_fairness_flag.gender_share_of_total_shap * 1000) / 10}% SHAP share)
                  </div>
                </div>
              </div>

              {/* §3.3 CKD */}
              <div className="p-3 rounded bg-white border border-outline-variant space-y-1.5">
                <div className="font-bold text-on-surface">§3.3 Apollo CKD (N=400, No Sex Column / No CKD-EPI)</div>
                <div className="font-mono space-y-0.5">
                  <div>Full 24 feat: <strong>AUC {info.section3_ablations.ckd_section_3_3.ablations.full_24_features_lightgbm.roc_auc}</strong></div>
                  <div>Drop Direct Renal (sc,bu,sg,al,su): <strong>AUC {info.section3_ablations.ckd_section_3_3.ablations.no_direct_renal_markers.roc_auc}</strong> (Acc {info.section3_ablations.ckd_section_3_3.ablations.no_direct_renal_markers.accuracy})</div>
                  <div>Soft Non-Circular Only (16 feat): <strong>AUC {info.section3_ablations.ckd_section_3_3.ablations.soft_non_circular_signals_only.roc_auc}</strong></div>
                  <div>Cleaning Log: {info.section3_ablations.ckd_section_3_3.cleaning_summary.whitespace_or_tab_trimmed} tab/whitespace trims, {info.section3_ablations.ckd_section_3_3.cleaning_summary.empty_strings_coerced_to_nan} empty-&gt;NaN</div>
                </div>
              </div>
            </div>
          </div>
        )}

        {/* §3.4 Synthetic ED Audit + §3.5/§3.6 Canonical Schema & MIMIC Boundary */}
        {info?.ed_triage_synthetic_audit && (
          <div className="p-4 rounded bg-rose-50/60 border border-rose-300 space-y-2 text-xs">
            <div className="font-bold text-rose-900 uppercase tracking-wider text-[11px]">
              §3.4 ED Triage [SYNTHETIC] Provenance, Lineage GroupKFold &amp; §3.5/§3.6 Schema Integration
            </div>
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-4 text-[11px]">
              <div className="p-3 rounded bg-white border border-rose-200 font-mono space-y-1">
                <div className="font-sans font-bold text-rose-950">
                  SYNTHETIC Forensics: {info.ed_triage_synthetic_audit.synthetic_provenance.original_mimic_demo_rows_estimate} orig demo rows -&gt; 4,000 rows ({info.ed_triage_synthetic_audit.synthetic_provenance.augmented_unseen_chiefcomplaints_count} unseen CCs; odd RR {info.ed_triage_synthetic_audit.synthetic_provenance.original_odd_resprate_fraction} -&gt; {info.ed_triage_synthetic_audit.synthetic_provenance.augmented_odd_resprate_fraction})
                </div>
                <div>ED-B Naive CV [SYNTHETIC] (clone leak): <strong>AUC {info.ed_triage_synthetic_audit.tasks["ED-B_high_acuity_SYNTHETIC"].naive_5x3_cv_SYNTHETIC.roc_auc}</strong></div>
                <div>ED-B StratifiedGroupKFold ({info.ed_triage_synthetic_audit.synthetic_provenance.unique_reconstructed_source_groups} parent stays) [SYNTHETIC]: <strong>AUC {info.ed_triage_synthetic_audit.tasks["ED-B_high_acuity_SYNTHETIC"].groupkfold_source_lineage_SYNTHETIC.roc_auc}</strong></div>
                <div>Real-data sanity check (n={info.ed_triage_synthetic_audit.tasks["ED-B_high_acuity_SYNTHETIC"].real_data_sanity_check.n_samples} original rows only): <strong>AUC {info.ed_triage_synthetic_audit.tasks["ED-B_high_acuity_SYNTHETIC"].real_data_sanity_check.roc_auc}</strong></div>
                <div className="text-amber-900">ED-A (Admission): {info.ed_triage_synthetic_audit.tasks["ED-A_admission"].status} (awaiting edstays.csv)</div>
              </div>
              <div className="p-3 rounded bg-white border border-outline-variant space-y-1 text-on-surface-variant">
                <div className="font-bold text-on-surface">§3.5 MIMIC-IV Demo Adapter &amp; §3.6 Canonical Harmonisation</div>
                <div><code>configs/canonical_schema.yaml</code> harmonises shared clinical intake fields across datasets (LOINC/SNOMED kept null unless verified; never guessed).</div>
                <div><code>MimicDemoRelationalAdapter</code> implements relational loading, lab dictionary &amp; ICD-10 lookups, ED linkage, and FHIR R4 Bundle generation (awaiting ODbL demo CSVs in <code>data/raw/mimic_demo/</code>; never used for headline modelling).</div>
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
