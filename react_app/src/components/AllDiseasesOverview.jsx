import React, { useState, useEffect } from "react";
import {
  ArrowLeft,
  Download,
  Printer,
  ShieldAlert,
  ArrowUpDown,
  GitBranch,
  CheckCircle2,
  Activity,
  Info,
  AlertTriangle,
  ExternalLink
} from "lucide-react";
import { fetchModelsInfo, getApiBase } from "../services/api";

export default function AllDiseasesOverview({
  patient,
  prediction,
  onBackToRisk,
  onExportFHIR
}) {
  const [sortBy, setSortBy] = useState("prob");
  const [filterOrgan, setFilterOrgan] = useState("all");
  const [modelsInfo, setModelsInfo] = useState(null);
  const apiBase = getApiBase();

  useEffect(() => {
    let active = true;
    fetchModelsInfo().then((m) => {
      if (active && m) setModelsInfo(m);
    });
    return () => {
      active = false;
    };
  }, []);

  if (!prediction || !patient) {
    return (
      <div className="p-8 text-center bg-white rounded-lg border border-outline-variant">
        <p className="text-on-surface-variant text-sm mb-4">No prediction data available.</p>
        <button
          onClick={onBackToRisk}
          className="px-4 py-2 bg-primary text-white text-xs font-semibold rounded"
        >
          Return to Risk Evaluation
        </button>
      </div>
    );
  }

  if (prediction.safe_fallback_active) {
    return (
      <div className="p-6 rounded-lg bg-rose-50 border-2 border-rose-500 text-rose-900 text-sm">
        <div className="font-bold flex items-center gap-2">
          <ShieldAlert className="w-5 h-5" />
          <span>Safety Kill-Switch Active — Multi-Disease Matrix Suppressed</span>
        </div>
        <p className="text-xs mt-1">{prediction.kill_switch?.fallback_guidance}</p>
      </div>
    );
  }

  const rawDiseases = prediction.diseases || [];
  const filtered = rawDiseases.filter((d) => {
    if (filterOrgan === "all") return true;
    return d.category === filterOrgan;
  });

  const sorted = [...filtered].sort((a, b) => {
    if (sortBy === "prob") return b.prob - a.prob;
    return b.acuity - a.acuity;
  });

  return (
    <div className="flex flex-col gap-6 w-full">
      {/* Header */}
      <div className="cdss-page-header">
        <div>
          <div className="flex items-center gap-2">
            <span className="text-xs px-2 py-0.5 rounded bg-primary text-white font-bold uppercase tracking-wider">
              Step 3 of 3
            </span>
            <h1 className="text-xl font-bold text-on-surface">
              Multi-Disease Comparative Risk Horizon (L11)
            </h1>
          </div>
          <p className="text-xs text-on-surface-variant mt-1">
            Calibrated risk probabilities, uncertainty bounds, model provenance, and optional ICD-10 reference codes across evaluated endpoints.
          </p>
        </div>

        <div className="flex items-center flex-wrap gap-2.5 text-xs shrink-0">
          <button
            onClick={onBackToRisk}
            className="cdss-btn-secondary"
          >
            <ArrowLeft className="w-4 h-4" />
            <span>Back to Step 2</span>
          </button>
          <button
            onClick={() => window.print()}
            className="cdss-btn-secondary"
          >
            <Printer className="w-4 h-4" />
            <span>Print Report</span>
          </button>
          <button
            onClick={onExportFHIR}
            className="cdss-btn-primary px-4 font-bold"
          >
            <Download className="w-4 h-4" />
            <span>Export FHIR R4</span>
          </button>
        </div>
      </div>

      {/* Explicit Disjoint-Cohort Panel Disclosure (§2.1 #4) & Provenance Caveat (§3) */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5 text-xs">
        <div className="bg-primary/5 border border-primary/30 rounded-lg p-5 flex items-start gap-3">
          <Info className="w-5 h-5 text-primary shrink-0 mt-0.5" />
          <div className="text-on-surface-variant leading-relaxed">
            <strong className="text-primary block mb-1 uppercase tracking-wide text-[11px]">
              Architecture Disclosure — Independent Per-Disease Cohorts (§2.1 #4)
            </strong>
            {modelsInfo?.disjoint_cohorts_disclosure ||
              "Each condition below is scored by an independent, leak-free pipeline trained on its own disjoint clinical cohort (no patient overlaps between CKD, Diabetes, Heart Failure, and ED Triage). Scores are aligned side-by-side behind one panel rather than via a joint multi-label model."}
          </div>
        </div>
        <div className="bg-amber-50 border border-amber-300 rounded-lg p-5 flex items-start gap-3">
          <AlertTriangle className="w-5 h-5 text-amber-700 shrink-0 mt-0.5" />
          <div className="text-amber-950 leading-relaxed">
            <strong className="text-amber-900 block mb-1 uppercase tracking-wide text-[11px]">
              Geographic Provenance Caveat (§3)
            </strong>
            {modelsInfo?.provenance_caveat ||
              "Only the Heart Failure dataset (Faisalabad) is Pakistani. Diabetes is from Sylhet, Bangladesh; CKD is from Apollo Hospitals, Tamil Nadu, India; ED Triage is from Yale-New Haven Health System, USA (Hong et al., 2018, CC BY 4.0; real adult visits). Applicability is regional/South-Asian relevance pending local validation (e.g., HAAZIQ)."}
          </div>
        </div>
      </div>

      {/* Filter and Sort Toolbar */}
      <div className="bg-white p-4 px-5 rounded-lg border border-outline-variant shadow-sm flex flex-wrap items-center justify-between gap-4 text-xs">
        <div className="flex items-center gap-2 overflow-x-auto">
          <span className="text-outline font-semibold mr-1 shrink-0">System:</span>
          {[
            ["all", `All Models (${rawDiseases.length})`],
            ["cardio", "Cardiovascular"],
            ["metabolic", "Endocrine / Metabolic"],
            ["renal", "Renal / Nephrology"],
            ["acute", "Acute / Triage"]
          ].map(([key, lbl]) => (
            <button
              key={key}
              onClick={() => setFilterOrgan(key)}
              className={`h-8 px-3 rounded-md whitespace-nowrap font-semibold transition-all ${filterOrgan === key
                  ? "bg-primary text-white shadow-sm"
                  : "bg-surface-container-low text-on-surface hover:bg-surface-container"
                }`}
            >
              {lbl}
            </button>
          ))}
        </div>

        <button
          onClick={() => setSortBy(sortBy === "prob" ? "acuity" : "prob")}
          className="inline-flex items-center gap-1.5 h-8 px-3 rounded-md bg-surface-container border border-outline-variant hover:bg-surface-container-high font-semibold text-primary shrink-0"
        >
          <ArrowUpDown className="w-3.5 h-3.5" />
          <span>{sortBy === "prob" ? "Sorted: Probability" : "Sorted: Acuity Tier"}</span>
        </button>
      </div>

      {/* Multi-Disease Cards Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
        {sorted.map((item) => {
          const ci = item.ci || [item.prob, item.prob];
          const isHigh = item.prob >= 50;
          const isCritical = item.prob >= 70;
          const tgAudit = modelsInfo?.too_good_to_be_true_audit?.[item.id];
          const expAudit = modelsInfo?.clinical_expectation_audit?.[item.id];
          const canonicalMap = {
            pakistan_heart_failure: "heart_failure",
            early_stage_diabetes: "diabetes_early",
            chronic_kidney_disease: "ckd",
            triage_acuity: "ed_triage",
          };
          const familyToP5Key = {
            lightgbm: "lgbm",
            lgbm: "lgbm",
            xgboost: "xgb",
            xgb: "xgb",
            catboost: "catboost",
            randomforest: "rf",
            rf: "rf",
          };
          const cKey = canonicalMap[item.id] || item.id;
          const p5Sel = modelsInfo?.p5_model_selection?.[cKey];
          const p5WinKey = p5Sel?.selection?.selected_model_key;
          const p5Win = p5WinKey ? p5Sel?.models?.[p5WinKey] : null;
          const depKey = familyToP5Key[(item.model_family || "").toLowerCase()];
          const p5Dep = depKey ? p5Sel?.models?.[depKey] : null;
          const deployed = modelsInfo?.summary?.[item.id]?.metrics;
          const qaWin = (modelsInfo?.true_overfit_audit || []).find(
            (r) => r.dataset === cKey && r.is_1se_winner
          );

          return (
            <div
              key={item.id}
              className={`bg-white rounded-lg border p-5 shadow-xs flex flex-col justify-between ${isCritical
                  ? "border-rose-300 ring-1 ring-rose-200"
                  : isHigh
                    ? "border-amber-300"
                    : "border-outline-variant"
                }`}
            >
              <div>
                <div className="flex flex-wrap items-center justify-between gap-2 mb-2">
                  <span className="text-[10px] font-bold uppercase tracking-wider px-2 py-0.5 rounded bg-surface-container text-on-surface-variant">
                    {item.organ}
                  </span>
                  <div className="flex flex-wrap items-center gap-1.5">
                    {item.model_family && (
                      <span className="text-[10px] font-mono font-bold px-2 py-0.5 rounded bg-primary-fixed text-on-primary-fixed">
                        {item.model_family}
                      </span>
                    )}
                    {item.icd10_reference && (
                      <span className="text-[10px] font-mono font-bold px-2 py-0.5 rounded bg-surface-container-low text-secondary border border-outline-variant">
                        ICD-10: {item.icd10_reference}
                      </span>
                    )}
                    {tgAudit?.triggered && (
                      <span
                        title={tgAudit.interpretation_warning}
                        className="text-[10px] font-bold px-2 py-0.5 rounded bg-amber-100 text-amber-900 border border-amber-300 flex items-center gap-1"
                      >
                        <AlertTriangle className="w-3 h-3" />
                        <span>Separability Caution (§6 P4.5)</span>
                      </span>
                    )}
                    {item.cohort_tag === "US ED (YALE 2018)" && (
                      <span
                        title={item.cohort_disclosure}
                        className="text-[10px] font-bold px-2 py-0.5 rounded bg-sky-50 text-sky-900 border border-sky-200"
                      >
                        US ED · YALE 2018
                      </span>
                    )}
                    {item.is_synthetic && (
                      <span
                        title={item.synthetic_disclosure}
                        className="text-[10px] font-bold px-2 py-0.5 rounded bg-rose-100 text-rose-900 border border-rose-300"
                      >
                        SYNTHETIC (§3.4)
                      </span>
                    )}
                  </div>
                </div>

                <h3 className="text-base font-bold text-on-surface">{item.name}</h3>
                {(deployed || p5Dep || p5Win) && (
                  <div className="mt-1.5 flex flex-wrap items-center gap-1.5 text-[11px] font-mono">
                    {deployed?.roc_auc != null && (
                      <span className="px-2 py-0.5 rounded bg-emerald-50 text-emerald-900 border border-emerald-200 font-bold">
                        Deployed CV AUC: {Number(deployed.roc_auc).toFixed(4)} [{Number(deployed.roc_auc_95ci?.[0] ?? 0).toFixed(3)}–{Number(deployed.roc_auc_95ci?.[1] ?? 0).toFixed(3)}]
                      </span>
                    )}
                    {p5Dep && (
                      <span className="px-2 py-0.5 rounded bg-surface-container-low text-on-surface-variant border border-outline-variant">
                        Nested-CV ({depKey}): {Number(p5Dep.nested_cv_roc_auc_mean).toFixed(4)}
                      </span>
                    )}
                    {p5Win && p5WinKey !== depKey && (
                      <span className="px-2 py-0.5 rounded bg-surface-container-low text-on-surface-variant border border-outline-variant">
                        P5 1-SE ({p5WinKey}): {Number(p5Win.nested_cv_roc_auc_mean).toFixed(4)}
                      </span>
                    )}
                    {qaWin && (
                      <span className="px-2 py-0.5 rounded bg-surface-container-low text-on-surface-variant border border-outline-variant">
                        5F QA AUC: {Number(qaWin.cv_auc).toFixed(4)}
                      </span>
                    )}
                  </div>
                )}

                <div className="my-4">
                  <div className="flex items-baseline justify-between mb-1.5">
                    <span className="text-3xl font-mono font-bold text-on-surface">
                      {item.prob}%
                    </span>
                    <span className="text-xs font-mono text-outline">
                      Uncertainty Band: [{ci[0]}% – {ci[1]}%]
                    </span>
                  </div>

                  <div className="w-full bg-surface-container rounded-full h-2.5 overflow-hidden">
                    <div
                      className={`h-full transition-all duration-500 rounded-full ${isCritical
                          ? "bg-rose-600"
                          : isHigh
                            ? "bg-amber-500"
                            : "bg-primary"
                        }`}
                      style={{ width: `${item.prob}%` }}
                    ></div>
                  </div>
                </div>

                {item.telemetry && (
                  <div className="flex flex-col gap-1.5 py-3 border-t border-outline-variant text-xs">
                    {item.telemetry.map((tel, idx) => (
                      <div key={idx} className="flex justify-between items-center text-[11px]">
                        <span className="text-on-surface-variant">{tel.label}:</span>
                        <span
                          className={`font-mono font-bold ${tel.alert ? "text-rose-700" : "text-on-surface"
                            }`}
                        >
                          {tel.val}
                        </span>
                      </div>
                    ))}
                  </div>
                )}
              </div>

              <div className="mt-4 p-3.5 border border-outline-variant/80 text-[11px] text-on-surface-variant leading-relaxed bg-surface-container-low rounded-md space-y-2">
                <div>
                  <span className="font-bold text-on-surface block mb-0.5">
                    Evidence Pointer (Non-Prescriptive §9):
                  </span>
                  {item.guideline}
                </div>
                {item.prior_shift_warning && (
                  <div className="p-2.5 rounded bg-white border border-amber-200 text-[10px] text-amber-900 font-mono">
                    {item.prior_shift_warning}
                  </div>
                )}
                {item.synthetic_disclosure && (
                  <div className="p-2.5 rounded bg-rose-50 border border-rose-200 text-[10px] text-rose-900 font-mono">
                    {item.synthetic_disclosure}
                  </div>
                )}
                <div className="flex flex-wrap items-center justify-between gap-2 pt-2 border-t border-outline-variant/60 text-[10px]">
                  <span className="font-mono">
                    Clinical Direction Audit (§6 P7.6):{" "}
                    <strong>
                      {expAudit ? `${expAudit.n_passed}/${expAudit.n_expectations_checked} PASS` : "N/A"}
                    </strong>
                  </span>
                  <a
                    href={`${apiBase}/figures/${item.id}_calibration_dca.html`}
                    target="_blank"
                    rel="noreferrer"
                    className="inline-flex items-center gap-1 font-bold text-primary hover:underline"
                  >
                    <span>Interactive Plotly DCA</span>
                    <ExternalLink className="w-3 h-3" />
                  </a>
                </div>
              </div>
            </div>
          );
        })}
      </div>

      {/* Multimorbidity Synergy Conceptual Context */}
      <div className="cdss-card">
        <div className="cdss-section-header">
          <div className="flex items-center gap-2">
            <GitBranch className="w-4 h-4 text-primary" />
            <h2 className="text-sm font-bold text-on-surface uppercase tracking-wider">
              Clinical Multimorbidity Context Notes (Informational Only)
            </h2>
          </div>
        </div>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-5 text-xs text-on-surface-variant leading-relaxed">
          <div className="cdss-tile">
            <strong className="text-on-surface block mb-1">Cardiorenal Overlap Context</strong>
            Shared creatinine and blood-pressure drivers affect both CKD and Heart Failure estimators; examine cardiorenal fluid balance prior to clinical decisions (KDIGO 2024; ESC 2021).
          </div>
          <div className="cdss-tile">
            <strong className="text-on-surface block mb-1">Glycemic-Vascular Trajectory</strong>
            Hyperglycemia and osmotic symptoms elevate metabolic endpoints and correlate with renal microvascular burden (ADA 2024).
          </div>
          <div className="cdss-tile">
            <strong className="text-on-surface block mb-1">Clinician Sovereignty (§9)</strong>
            This horizontal screen aligns independent condition pipelines onto one view without making automated composite treatment orders.
          </div>
        </div>
      </div>
    </div>
  );
}
