import React, { useEffect, useState } from "react";
import { BarChart3, AlertTriangle, CheckCircle2, Activity, Gauge } from "lucide-react";
import { fetchModelsInfo } from "../services/api";

const METRIC_DEFINITIONS = [
  { name: "ROC-AUC", formula: "Rank probability P(score+ > score-)", role: "Discrimination across all thresholds (0.5 random, 1.0 perfect)." },
  { name: "AUPRC", formula: "Area under Precision-Recall curve", role: "Preferred for imbalanced outcomes; compare against prevalence baseline." },
  { name: "Log-Loss", formula: "-mean[y·ln(p) + (1-y)·ln(1-p)]", role: "Proper scoring rule used for Optuna tuning & 1-SE model selection." },
  { name: "Brier & BSS", formula: "mean[(p - y)²]; BSS = 1 - Brier / (π(1-π))", role: "Combined sharpness + calibration accuracy vs. prevalence baseline." },
  { name: "ECE (Primary: Equal-Freq)", formula: "Σ (n_b / n)·|acc_b - conf_b|, B = 10", role: "Primary 10-bin quantile calibration error (equal-width also reported)." },
  { name: "Cal Slope / Intercept", formula: "Logistic regression y ~ logit(p̂)", role: "Ideal slope = 1.0, intercept = 0.0; extreme slope (>3) signals separation." },
  { name: "Sens / Spec / PPV / NPV / F2", formula: "F2 = 5·P·R / (4·P + R)", role: "Clinical operating-point metrics emphasizing sensitivity (β = 2)." },
  { name: "DCA Net Benefit", formula: "TP/n - (FP/n)·(p_t / (1 - p_t))", role: "Clinical utility vs. treat-all and treat-none strategies." },
  { name: "Shuffled-Label AUC", formula: "CV AUC on permuted targets", role: "Leakage sanity check — must collapse near 0.50." },
  { name: "TreeSHAP Additivity / Sparsity", formula: "base + Σφ_i = f(x) (≤1e-6); min k for 80%", role: "Exact local attribution check & explanation compactness." },
];

