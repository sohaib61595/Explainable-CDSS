import React, { useEffect, useState } from "react";
import {
  HeartPulse,
  Thermometer,
  Droplets,
  Activity,
  AlertTriangle,
  ArrowRight,
  Download,
  UserPlus,
  ShieldAlert,
  CheckSquare,
  FileText,
} from "lucide-react";
import { fetchModelsInfo } from "../services/api";

function getRiskMeta(prob, fallbackActive) {
  if (fallbackActive) {
    return {
      label: "Fallback Active",
      pill: "bg-rose-100 text-rose-800 border-rose-200",
      dot: "bg-rose-500",
    };
  }
  if (prob >= 70) {
    return {
      label: "High Priority",
      pill: "bg-[#FEE2E2] text-[#B91C1C] border-rose-200",
      dot: "bg-[#E04F4F]",
    };
  }
  if (prob >= 40) {
    return {
      label: "Moderate",
      pill: "bg-[#FEF0D8] text-[#9A4A07] border-amber-200",
      dot: "bg-[#E8A334]",
    };
  }
  return {
    label: "Routine",
    pill: "bg-[#DDF5EE] text-[#0E6254] border-emerald-200",
    dot: "bg-[#15937A]",
  };
}

export default function ClinicianDashboard({
  patients,
  selectedPatient,
  prediction,
  onSelectPatient,
  onAddNewPatient,
  onNavigateToIntake,
  onNavigateToRisk,
  onNavigateToAllDiseases,
  onExportFHIR,
}) {
  const [modelsInfo, setModelsInfo] = useState(null);

  useEffect(() => {
    let active = true;
    fetchModelsInfo().then((m) => {
      if (active && m) setModelsInfo(m);
    });
    return () => {
      active = false;
    };
  }, []);

  const primary = prediction?.primary_disease || prediction?.diseases?.[0];
  const fallbackActive = Boolean(prediction?.safe_fallback_active);
  const topProb = primary?.prob ?? 0;
  const riskMeta = getRiskMeta(topProb, fallbackActive);

  const diseasesSorted = [...(prediction?.diseases || [])].sort(
    (a, b) => (b.prob ?? 0) - (a.prob ?? 0)
  );

  const symptomPills = [
    selectedPatient?.chestTightness && "Chest tightness",
    selectedPatient?.dyspnea && "Shortness of breath",
    selectedPatient?.edema && "Pedal edema",
    selectedPatient?.polyuria && "Polyuria",
    selectedPatient?.fatigue && "Fatigue / weakness",
  ].filter(Boolean);

  const evCards = prediction?.evidence_cards || [];

  // Real deployed CV AUC-ROC values from /api/models-info (fallback to nested-CV)
  const deployedSummary = modelsInfo?.summary || {};
  const p5 = modelsInfo?.p5_model_selection || {};
  const trendBars = [
    { label: "HF", sub: "CatBoost", val: deployedSummary.pakistan_heart_failure?.metrics?.roc_auc ?? p5.heart_failure?.models?.catboost?.nested_cv_roc_auc_mean ?? null },
    { label: "DM", sub: "XGBoost", val: deployedSummary.early_stage_diabetes?.metrics?.roc_auc ?? p5.diabetes_early?.models?.xgb?.nested_cv_roc_auc_mean ?? null },
    { label: "CKD*", sub: "LightGBM", val: deployedSummary.chronic_kidney_disease?.metrics?.roc_auc ?? p5.ckd?.models?.lgbm?.nested_cv_roc_auc_mean ?? null },
    { label: "ED†", sub: "LightGBM", val: deployedSummary.triage_acuity?.metrics?.roc_auc ?? p5.ed_triage?.models?.lgbm?.nested_cv_roc_auc_mean ?? null },
  ];

  const cMap = {
    pakistan_heart_failure: { key: "heart_failure", fam: "catboost" },
    early_stage_diabetes: { key: "diabetes_early", fam: "xgb" },
    chronic_kidney_disease: { key: "ckd", fam: "lgbm" },
    triage_acuity: { key: "ed_triage", fam: "lgbm" },
  };

  return (
    <div className="grid grid-cols-1 xl:grid-cols-12 gap-5 w-full">
      {/* Left Main Column */}
      <div className="xl:col-span-8 flex flex-col gap-5">
        {/* Active Patient Hero Card */}
        <div className="cdss-card p-6">
          <div className="flex flex-wrap items-start justify-between gap-3 mb-5">
            <div>
              <h2 className="text-xl font-bold text-on-surface tracking-tight">
                Active Patient: {selectedPatient?.name} ({selectedPatient?.age}
                {selectedPatient?.sex === "Female" ? "F" : "M"})
              </h2>
              <p className="text-xs text-on-surface-variant mt-1 font-mono">
                ID: {selectedPatient?.id} · {selectedPatient?.tehsil || "Primary Care Simulation"}
              </p>
            </div>
            <div className="flex items-center gap-2">
              <span
                className={`px-3.5 py-1 rounded-full text-xs font-bold border ${riskMeta.pill}`}
              >
                {riskMeta.label}
              </span>
            </div>
          </div>

          {/* 4 Vitals Mini-Tiles */}
          <div className="grid grid-cols-2 md:grid-cols-4 gap-3 mb-4">
            <div className="p-3.5 rounded-xl bg-white border border-outline-variant">
              <div className="flex items-center gap-1.5 text-xs text-on-surface-variant mb-1.5">
                <Activity className="w-3.5 h-3.5 text-primary" />
                <span>BP</span>
              </div>
              <div className="text-lg font-bold text-on-surface font-mono">
                {selectedPatient?.sys ?? "—"}/{selectedPatient?.dia ?? "—"}{" "}
                <span className="text-[11px] font-sans font-medium text-outline">mmHg</span>
              </div>
            </div>
            <div className="p-3.5 rounded-xl bg-white border border-outline-variant">
              <div className="flex items-center gap-1.5 text-xs text-on-surface-variant mb-1.5">
                <HeartPulse className="w-3.5 h-3.5 text-primary" />
                <span>HR</span>
              </div>
              <div className="text-lg font-bold text-on-surface font-mono">
                {selectedPatient?.hr ?? "—"}{" "}
                <span className="text-[11px] font-sans font-medium text-outline">bpm</span>
              </div>
            </div>
            <div className="p-3.5 rounded-xl bg-white border border-outline-variant">
              <div className="flex items-center gap-1.5 text-xs text-on-surface-variant mb-1.5">
                <Thermometer className="w-3.5 h-3.5 text-primary" />
                <span>Temp</span>
              </div>
              <div className="text-lg font-bold text-on-surface font-mono">
                {selectedPatient?.temp ?? "—"}{" "}
                <span className="text-[11px] font-sans font-medium text-outline">°F</span>
              </div>
            </div>
            <div className="p-3.5 rounded-xl bg-white border border-outline-variant">
              <div className="flex items-center gap-1.5 text-xs text-on-surface-variant mb-1.5">
                <Droplets className="w-3.5 h-3.5 text-primary" />
                <span>SpO2</span>
              </div>
              <div className="text-lg font-bold text-on-surface font-mono">
                {selectedPatient?.spo2 ?? "—"}%
              </div>
            </div>
          </div>

          {/* Symptom Pills + Quick Actions */}
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex flex-wrap gap-2">
              {symptomPills.length > 0 ? (
                symptomPills.map((s) => (
                  <span
                    key={s}
                    className="px-3 py-1 rounded-full bg-surface-container-low border border-outline-variant text-xs font-medium text-on-surface-variant"
                  >
                    {s}
                  </span>
                ))
              ) : (
                <span className="text-xs text-outline italic">No active symptom flags recorded</span>
              )}
            </div>
            <div className="flex items-center gap-2">
              <button onClick={onNavigateToIntake} className="cdss-btn-secondary">
                Edit Vitals &amp; Labs
              </button>
              <button onClick={onNavigateToRisk} className="cdss-btn-primary">
                <span>Full Risk &amp; XAI</span>
                <ArrowRight className="w-3.5 h-3.5" />
              </button>
            </div>
          </div>
        </div>

        {/* Middle 2-Column Split: Risk Panel + Review Checklist */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
          {/* CDSS Risk Stratification (Real 4-Disease Scores) */}
          <div className="cdss-card flex flex-col justify-between">
            <div>
              <div className="flex items-center justify-between mb-4">
                <h3 className="text-base font-bold text-on-surface">
                  CDSS Risk Stratification
                </h3>
                <button
                  onClick={onNavigateToAllDiseases}
                  className="text-xs font-semibold text-primary hover:underline"
                >
                  View all →
                </button>
              </div>

              {fallbackActive ? (
                <div className="p-4 rounded-lg bg-rose-50 border border-rose-200 text-xs text-rose-900 flex items-start gap-2">
                  <ShieldAlert className="w-4 h-4 shrink-0 mt-0.5 text-rose-600" />
                  <span>
                    ML risk scores suppressed by Kill-Switch or Compliance Gate. Rely directly on bedside vitals and clinical exam.
                  </span>
                </div>
              ) : diseasesSorted.length > 0 ? (
                <div className="space-y-4">
                  {diseasesSorted.map((d, idx) => {
                    const meta = cMap[d.id];
                    const auc = deployedSummary[d.id]?.metrics?.roc_auc ?? (meta ? p5[meta.key]?.models?.[meta.fam]?.nested_cv_roc_auc_mean : null);
                    return (
                      <div key={d.id}>
                        <div className="flex items-center justify-between gap-2 text-xs mb-1.5">
                          <span className="font-medium text-on-surface truncate">
                            {d.id === "triage_acuity"
                              ? "ED Triage Acuity (ESI 1–2) [SYN]"
                              : d.name.replace(" Progression", "").replace(" Decompensation", "")}
                          </span>
                          <span className="font-bold font-mono text-on-surface shrink-0">
                            {d.prob}%
                          </span>
                        </div>
                        <div className="w-full h-2.5 bg-surface-container rounded-full overflow-hidden">
                          <div
                            className={`h-full rounded-full transition-all duration-500 ${
                              idx === 0 ? "bg-primary-container" : "bg-[#9EC4BD]"
                            }`}
                            style={{ width: `${Math.min(100, Math.max(2, d.prob))}%` }}
                          />
                        </div>
                        {auc != null && (
                          <div className="text-[10px] font-mono text-outline mt-1">
                            {d.model_family} · Deployed CV AUC {Number(auc).toFixed(4)}
                          </div>
                        )}
                      </div>
                    );
                  })}
                </div>
              ) : (
                <p className="text-xs text-on-surface-variant">
                  Evaluating patient telemetry against local CPU pipelines…
                </p>
              )}
            </div>
          </div>

          {/* Non-Prescriptive Review Actions (§9 Compliant) */}
          <div className="cdss-card flex flex-col justify-between">
            <div>
              <h3 className="text-base font-bold text-on-surface mb-4">
                Review Checklist (§9 Non-Prescriptive)
              </h3>
              <ul className="space-y-3 text-sm text-on-surface">
                <li className="flex items-start gap-2.5">
                  <CheckSquare className="w-4 h-4 text-primary shrink-0 mt-0.5" />
                  <div>
                    <div className="text-xs font-semibold">
                      Verify compliance gate ({prediction?.data_compliance?.status || "COMPLIANT"})
                    </div>
                    <div className="text-[11px] text-outline">
                      Check units (mg/dL, °F) &amp; missingness before trusting scores
                    </div>
                  </div>
                </li>
                {evCards.slice(0, 2).map((c) => (
                  <li key={c.id} className="flex items-start gap-2.5">
                    <FileText className="w-4 h-4 text-primary shrink-0 mt-0.5" />
                    <div>
                      <div className="text-xs font-semibold">{c.title}</div>
                      <div className="text-[11px] text-outline">
                        Offline reference card · Pending clinician review
                      </div>
                    </div>
                  </li>
                ))}
                {evCards.length === 0 && (
                  <li className="flex items-start gap-2.5">
                    <FileText className="w-4 h-4 text-primary shrink-0 mt-0.5" />
                    <div className="text-xs text-on-surface-variant">
                      Open Full Risk &amp; XAI to inspect TreeSHAP drivers &amp; linked guideline cards.
                    </div>
                  </li>
                )}
              </ul>
            </div>

            <div className="flex items-center justify-end gap-2 mt-5 pt-3 border-t border-outline-variant">
              <button onClick={onExportFHIR} className="cdss-btn-secondary">
                <Download className="w-3.5 h-3.5" />
                <span>FHIR R4</span>
              </button>
              <button onClick={onNavigateToRisk} className="cdss-btn-primary">
                <span>Inspect XAI</span>
                <ArrowRight className="w-3.5 h-3.5" />
              </button>
            </div>
          </div>
        </div>

        {/* Bottom Governance Banner (Truthful §9 / Separability / Synthetic Notice) */}
        <div
          className={`rounded-xl border px-5 py-3.5 flex items-center gap-3 text-xs ${
            fallbackActive
              ? "bg-rose-50 border-rose-300 text-rose-900"
              : "bg-[#FEF6E4] border-[#F2D59B] text-[#7A4309]"
          }`}
        >
          <AlertTriangle className="w-4 h-4 shrink-0" />
          <span className="leading-relaxed">
            {fallbackActive ? (
              <>
                <strong>Kill-Switch / Compliance Gate Active:</strong> Automated ML scores suppressed. Verify patient vitals directly at bedside.
              </>
            ) : (
              <>
                <strong>Research Notice (§9 &amp; Provenance):</strong> Not a medical device or diagnosis. Only Heart Failure (Faisalabad, n=299) is Pakistani; CKD shows near-separable circularity (slope 9.553); Diabetes requires prior-shift recalibration; ED Triage is US hospital data (Yale 2018, n=270,814).
              </>
            )}
          </span>
        </div>
      </div>

      {/* Right Sidebar Column: Patient Queue + Real AUC-ROC Chart */}
      <div className="xl:col-span-4 flex flex-col gap-5">
        {/* Patient Queue Card */}
        <div className="cdss-card p-5">
          <div className="flex items-center justify-between mb-4">
            <h3 className="text-base font-bold text-on-surface">Patient Queue</h3>
            <button
              onClick={onAddNewPatient}
              className="inline-flex items-center gap-1 text-xs font-semibold text-primary hover:underline"
            >
              <UserPlus className="w-3.5 h-3.5" />
              <span>Add</span>
            </button>
          </div>
          <div className="space-y-2.5">
            {patients.map((p) => {
              const isSelected = p.id === selectedPatient?.id;
              const pill =
                p.statusType === "error"
                  ? { label: "Pending", cls: "bg-[#FEE2E2] text-[#B91C1C]", dot: "bg-[#E04F4F]" }
                  : p.statusType === "success"
                    ? { label: "Ready", cls: "bg-[#DDF5EE] text-[#0E6254]", dot: "bg-[#15937A]" }
                    : { label: "Queued", cls: "bg-[#FEF0D8] text-[#9A4A07]", dot: "bg-[#E8A334]" };
              return (
                <button
                  key={p.id}
                  onClick={() => onSelectPatient(p)}
                  className={`w-full flex items-center justify-between gap-2 px-3.5 py-3 rounded-xl border text-left transition-all ${
                    isSelected
                      ? "bg-[#E7F4F1] border-primary/50 shadow-xs"
                      : "bg-white border-outline-variant hover:bg-surface-container-low"
                  }`}
                >
                  <div className="flex items-center gap-2.5 min-w-0">
                    <span className={`w-2.5 h-2.5 rounded-full shrink-0 ${pill.dot}`} />
                    <div className="min-w-0">
                      <div className="text-xs font-semibold text-on-surface truncate">
                        {p.name}
                      </div>
                      <div className="text-[10px] font-mono text-outline truncate">
                        {p.id} · {p.age}y {p.sex?.[0]}
                      </div>
                    </div>
                  </div>
                  <span
                    className={`px-2.5 py-0.5 rounded-full text-[10px] font-bold shrink-0 ${pill.cls}`}
                  >
                    {pill.label}
                  </span>
                </button>
              );
            })}
          </div>
        </div>

        {/* Real Model AUC-ROC Mini Visualization */}
        <div className="cdss-card p-5">
          <div className="flex items-center justify-between mb-3">
            <h3 className="text-base font-bold text-on-surface">
              Deployed AUC-ROC
            </h3>
            <span className="text-[10px] font-mono text-outline">Nested-CV</span>
          </div>
          <svg viewBox="0 0 260 135" className="w-full h-36" role="img" aria-label="Deployed CV AUC-ROC across four cohorts">
            <defs>
              <linearGradient id="cpArea" x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%" stopColor="#0E6254" stopOpacity="0.22" />
                <stop offset="100%" stopColor="#0E6254" stopOpacity="0.02" />
              </linearGradient>
            </defs>
            {[25, 55, 85, 110].map((y) => (
              <line key={y} x1="12" y1={y} x2="248" y2={y} stroke="#E4ECF1" strokeWidth="1" />
            ))}
            {trendBars.map((b, i) => {
              const x = 28 + i * 60;
              const v = b.val ?? 0;
              const barH = Math.max(4, Math.round(v * 82));
              const y = 110 - barH;
              return (
                <g key={b.label}>
                  <rect
                    x={x}
                    y={y}
                    width="34"
                    height={barH}
                    rx="6"
                    fill={i === 3 ? "#8AB5AD" : "#0E6254"}
                  />
                  <text
                    x={x + 17}
                    y={y - 5}
                    textAnchor="middle"
                    fill="#0F1F33"
                    fontSize="9.5"
                    fontWeight="700"
                    fontFamily="JetBrains Mono, monospace"
                  >
                    {b.val != null ? b.val.toFixed(2) : "—"}
                  </text>
                  <text
                    x={x + 17}
                    y={124}
                    textAnchor="middle"
                    fill="#4D6075"
                    fontSize="10"
                    fontWeight="700"
                  >
                    {b.label}
                  </text>
                  <text
                    x={x + 17}
                    y={134}
                    textAnchor="middle"
                    fill="#76879B"
                    fontSize="7.5"
                  >
                    {b.sub}
                  </text>
                </g>
              );
            })}
          </svg>
          <p className="text-[10px] text-outline mt-2 leading-relaxed">
            *CKD near-separable circularity. †ED Triage is US hospital data (Yale-New Haven ED, Hong 2018; n=270,814).
          </p>
        </div>
      </div>
    </div>
  );
}
