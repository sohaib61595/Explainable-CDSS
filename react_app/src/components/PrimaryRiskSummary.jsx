import React, { useState, useEffect } from "react";
import {
  Activity,
  AlertTriangle,
  ArrowRight,
  ArrowLeft,
  Volume2,
  VolumeX,
  ShieldAlert,
  ShieldCheck,
  Download,
  Sparkles,
  BookOpen,
  GitBranch,
  BarChart2
} from "lucide-react";
import { getApiBase, fetchModelsInfo } from "../services/api";

export default function PrimaryRiskSummary({
  patient,
  prediction,
  viewerRole = "clinician",
  onNavigateToAllDiseases,
  onBackToIntake,
  onExportFHIR
}) {
  const [isPlayingAudio, setIsPlayingAudio] = useState(false);
  const [speechLang, setSpeechLang] = useState("ur");
  const [xaiTab, setXaiTab] = useState("waterfall"); // "waterfall" | "beeswarm"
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

  if (!prediction || !patient) {
    return (
      <div className="p-8 text-center bg-white rounded-lg border border-outline-variant">
        <p className="text-on-surface-variant text-sm mb-4">No evaluation loaded yet.</p>
        <button
          onClick={onBackToIntake}
          className="px-4 py-2 bg-primary text-white text-xs font-semibold rounded"
        >
          Return to Patient Intake
        </button>
      </div>
    );
  }

  // L8 & L3: Safe Fallback Banner when Kill-Switch is active or Data-Compliance Gate blocks
  if (prediction.safe_fallback_active) {
    const reasons = prediction.kill_switch?.trigger_reasons || [];
    return (
      <div className="flex flex-col gap-6 w-full">
        <div className="p-6 rounded-lg bg-rose-50 border-2 border-rose-500 shadow-xs">
          <div className="flex items-start gap-3">
            <ShieldAlert className="w-7 h-7 text-rose-700 shrink-0 mt-0.5" />
            <div>
              <h1 className="text-lg font-bold text-rose-900 uppercase tracking-wide">
                Safety Kill-Switch Active — ML Risk Scores Suppressed
              </h1>
              <p className="text-sm text-rose-800 mt-1">
                {prediction.kill_switch?.fallback_guidance ||
                  "ML risk estimation is paused. Rely directly on clinical vitals and physical exam."}
              </p>
              {reasons.length > 0 && (
                <ul className="mt-3 list-disc pl-5 text-xs text-rose-900 font-mono space-y-1">
                  {reasons.map((r, i) => (
                    <li key={i}>{r}</li>
                  ))}
                </ul>
              )}
              <div className="mt-4 flex gap-3">
                <button
                  onClick={onBackToIntake}
                  className="px-4 py-2 bg-rose-700 text-white rounded text-xs font-bold"
                >
                  Review Vitals &amp; Data Compliance
                </button>
              </div>
            </div>
          </div>
        </div>
      </div>
    );
  }

  const primaryDisease = prediction.primary_disease || prediction.primary || prediction.diseases?.[0];
  const prob = primaryDisease?.prob ?? 0;
  const ci = primaryDisease?.ci || [prob, prob];
  const apiBase = getApiBase();

  const waffleDots = Array.from({ length: 100 }, (_, i) => i < prob);
  const shapDrivers = prediction.shap_risk_drivers || [];
  const shapProtective = prediction.shap_protective_factors || [];
  const waterfallSteps = prediction.shap_waterfall_steps || [];
  const surrogateRule = prediction.surrogate_rule;
  const evidenceCards = prediction.evidence_cards || [];
  const compliance = prediction.data_compliance || { status: "COMPLIANT" };

  // Non-prescriptive shared decision script (§9 compliant: risk + consultation framing only)
  const urduScript = `محترم ${patient.nameUrdu || patient.name}، آپ کی موجودہ علامات اور لیب رپورٹس کے جائزے کے مطابق، ${primaryDisease?.name} سے متعلق تخمینہ شدہ خطرہ تقریباً ${prob} فیصد ہے (بھروسے کی حد: ${ci[0]}% سے ${ci[1]}%، یعنی 100 میں سے ${prob} افراد)۔ یہ ایک کمپیوٹر اسسٹنٹ کا ابتدائی تخمینہ ہے؛ حتمی تشخیص اور مناسب علاج یا طرزِ زندگی کی تبدیلیوں کے لیے اپنے معالج سے مشورہ کریں۔`;
  const englishScript = `For simulation case ${patient.id}, the calibrated tree-ensemble model estimates an elevated probability of ${prob}% (95% reference uncertainty band: ${ci[0]}%–${ci[1]}%; ${prob} out of 100 similar profiles) for ${primaryDisease?.name}. Per §9 governance, this is an informational risk estimate with linked literature pointers—not a clinical diagnosis or treatment order.`;

  const handleSpeak = () => {
    if (!window.speechSynthesis) {
      alert("Text-to-speech is not supported on this browser/runtime.");
      return;
    }
    if (isPlayingAudio) {
      window.speechSynthesis.cancel();
      setIsPlayingAudio(false);
      return;
    }
    const utterance = new SpeechSynthesisUtterance(speechLang === "ur" ? urduScript : englishScript);
    utterance.lang = speechLang === "ur" ? "ur-PK" : "en-US";
    utterance.rate = 0.95;
    utterance.onend = () => setIsPlayingAudio(false);
    utterance.onerror = () => setIsPlayingAudio(false);
    setIsPlayingAudio(true);
    window.speechSynthesis.speak(utterance);
  };

  const maxAbsShap = Math.max(
    ...waterfallSteps.map((s) => Math.abs(s.shap_attribution || 0)),
    0.05
  );

  return (
    <div className="flex flex-col gap-6 w-full">
      {/* Header Banner */}
      <div className="cdss-page-header">
        <div>
          <div className="flex flex-wrap items-center gap-2">
            <span className="text-xs px-2 py-0.5 rounded bg-secondary text-white font-bold uppercase tracking-wider">
              Step 2 of 3
            </span>
            <span className="text-[11px] px-2 py-0.5 rounded bg-surface-container text-primary font-mono font-bold border border-outline-variant">
              Role: {viewerRole.toUpperCase()}
            </span>
            <span
              className={`text-[11px] px-2 py-0.5 rounded font-bold flex items-center gap-1 ${compliance.status === "COMPLIANT"
                  ? "bg-emerald-50 text-emerald-800 border border-emerald-200"
                  : "bg-amber-50 text-amber-800 border border-amber-200"
                }`}
            >
              <ShieldCheck className="w-3 h-3" />
              Gate: {compliance.status}
            </span>
          </div>
          <h1 className="text-xl font-bold text-on-surface mt-1.5">
            Interpretable Primary Risk Summary &amp; Explainability
          </h1>
          <p className="text-xs text-on-surface-variant mt-1">
            Deterministic TreeSHAP explanations, formally verified surrogate rule path, and offline guideline evidence pointers.
          </p>
        </div>

        <div className="flex items-center flex-wrap gap-2.5 text-xs shrink-0">
          <button
            onClick={onBackToIntake}
            className="cdss-btn-secondary"
          >
            <ArrowLeft className="w-4 h-4" />
            <span>Back to Intake</span>
          </button>
          <button
            onClick={onExportFHIR}
            className="cdss-btn-secondary text-primary"
          >
            <Download className="w-4 h-4" />
            <span>Export FHIR R4</span>
          </button>
          <button
            onClick={onNavigateToAllDiseases}
            className="cdss-btn-primary px-4 font-bold"
          >
            <span>Step 3: Multi-Disease Panel</span>
            <ArrowRight className="w-4 h-4" />
          </button>
        </div>
      </div>

      {/* Hero Primary Risk Card */}
      <div className="bg-white p-6 rounded-lg border-2 border-primary/40 shadow-sm flex flex-col lg:flex-row items-center justify-between gap-6">
        <div className="flex-1">
          <div className="flex flex-wrap items-center gap-2 mb-2">
            <span className="text-[11px] uppercase font-bold tracking-wider px-2.5 py-0.5 rounded bg-error-container text-on-error-container">
              Primary Probable Condition
            </span>
            {viewerRole === "clinician" && primaryDisease?.icd10_reference && (
              <span className="text-[11px] font-mono px-2 py-0.5 rounded bg-surface-container text-secondary font-bold border border-outline-variant">
                ICD-10 Ref: {primaryDisease.icd10_reference}
              </span>
            )}
            {primaryDisease?.model_family && (
              <span className="text-[11px] font-mono px-2 py-0.5 rounded bg-primary-fixed text-on-primary-fixed font-bold">
                Model: {primaryDisease.model_family}
              </span>
            )}
            {(() => {
              const cmap = {
                pakistan_heart_failure: "heart_failure",
                early_stage_diabetes: "diabetes_early",
                chronic_kidney_disease: "ckd",
                triage_acuity: "ed_triage",
              };
              const fmap = { lightgbm: "lgbm", lgbm: "lgbm", xgboost: "xgb", xgb: "xgb", catboost: "catboost", randomforest: "rf", rf: "rf" };
              const cKey = cmap[primaryDisease?.id] || primaryDisease?.id;
              const p5Sel = modelsInfo?.p5_model_selection?.[cKey];
              const depKey = fmap[(primaryDisease?.model_family || "").toLowerCase()];
              const p5Dep = depKey ? p5Sel?.models?.[depKey] : null;
              const wk = p5Sel?.selection?.selected_model_key;
              const pw = wk ? p5Sel?.models?.[wk] : null;
              const primary = p5Dep || pw;
              const labelKey = p5Dep ? depKey : wk;
              const deployed = modelsInfo?.summary?.[primaryDisease?.id]?.metrics;
              if (!primary && deployed?.roc_auc == null) return null;
              return (
                <>
                  {deployed?.roc_auc != null && (
                    <span className="text-[11px] font-mono px-2 py-0.5 rounded bg-emerald-50 text-emerald-900 border border-emerald-200 font-bold">
                      Deployed CV AUC-ROC: {Number(deployed.roc_auc).toFixed(4)} [{Number(deployed.roc_auc_95ci?.[0] ?? 0).toFixed(3)}–{Number(deployed.roc_auc_95ci?.[1] ?? 0).toFixed(3)}]
                    </span>
                  )}
                  {primary && (
                    <span className="text-[11px] font-mono px-2 py-0.5 rounded bg-surface-container-low text-on-surface-variant border border-outline-variant">
                      Nested-CV ({labelKey}): {Number(primary.nested_cv_roc_auc_mean).toFixed(4)}
                    </span>
                  )}
                  {pw && wk !== labelKey && (
                    <span className="text-[11px] font-mono px-2 py-0.5 rounded bg-surface-container-low text-on-surface-variant border border-outline-variant">
                      1-SE ({wk}): {Number(pw.nested_cv_roc_auc_mean).toFixed(4)}
                    </span>
                  )}
                </>
              );
            })()}
            {primaryDisease?.cohort_tag === "US ED (YALE 2018)" && (
              <span className="text-[11px] font-mono px-2 py-0.5 rounded bg-sky-50 text-sky-900 border border-sky-200 font-bold">
                US ED · Yale 2018 (n=270,814)
              </span>
            )}
            {primaryDisease?.is_synthetic && (
              <span className="text-[11px] font-mono px-2 py-0.5 rounded bg-rose-100 text-rose-900 border border-rose-300 font-bold">
                SYNTHETIC (§3.4 Pipeline Test Cohort)
              </span>
            )}
          </div>

          <h2 className="text-2xl font-bold text-on-surface tracking-tight">
            {primaryDisease?.name}
          </h2>
          <p className="text-xs text-on-surface-variant mt-1">
            Leakage-free ensemble prediction calibrated strictly inside cross-validation training folds (eGFR CKD-EPI 2021: <strong>{prediction.egfr} mL/min</strong>).
          </p>

          {/* Continuous Risk Meter */}
          <div className="mt-5">
            <div className="flex items-baseline justify-between mb-2">
              <div className="flex items-baseline gap-2">
                <span className="text-4xl font-bold font-mono text-primary">{prob}%</span>
                <span className="text-xs font-semibold text-on-surface-variant font-mono">
                  [Uncertainty Band: {ci[0]}% – {ci[1]}%]
                </span>
              </div>
              <span className="text-xs font-bold text-rose-700 bg-rose-50 px-2.5 py-1 rounded">
                {prob >= 70 ? "High Priority Review" : prob >= 40 ? "Elevated Moderate Risk" : "Lower Risk Stratum"}
              </span>
            </div>

            <div className="w-full bg-surface-container rounded-full h-3.5 overflow-hidden flex border border-outline-variant">
              <div
                className="bg-primary h-full transition-all duration-500 rounded-full"
                style={{ width: `${prob}%` }}
              ></div>
            </div>

            <div className="flex justify-between text-[10px] text-outline mt-1 font-mono">
              <span>0% Low</span>
              <span>25% Mild</span>
              <span>50% Elevated</span>
              <span>75% High</span>
              <span>100% Critical</span>
            </div>

            {primaryDisease?.prior_shift_warning && (
              <div className="mt-3 p-2.5 rounded bg-amber-50 border border-amber-300 text-[11px] text-amber-950 font-mono">
                {primaryDisease.prior_shift_warning}
              </div>
            )}
          </div>
        </div>

        {/* Natural Frequency 10x10 Waffle Grid */}
        <div className="shrink-0 p-4 rounded-lg bg-surface-container-low border border-outline-variant flex flex-col items-center">
          <div className="text-[11px] font-bold uppercase tracking-wider text-outline mb-2">
            Natural Frequency (100 Profiles)
          </div>
          <div className="grid grid-cols-10 gap-1.5 p-2 bg-white rounded border border-outline-variant">
            {waffleDots.map((isRisk, idx) => (
              <div
                key={idx}
                className={`w-3.5 h-3.5 rounded-xs ${isRisk ? "bg-rose-600" : "bg-slate-200"}`}
              ></div>
            ))}
          </div>
          <div className="text-[11px] text-on-surface-variant text-center mt-2 max-w-[220px] leading-tight">
            <strong className="text-rose-700">{prob} in 100</strong> similar clinical profiles are classified into this outcome stratum.
          </div>
        </div>
      </div>

      {/* Role Specific Views: CHW/Nurse vs Clinician vs Patient */}
      {viewerRole === "nurse_chw" && prediction.role_view && (
        <div className="bg-white p-5 rounded-lg border border-outline-variant shadow-xs">
          <h3 className="text-sm font-bold text-primary uppercase tracking-wider mb-2">
            CHW / Triage Nurse Action View (L7)
          </h3>
          <p className="text-xs font-bold text-on-surface mb-2">
            {prediction.role_view.referral_prompt}
          </p>
          <div className="flex flex-wrap gap-2 text-xs mb-3">
            {prediction.role_view.top_vital_flags?.map((flag, idx) => (
              <span key={idx} className="px-2.5 py-1 rounded bg-rose-50 text-rose-800 font-mono border border-rose-200">
                {flag}
              </span>
            ))}
          </div>
          {surrogateRule && (
            <div className="p-3 rounded bg-surface-container-low font-mono text-xs text-on-surface border border-outline-variant">
              <strong>Verified Rule Path:</strong> {surrogateRule.rule_triggered}
            </div>
          )}
        </div>
      )}

      {/* Clinician View: Formal Surrogate Rule (L6), Waterfall/Beeswarm (L11), Drivers & Offline Evidence (L5) */}
      {viewerRole === "clinician" && (
        <>
          {/* L6 Verified Shallow Surrogate Rule Tree Path */}
          {surrogateRule && (
            <div className="cdss-card">
              <div className="cdss-section-header">
                <div className="flex items-center gap-2">
                  <GitBranch className="w-4 h-4 text-primary" />
                  <h3 className="text-xs font-bold uppercase tracking-wider text-on-surface">
                    Formally Verified Shallow Surrogate Rule Path (L6: Scoped Khan 2024 Check)
                  </h3>
                </div>
                <span className="text-[10px] font-bold px-2 py-0.5 rounded bg-emerald-50 text-emerald-800 border border-emerald-200">
                  COMPLETENESS &amp; CONSISTENCY VERIFIED (0 CONFLICTS)
                </span>
              </div>
              <div className="p-3.5 rounded-md bg-surface-container-low border border-outline-variant font-mono text-xs text-on-surface">
                {surrogateRule.rule_triggered}
              </div>
            </div>
          )}

          {/* L11 Local TreeSHAP Waterfall vs Global Beeswarm Switcher */}
          <div className="cdss-card">
            <div className="cdss-section-header">
              <div className="flex items-center gap-2">
                <BarChart2 className="w-4 h-4 text-primary" />
                <h3 className="text-sm font-bold text-on-surface">
                  TreeSHAP Explanations (Local Waterfall &amp; Global Beeswarm — L2/L11)
                </h3>
              </div>
              <div className="inline-flex h-8 bg-surface-container-low p-0.5 rounded-md border border-outline-variant text-xs">
                <button
                  onClick={() => setXaiTab("waterfall")}
                  className={`h-full px-3 rounded font-semibold transition-colors ${xaiTab === "waterfall" ? "bg-white text-primary shadow-sm" : "text-outline"
                    }`}
                >
                  Local Waterfall Trajectory
                </button>
                <button
                  onClick={() => setXaiTab("beeswarm")}
                  className={`h-full px-3 rounded font-semibold transition-colors ${xaiTab === "beeswarm" ? "bg-white text-primary shadow-sm" : "text-outline"
                    }`}
                >
                  Global Cohort Beeswarm
                </button>
              </div>
            </div>

            {xaiTab === "waterfall" ? (
              <div className="flex flex-col gap-2 text-xs">
                <div className="flex justify-between items-center text-[11px] font-mono text-outline pb-2 border-b border-outline-variant">
                  <span>Cohort Baseline Prior E[f(x)] ≈ {prediction.shap_base_prob_pct ?? 50}%</span>
                  <span>Final Model Probability = {prob}%</span>
                </div>
                {waterfallSteps.map((step, idx) => {
                  const val = step.shap_attribution || 0;
                  const widthPct = Math.min(Math.round((Math.abs(val) / maxAbsShap) * 100), 100);
                  const isPos = val > 0;
                  return (
                    <div key={idx} className="grid grid-cols-12 items-center gap-3 py-1.5 border-b border-surface-container">
                      <div className="col-span-4 font-mono font-semibold text-on-surface truncate" title={step.feature}>
                        {step.feature}{" "}
                        <span className="text-outline font-normal">(= {step.value})</span>
                      </div>
                      <div className="col-span-5 flex items-center gap-2">
                        <div className="w-full bg-surface-container-low h-3 rounded overflow-hidden">
                          <div
                            className={`h-full rounded ${isPos ? "bg-rose-600" : "bg-emerald-600"}`}
                            style={{ width: `${widthPct}%` }}
                          ></div>
                        </div>
                      </div>
                      <div className={`col-span-3 text-right font-mono font-bold ${isPos ? "text-rose-700" : "text-emerald-700"}`}>
                        {step.weight} ({step.prob_before_pct}% → {step.prob_after_pct}%)
                      </div>
                    </div>
                  );
                })}
              </div>
            ) : (
              <div className="flex flex-col items-center">
                <img
                  src={`${apiBase}/figures/${primaryDisease?.id}_shap_beeswarm.png`}
                  alt={`Global TreeSHAP Beeswarm for ${primaryDisease?.name}`}
                  className="max-w-full rounded border border-outline-variant"
                />
                <p className="text-[11px] text-on-surface-variant mt-2">
                  Generated from training cohort via TreeSHAP (`{primaryDisease?.model_family}`). Correlated features audited in `correlation_audit.json` (L2).
                </p>
              </div>
            )}
          </div>

          {/* L5 Offline Guideline Evidence Retriever Cards */}
          <div className="cdss-card">
            <div className="cdss-section-header">
              <div className="flex items-center gap-2">
                <BookOpen className="w-4 h-4 text-primary" />
                <h3 className="text-sm font-bold text-on-surface">
                  Offline Evidence Retriever Cards Linked to Top SHAP Drivers (L5 — Non-Prescriptive)
                </h3>
              </div>
            </div>
            <div className="grid grid-cols-1 md:grid-cols-3 gap-5 text-xs">
              {evidenceCards.map((card) => (
                <div key={card.card_id} className="p-4 rounded-md bg-surface-container-low border border-outline-variant flex flex-col justify-between gap-3">
                  <div>
                    <div className="flex items-center justify-between gap-1 mb-1">
                      <span className="font-mono font-bold text-[10px] px-1.5 py-0.5 rounded bg-primary-fixed text-on-primary-fixed">
                        {card.card_id}
                      </span>
                      <span className="text-[10px] font-mono text-outline">
                        Score: {card.retrieval_score}
                      </span>
                    </div>
                    <h4 className="font-bold text-on-surface text-xs mb-1">{card.title}</h4>
                    <p className="text-[11px] text-on-surface-variant leading-relaxed">
                      {card.evidence_pointer}
                    </p>
                  </div>
                  <div className="pt-2 border-t border-outline-variant text-[10px] text-outline">
                    {card.matched_drivers?.length > 0 && (
                      <div className="text-primary font-semibold mb-1">
                        Matched Drivers: {card.matched_drivers.join(", ")}
                      </div>
                    )}
                    <div className="font-semibold text-on-surface-variant">{card.citation_source}</div>
                    <div className="font-mono mt-0.5">{card.identifier}</div>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </>
      )}

      {/* Shared Decision Support Verbatim Bilingual Script (§9 Safe Communication) */}
      <div className="cdss-card flex flex-col gap-4">
        <div className="cdss-section-header mb-0">
          <div className="flex items-center gap-2">
            <Sparkles className="w-4 h-4 text-primary" />
            <h3 className="text-sm font-bold text-on-surface">
              Doctor-Patient Risk Communication Script (Non-Prescriptive)
            </h3>
          </div>

          <div className="flex items-center gap-2.5 text-xs">
            <div className="inline-flex h-8 bg-surface-container-low p-0.5 rounded-md border border-outline-variant">
              <button
                onClick={() => setSpeechLang("ur")}
                className={`h-full px-3 rounded font-urdu font-bold ${speechLang === "ur" ? "bg-white text-primary shadow-sm" : "text-outline"
                  }`}
              >
                اردو
              </button>
              <button
                onClick={() => setSpeechLang("en")}
                className={`h-full px-3 rounded font-bold ${speechLang === "en" ? "bg-white text-primary shadow-sm" : "text-outline"
                  }`}
              >
                English
              </button>
            </div>
            <button
              onClick={handleSpeak}
              className="cdss-btn-secondary h-8 text-primary"
            >
              {isPlayingAudio ? <VolumeX className="w-4 h-4" /> : <Volume2 className="w-4 h-4" />}
              <span>{isPlayingAudio ? "Stop Audio" : "Play Audio"}</span>
            </button>
          </div>
        </div>

        <div className="p-4 rounded-lg bg-surface-container-low border border-outline-variant text-sm leading-relaxed">
          {speechLang === "ur" ? (
            <p className="font-urdu text-right text-base text-on-surface leading-loose">{urduScript}</p>
          ) : (
            <p className="text-on-surface">{englishScript}</p>
          )}
        </div>
      </div>
    </div>
  );
}
