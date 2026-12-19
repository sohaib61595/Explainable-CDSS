import React from "react";
import { AlertTriangle, CheckCircle2, XCircle, BookOpen, ShieldAlert } from "lucide-react";

const VERBATIM_S9 =
  "Research prototype for educational and decision-support research purposes. Not a medical device. Not validated for clinical use. It does not diagnose, treat, or replace clinical judgement. Predictions come from models trained on small, non-Pakistani-primary-care datasets (see each module's training population) and may be inaccurate for your patient. Explanations show how the model reached a score, not why the patient is ill.";

const PRESCRIBED_STEPS = [
  {
    step: "1. Verify Units Before Entry",
    detail: "Enter Serum Creatinine in mg/dL (not µmol/L), Temperature in °F [90–109°F] (not °C), and Platelets in k/µL. Mismatched units trigger Compliance Gate alerts.",
  },
  {
    step: "2. Never Bypass Safety Fallbacks",
    detail: "If the Compliance Gate or Kill-Switch suppresses scores (missing ≥5/9 inputs, impossible vitals, or manual override), rely strictly on bedside assessment and direct examination.",
  },
  {
    step: "3. Check Cohort Origin & Prior Shift",
    detail: "Only Heart Failure (Faisalabad) is Pakistani data. For Early-Stage Diabetes, adjust the expected community prevalence slider rather than assuming the 61.5% hospital sample prior.",
  },
  {
    step: "4. Read Explanations as Associational Only",
    detail: "TreeSHAP, LIME, EBM, and What-If sensitivities reflect how the statistical model weighted features — NOT causal biology or proof that altering a lab value changes patient outcome.",
  },
  {
    step: "5. Confirm Clinically With Gold-Standard Testing",
    detail: "Order confirmatory laboratory tests (FPG/HbA1c, serial eGFR/uACR, echocardiography) and inspect cited clinical guidelines (all marked Pending clinician review).",
  },
];

const DOS = [
  "Use for academic study, XAI evaluation, and supervised decision-support research.",
  "Always read the probability together with its uncertainty interval and risk band symbol.",
  "Record clinician disagreements or overrides into the tamper-evident SHA-256 audit chain.",
  "Treat ED Triage Queue outputs strictly as SYNTHETIC pipeline/latency demonstrations.",
];

const DONTS = [
  "DO NOT rely on this tool as a medical professional or autonomous diagnostic verdict.",
  "DO NOT initiate, modify, or stop any medication, dose, or procedure from these scores.",
  "DO NOT route emergency patients or withhold urgent care based on a low score.",
  "DO NOT upload or store real patient CNIC, phone, email, or identifiable records.",
];

const GUIDELINE_REFS = [
  { id: "KDIGO-2024", topic: "CKD Evaluation & Management (eGFR + uACR)", source: "KDIGO 2024 · DOI: 10.1016/j.kint.2023.10.018" },
  { id: "ADA-2024", topic: "Standards of Care in Diabetes — Screening & HbA1c", source: "ADA 2024 · DOI: 10.2337/dc24-S002" },
  { id: "ESC-2021", topic: "Acute & Chronic Heart Failure Diagnosis", source: "ESC 2021 · DOI: 10.1093/eurheartj/ehab368" },
  { id: "WHO-PEN-2020", topic: "Essential NCD Primary Care Interventions", source: "WHO 2020 · ISBN: 978-92-4-000922-6" },
];