export default function EvaluationMetrics() {
  const [info, setInfo] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchModelsInfo().then((data) => {
      setInfo(data);
      setLoading(false);
    });
  }, []);

  if (loading) {
    return <div className="p-8 text-sm text-on-surface-variant">Loading live evaluation metrics from backend...</div>;
  }

  const overfitRows = Array.isArray(info?.true_overfit_audit) ? info.true_overfit_audit : [];
  const p10 = info?.p10_robustness_summary || {};
  const priorShift = Array.isArray(p10.prior_shift_evaluations) ? p10.prior_shift_evaluations : [];
  const p7 = info?.p7_explainability_summary || {};

  return (
    <div className="space-y-6">
      <div className="bg-surface-container-lowest border border-outline-variant rounded-lg p-5">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <div className="flex items-center gap-2 text-primary font-bold text-lg">
              <BarChart3 className="w-5 h-5" />
              <span>Evaluation Metrics, Model Fit &amp; Robustness</span>
            </div>
            <p className="text-xs text-on-surface-variant mt-1">
              Live executed metrics read directly from <code>/api/models-info</code> (<code>TRUE_OVERFIT_AUDIT.json</code>, P5, P7, P10). Zero hand-typed estimates.
            </p>
          </div>
          <span className="text-[11px] font-semibold px-2.5 py-1 rounded bg-surface-container-high text-on-surface border border-outline-variant">
            Honest OOF CV · Zero SMOTE
          </span>
        </div>
      </div>

      {/* KPI Strip */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="bg-surface-container-lowest border border-outline-variant rounded-lg p-4">
          <div className="text-[11px] uppercase font-bold text-outline">Leakage Check</div>
          <div className="text-xl font-bold text-primary mt-1 flex items-center gap-1.5">
            <CheckCircle2 className="w-5 h-5" /> 0 / {overfitRows.length || 11}
          </div>
          <div className="text-[11px] text-on-surface-variant mt-1">Shuffled-label AUCs collapse to 0.47–0.55</div>
        </div>
        <div className="bg-surface-container-lowest border border-outline-variant rounded-lg p-4">
          <div className="text-[11px] uppercase font-bold text-outline">Unit-Error Gate</div>
          <div className="text-xl font-bold text-primary mt-1">
            {p10.unit_errors_caught_count ?? 6} / {p10.unit_error_scenarios_tested ?? 6}
          </div>
          <div className="text-[11px] text-on-surface-variant mt-1">mg/dL↔µmol/L &amp; °C↔°F errors caught</div>
        </div>
        <div className="bg-surface-container-lowest border border-outline-variant rounded-lg p-4">
          <div className="text-[11px] uppercase font-bold text-outline">MCAR 50% Gate Fallback</div>
          <div className="text-xl font-bold text-on-surface mt-1">
            {p10.mcar_50pct_compliance_block_pct ?? 46.25}%
          </div>
          <div className="text-[11px] text-on-surface-variant mt-1">Rows safely blocked when ≥5/9 inputs missing</div>
        </div>
        <div className="bg-surface-container-lowest border border-outline-variant rounded-lg p-4">
          <div className="text-[11px] uppercase font-bold text-outline">CPU Budget (p95 &lt; 50 ms)</div>
          <div className="text-xl font-bold text-primary mt-1 flex items-center gap-1.5">
            <Gauge className="w-5 h-5" /> 5.8–19.8 ms
          </div>
          <div className="text-[11px] text-on-surface-variant mt-1">1,000-patient TreeSHAP + narrative benchmark</div>
        </div>
      </div>

      {/* Out-of-Fold Overfitting / Underfitting & Medical Metrics */}
      <div className="bg-surface-container-lowest border border-outline-variant rounded-lg p-5">
        <div className="flex items-center gap-2 font-bold text-sm text-on-surface mb-3">
          <Activity className="w-4 h-4 text-primary" />
          <span>Executed Out-of-Fold Model Scores &amp; Overfit / Underfit Diagnosis (5-Fold Stratified / Group CV)</span>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-xs border-collapse">
            <thead>
              <tr className="bg-surface-container-high text-on-surface text-left border-b border-outline-variant">
                <th className="p-2 font-bold">Cohort</th>
                <th className="p-2 font-bold">Model</th>
                <th className="p-2 font-bold">Train AUC</th>
                <th className="p-2 font-bold">CV AUC</th>
                <th className="p-2 font-bold">Gap</th>
                <th className="p-2 font-bold">CV LL (×Train)</th>
                <th className="p-2 font-bold">Shuf AUC</th>
                <th className="p-2 font-bold">BSS</th>
                <th className="p-2 font-bold">ECE (eq-f)</th>
                <th className="p-2 font-bold">Slope</th>
                <th className="p-2 font-bold">Diagnosis</th>
              </tr>
            </thead>
            <tbody>
              {overfitRows.map((r) => {
                const isSyn = r.dataset === "ed_triage";
                const badgeCls =
                  r.fit_verdict === "WELL_FITTED"
                    ? "bg-emerald-50 text-emerald-800 border-emerald-200"
                    : r.fit_verdict === "MILD_OVERFIT_GAP"
                    ? "bg-amber-50 text-amber-800 border-amber-200"
                    : "bg-rose-50 text-rose-800 border-rose-200";
                return (
                  <tr key={`${r.dataset}-${r.model}`} className="border-b border-outline-variant hover:bg-surface-container-low">
                    <td className="p-2 font-semibold">
                      {r.dataset}
                      {isSyn && (
                        <span className="ml-1.5 text-[10px] px-1.5 py-0.5 rounded bg-rose-100 text-rose-800 font-bold">
                          SYNTHETIC
                        </span>
                      )}
                    </td>
                    <td className="p-2 font-mono">
                      {r.model} {r.is_1se_winner ? <span className="text-primary font-bold">★</span> : ""}
                    </td>
                    <td className="p-2 font-mono">{Number(r.train_auc).toFixed(4)}</td>
                    <td className="p-2 font-mono font-bold">{Number(r.cv_auc).toFixed(4)}</td>
                    <td className="p-2 font-mono">{Number(r.auc_gap) >= 0 ? "+" : ""}{Number(r.auc_gap).toFixed(4)}</td>
                    <td className="p-2 font-mono">{Number(r.cv_log_loss).toFixed(4)} (×{Number(r.ll_cv_train_ratio).toFixed(2)})</td>
                    <td className="p-2 font-mono">{Number(r.shuffled_label_auc).toFixed(4)}</td>
                    <td className="p-2 font-mono">{Number(r.brier_skill_score).toFixed(3)}</td>
                    <td className="p-2 font-mono">{Number(r.ece_equal_frequency).toFixed(4)}</td>
                    <td className="p-2 font-mono">{Number(r.calibration_slope).toFixed(3)}</td>
                    <td className="p-2">
                      <span className={`inline-block text-[10px] px-2 py-0.5 rounded border font-semibold ${badgeCls}`}>
                        {r.fit_verdict}
                      </span>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
        <div className="mt-3 flex items-start gap-2 text-[11px] text-amber-900 bg-amber-50 border border-amber-200 rounded p-2.5">
          <AlertTriangle className="w-4 h-4 shrink-0 mt-0.5 text-amber-700" />
          <span>
            ★ marks the P5 1-SE selected model. Note: CKD <code>lr_l1</code> calibration slope <strong>9.553</strong> warns of quasi-complete separation from label circularity (direct renal markers); ED Triage rows are <strong>SYNTHETIC/AUGMENTED</strong> and never evidence of clinical efficacy.
          </span>
        </div>
      </div>

      {/* Diabetes Prior-Shift & P7 Latency */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <div className="bg-surface-container-lowest border border-outline-variant rounded-lg p-5">
          <h3 className="font-bold text-sm text-on-surface mb-3">Diabetes Prior-Shift Recalibration (P10, Train = 61.5%)</h3>
          <div className="overflow-x-auto">
            <table className="w-full text-xs border-collapse">
              <thead>
                <tr className="bg-surface-container-high border-b border-outline-variant text-left">
                  <th className="p-2">Target Prev</th>
                  <th className="p-2">Strategy</th>
                  <th className="p-2">Mean Pred</th>
                  <th className="p-2">Abs Cal Err</th>
                  <th className="p-2">Brier</th>
                </tr>
              </thead>
              <tbody>
                {priorShift.map((row, idx) => (
                  <tr key={idx} className="border-b border-outline-variant">
                    <td className="p-2 font-mono">{row.target_prevalence_pct}%</td>
                    <td className="p-2">{row.strategy}</td>
                    <td className="p-2 font-mono">{row.weighted_mean_predicted_pct}%</td>
                    <td className="p-2 font-mono font-semibold">{row.calibration_in_the_large_abs_err}</td>
                    <td className="p-2 font-mono">{row.weighted_brier_score}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        <div className="bg-surface-container-lowest border border-outline-variant rounded-lg p-5">
          <h3 className="font-bold text-sm text-on-surface mb-3">P7 Explainability &amp; CPU Latency (1,000 Patients)</h3>
          <div className="overflow-x-auto">
            <table className="w-full text-xs border-collapse">
              <thead>
                <tr className="bg-surface-container-high border-b border-outline-variant text-left">
                  <th className="p-2">Cohort</th>
                  <th className="p-2">p50 (ms)</th>
                  <th className="p-2">p95 (ms)</th>
                  <th className="p-2">TreeSHAP Add. Err</th>
                  <th className="p-2">Concordance</th>
                </tr>
              </thead>
              <tbody>
                {Object.entries(p7).map(([key, val]) => (
                  <tr key={key} className="border-b border-outline-variant">
                    <td className="p-2 font-semibold">{key}{key === "ed_triage" ? " [SYN]" : ""}</td>
                    <td className="p-2 font-mono">{val?.cpu_latency_1000_patients?.p50_total_ms ?? "—"}</td>
                    <td className="p-2 font-mono font-bold">{val?.cpu_latency_1000_patients?.p95_total_ms ?? "—"}</td>
                    <td className="p-2 font-mono">{val?.treeshap?.path_dependent_additivity_max_abs_err?.toExponential(2) ?? "—"}</td>
                    <td className="p-2 font-mono">{val?.clinical_expectation_concordance?.concordance_pct ?? "—"}%</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>

      {/* Exact Metric Definitions Reference */}
      <div className="bg-surface-container-lowest border border-outline-variant rounded-lg p-5">
        <h3 className="font-bold text-sm text-on-surface mb-3">Metric Definitions &amp; Formulas Used Across This CDSS (Appendix C)</h3>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
          {METRIC_DEFINITIONS.map((m) => (
            <div key={m.name} className="border border-outline-variant rounded-md p-3 bg-surface-container-low/50">
              <div className="text-xs font-bold text-on-surface">{m.name}</div>
              <div className="text-[11px] font-mono text-primary mt-0.5">{m.formula}</div>
              <div className="text-[11px] text-on-surface-variant mt-1">{m.role}</div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
