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
      <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4 bg-white p-5 rounded-lg border border-outline-variant shadow-xs">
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

        <div className="flex items-center gap-2 text-xs">
          <button
            onClick={onBackToRisk}
            className="flex items-center gap-1.5 px-3 py-2 rounded bg-surface-container-low hover:bg-surface-container text-on-surface border border-outline-variant font-semibold"
          >
            <ArrowLeft className="w-4 h-4" />
            <span>Back to Step 2</span>
          </button>
          <button
            onClick={() => window.print()}
            className="flex items-center gap-1.5 px-3 py-2 rounded bg-surface-container-low hover:bg-surface-container text-on-surface border border-outline-variant font-semibold"
          >
            <Printer className="w-4 h-4" />
            <span>Print Report</span>
          </button>
          <button
            onClick={onExportFHIR}
            className="flex items-center gap-1.5 px-4 py-2 bg-primary hover:bg-primary-container text-white rounded font-bold shadow-xs"
          >
            <Download className="w-4 h-4" />
            <span>Export FHIR R4</span>
          </button>
        </div>
      </div>

      {/* Explicit Disjoint-Cohort Panel Disclosure (§2.1 #4) & Provenance Caveat (§3) */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4 text-xs">
        <div className="bg-primary/5 border border-primary/30 rounded-lg p-4 flex items-start gap-3">
          <Info className="w-5 h-5 text-primary shrink-0 mt-0.5" />
          <div className="text-on-surface-variant leading-relaxed">
            <strong className="text-primary block mb-0.5 uppercase tracking-wide text-[11px]">
              Architecture Disclosure — Independent Per-Disease Cohorts (§2.1 #4)
            </strong>
            {modelsInfo?.disjoint_cohorts_disclosure ||
              "Each condition below is scored by an independent, leak-free pipeline trained on its own disjoint clinical cohort (no patient overlaps between CKD, Diabetes, Heart Failure, and ED Triage). Scores are aligned side-by-side behind one panel rather than via a joint multi-label model."}
          </div>
        </div>
        <div className="bg-amber-50 border border-amber-300 rounded-lg p-4 flex items-start gap-3">
          <AlertTriangle className="w-5 h-5 text-amber-700 shrink-0 mt-0.5" />
          <div className="text-amber-950 leading-relaxed">
            <strong className="text-amber-900 block mb-0.5 uppercase tracking-wide text-[11px]">
              Geographic Provenance Caveat (§3)
            </strong>
            {modelsInfo?.provenance_caveat ||
              "Only the Heart Failure dataset (Faisalabad) is Pakistani. Diabetes is from Sylhet, Bangladesh; CKD is from Apollo Hospitals, Tamil Nadu, India; ED Triage is from MIMIC-IV ED (USA). Applicability is regional/South-Asian relevance pending local validation (e.g., HAAZIQ)."}
          </div>
        </div>
      </div>

      {/* Filter and Sort Toolbar */}
      <div className="bg-white p-4 rounded-lg border border-outline-variant shadow-xs flex flex-wrap items-center justify-between gap-4 text-xs">
        <div className="flex items-center gap-1.5 overflow-x-auto pb-1">
          <span className="text-outline font-semibold mr-1">System:</span>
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
              className={`px-3 py-1 rounded font-semibold transition-all ${
                filterOrgan === key
                  ? "bg-primary text-white shadow-xs"
                  : "bg-surface-container-low text-on-surface hover:bg-surface-container"
              }`}
            >
              {lbl}
            </button>
          ))}
        </div>

        <button
          onClick={() => setSortBy(sortBy === "prob" ? "acuity" : "prob")}
          className="flex items-center gap-1.5 px-3 py-1 rounded bg-surface-container border border-outline-variant hover:bg-surface-container-high font-semibold text-primary"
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

          return (
            <div
              key={item.id}
              className={`bg-white rounded-lg border p-5 shadow-xs flex flex-col justify-between ${
                isCritical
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
                      className={`h-full transition-all duration-500 rounded-full ${
                        isCritical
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
                          className={`font-mono font-bold ${
                            tel.alert ? "text-rose-700" : "text-on-surface"
                          }`}
                        >
                          {tel.val}
                        </span>
                      </div>
                    ))}
                  </div>
                )}
              </div>

              <div className="mt-4 pt-3 border-t border-outline-variant text-[11px] text-on-surface-variant leading-relaxed bg-surface-container-low p-2.5 rounded space-y-2">
                <div>
                  <span className="font-bold text-on-surface block mb-0.5">
                    Evidence Pointer (Non-Prescriptive §9):
                  </span>
                  {item.guideline}
                </div>
                {item.prior_shift_warning && (
                  <div className="p-2 rounded bg-white border border-amber-200 text-[10px] text-amber-900 font-mono">
                    {item.prior_shift_warning}
                  </div>
                )}
                {item.synthetic_disclosure && (
                  <div className="p-2 rounded bg-rose-50 border border-rose-200 text-[10px] text-rose-900 font-mono">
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
      <div className="bg-white p-5 rounded-lg border border-outline-variant shadow-xs">
        <div className="flex items-center gap-2 mb-3 pb-2 border-b border-outline-variant">
          <GitBranch className="w-4 h-4 text-primary" />
          <h2 className="text-sm font-bold text-on-surface uppercase tracking-wider">
            Clinical Multimorbidity Context Notes (Informational Only)
          </h2>
        </div>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-xs text-on-surface-variant leading-relaxed">
          <div className="p-3 rounded bg-surface-container-low border border-outline-variant">
            <strong className="text-on-surface block mb-1">Cardiorenal Overlap Context</strong>
            Shared creatinine and blood-pressure drivers affect both CKD and Heart Failure estimators; examine cardiorenal fluid balance prior to clinical decisions (KDIGO 2024; ESC 2021).
          </div>
          <div className="p-3 rounded bg-surface-container-low border border-outline-variant">
            <strong className="text-on-surface block mb-1">Glycemic-Vascular Trajectory</strong>
            Hyperglycemia and osmotic symptoms elevate metabolic endpoints and correlate with renal microvascular burden (ADA 2024).
          </div>
          <div className="p-3 rounded bg-surface-container-low border border-outline-variant">
            <strong className="text-on-surface block mb-1">Clinician Sovereignty (§9)</strong>
            This horizontal screen aligns independent condition pipelines onto one view without making automated composite treatment orders.
          </div>
        </div>
      </div>
    </div>
  );
}