export default function UsageGuideAndNotice() {
  return (
    <div className="space-y-6">
      {/* Prominent Non-Reliance Notice */}
      <div className="bg-rose-50 border-2 border-rose-300 rounded-lg p-5">
        <div className="flex items-start gap-3">
          <ShieldAlert className="w-6 h-6 text-rose-700 shrink-0 mt-0.5" />
          <div className="space-y-2">
            <h2 className="text-base font-bold text-rose-900 uppercase tracking-wide">
              Mandatory Notice — Do Not Rely On This Tool As A Medical Professional
            </h2>
            <p className="text-sm font-medium text-rose-950 leading-relaxed">{VERBATIM_S9}</p>
            <p className="text-xs text-rose-800">
              All legal, ethical, diagnostic, and therapeutic responsibility remains exclusively with a qualified treating clinician.
            </p>
          </div>
        </div>
      </div>

      {/* Prescribed Operating Protocol */}
      <div className="bg-surface-container-lowest border border-outline-variant rounded-lg p-5">
        <div className="flex items-center gap-2 font-bold text-sm text-on-surface mb-3">
          <AlertTriangle className="w-4 h-4 text-primary" />
          <span>Prescribed Safe-Use Protocol (How To Operate This Tool Properly)</span>
        </div>
        <div className="space-y-2.5">
          {PRESCRIBED_STEPS.map((item) => (
            <div key={item.step} className="border border-outline-variant rounded-md p-3 bg-surface-container-low/40">
              <div className="text-xs font-bold text-primary">{item.step}</div>
              <div className="text-xs text-on-surface-variant mt-0.5">{item.detail}</div>
            </div>
          ))}
        </div>
      </div>

      {/* Do's and Don'ts */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
        <div className="bg-surface-container-lowest border border-emerald-200 rounded-lg p-5">
          <h3 className="font-bold text-sm text-emerald-800 mb-3 flex items-center gap-1.5">
            <CheckCircle2 className="w-4 h-4" /> Prescribed / Intended Uses
          </h3>
          <ul className="space-y-2 text-xs text-on-surface">
            {DOS.map((txt) => (
              <li key={txt} className="flex items-start gap-2">
                <CheckCircle2 className="w-3.5 h-3.5 text-emerald-600 shrink-0 mt-0.5" />
                <span>{txt}</span>
              </li>
            ))}
          </ul>
        </div>
        <div className="bg-surface-container-lowest border border-rose-200 rounded-lg p-5">
          <h3 className="font-bold text-sm text-rose-800 mb-3 flex items-center gap-1.5">
            <XCircle className="w-4 h-4" /> Prohibited Uses (Do Not Rely On This Tool)
          </h3>
          <ul className="space-y-2 text-xs text-on-surface">
            {DONTS.map((txt) => (
              <li key={txt} className="flex items-start gap-2">
                <XCircle className="w-3.5 h-3.5 text-rose-600 shrink-0 mt-0.5" />
                <span>{txt}</span>
              </li>
            ))}
          </ul>
        </div>
      </div>

      {/* Offline Guideline References */}
      <div className="bg-surface-container-lowest border border-outline-variant rounded-lg p-5">
        <div className="flex items-center justify-between gap-2 mb-3">
          <h3 className="font-bold text-sm text-on-surface flex items-center gap-1.5">
            <BookOpen className="w-4 h-4 text-primary" /> Referenced Offline Clinical Guidelines (Non-Prescriptive)
          </h3>
          <span className="text-[10px] font-bold px-2 py-0.5 rounded bg-amber-50 text-amber-800 border border-amber-200">
            Pending clinician review
          </span>
        </div>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-3 text-xs">
          {GUIDELINE_REFS.map((g) => (
            <div key={g.id} className="border border-outline-variant rounded p-3 bg-surface-container-low/40">
              <div className="font-bold text-on-surface">[{g.id}] {g.topic}</div>
              <div className="text-[11px] font-mono text-on-surface-variant mt-1">{g.source}</div>
            </div>
          ))}
        </div>
        <p className="text-[11px] text-on-surface-variant mt-3">
          Unopened local Pakistan protocols (PCS, PES, MoNHSR&amp;C) are tracked as <code>TODO-VERIFY</code> stubs in <code>src/cdss/evidence/kb/pakistan_moh_stubs.yaml</code> and are excluded from verified display.
        </p>
      </div>
    </div>
  );
}
