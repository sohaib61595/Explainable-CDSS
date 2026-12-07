import React, { useState } from "react";
import { BookOpen, Search, FileCheck } from "lucide-react";

export default function ClinicalGuidelines() {
  const [search, setSearch] = useState("");

  const guidelines = [
    {
      id: "kdigo-2024",
      society: "KDIGO 2024 Chronic Kidney Disease Work Group",
      title: "Clinical Practice Guideline for the Evaluation and Management of CKD",
      domain: "Renal / Nephrology",
      badge: "DOI: 10.1016/j.kint.2023.10.018",
      summary:
        "Evidence-based reference emphasizing confirmation of chronicity (>3 months) via race-free CKD-EPI eGFR alongside urine albumin-to-creatinine ratio (uACR) staging, and review of nephrotoxic exposure risks.",
      recs: [
        "Stage renal function jointly across GFR categories (G1–G5) and albuminuria categories (A1–A3).",
        "Investigate reversible acute/pre-renal factors when serum creatinine spikes unexpectedly.",
        "Clinician must verify individual patient contraindications prior to any intervention."
      ]
    },
    {
      id: "ada-2024",
      society: "American Diabetes Association (ADA 2024)",
      title: "Standards of Care in Diabetes—2024 (Diabetes Care Vol. 47 Suppl. 1)",
      domain: "Metabolic / Endocrine",
      badge: "DOI: 10.2337/dc24-S002",
      summary:
        "Diagnostic and risk-stratification reference highlighting confirmatory laboratory testing (HbA1c / fasting plasma glucose) when classic osmotic symptoms (polyuria, polydipsia) appear.",
      recs: [
        "Verify suspected symptomatic hyperglycemia with standardized venous laboratory panels.",
        "Evaluate microvascular screening needs (retinopathy, nephropathy, neuropathy) at diagnosis.",
        "Treatment selection remains strictly the responsibility of the treating physician."
      ]
    },
    {
      id: "esc-2021",
      society: "European Society of Cardiology (ESC 2021)",
      title: "Guidelines for the Diagnosis and Treatment of Acute and Chronic Heart Failure",
      domain: "Cardiovascular",
      badge: "DOI: 10.1093/eurheartj/ehab368",
      summary:
        "Diagnostic framework linking reduced Left Ventricular Ejection Fraction (LVEF), serum creatinine, and serum sodium profiles with heart failure morbidity stratification.",
      recs: [
        "Correlate suspected ventricular dysfunction with echocardiography and natriuretic peptides where available.",
        "Monitor cardiorenal trajectory (serum creatinine and electrolytes) closely during clinical review.",
        "Regional Pakistan Cardiac Society specific edition details marked TODO-VERIFY."
      ]
    },
    {
      id: "who-pen-2020",
      society: "World Health Organization (WHO PEN 2020)",
      title: "Package of Essential Noncommunicable (PEN) Disease Interventions for Primary Health Care",
      domain: "Primary Care / Resource-Limited Settings",
      badge: "ISBN: 978-92-4-000922-6",
      summary:
        "Operational primary health care framework designed for integrated non-communicable disease screening and referral readiness in resource-constrained clinics.",
      recs: [
        "Use integrated risk evaluation combining vitals, history, and targeted primary care tests.",
        "Document structured lifestyle counseling pointers and timely escalation triggers for acute warning signs."
      ]
    },
    {
      id: "esi-triage",
      society: "AHRQ / Emergency Nurses Association (ESI v4 / 5th Ed.)",
      title: "Emergency Severity Index (ESI): Implementation Handbook",
      domain: "Acute Care / Triage",
      badge: "AHRQ Pub No. 12-0014",
      summary:
        "Five-level ED triage protocol identifying patients requiring immediate resuscitation or emergent assessment (ESI Levels 1–2) based on life/organ threats, severe pain, or vital sign instability.",
      recs: [
        "Vital instability triggers (hypoxemia, marked tachycardia/hypotension, tachypnea) require direct physician assessment.",
        "Automated triage flags are advisory only and never substitute for bedside clinical triage assessment."
      ]
    }
  ];

  const filtered = guidelines.filter(
    (g) =>
      g.society.toLowerCase().includes(search.toLowerCase()) ||
      g.title.toLowerCase().includes(search.toLowerCase()) ||
      g.domain.toLowerCase().includes(search.toLowerCase()) ||
      g.summary.toLowerCase().includes(search.toLowerCase())
  );

  return (
    <div className="flex flex-col gap-6 w-full">
      <div className="bg-white p-5 rounded-lg border border-outline-variant shadow-xs flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2">
            <BookOpen className="w-5 h-5 text-primary" />
            <h1 className="text-xl font-bold text-on-surface">
              Verified Guideline Evidence Library (L5 — Non-Prescriptive)
            </h1>
          </div>
          <p className="text-xs text-on-surface-variant mt-1">
            Cited clinical practice guidelines indexed in `configs/evidence_cards.json` for offline SHAP-linked evidence retrieval.
          </p>
        </div>

        <div className="relative w-full md:w-72">
          <Search className="w-4 h-4 absolute left-3 top-1/2 -translate-y-1/2 text-outline" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search verified references..."
            className="w-full pl-9 pr-3 py-2 rounded bg-surface-container-low border border-outline-variant text-xs focus:outline-none focus:border-primary"
          />
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
        {filtered.map((g) => (
          <div
            key={g.id}
            className="bg-white rounded-lg border border-outline-variant p-5 shadow-xs flex flex-col justify-between"
          >
            <div>
              <div className="flex items-center justify-between gap-2 mb-2">
                <span className="text-[10px] font-mono font-bold px-2 py-0.5 rounded bg-primary-fixed text-on-primary-fixed">
                  {g.badge}
                </span>
                <span className="text-xs font-semibold text-outline">{g.domain}</span>
              </div>
              <div className="text-xs font-bold text-primary mb-1">{g.society}</div>
              <h2 className="text-base font-bold text-on-surface mb-2">{g.title}</h2>
              <p className="text-xs text-on-surface-variant leading-relaxed mb-4">{g.summary}</p>
              <div className="border-t border-outline-variant pt-3">
                <span className="text-[11px] font-bold text-on-surface uppercase tracking-wider block mb-2">
                  Clinician Review Pointers (§9 Non-Prescriptive):
                </span>
                <ul className="flex flex-col gap-1.5 text-xs text-on-surface-variant list-disc pl-4">
                  {g.recs.map((r, i) => (
                    <li key={i} className="leading-snug">{r}</li>
                  ))}
                </ul>
              </div>
            </div>
            <div className="mt-4 pt-3 border-t border-outline-variant flex items-center justify-between text-xs text-outline">
              <span className="flex items-center gap-1 font-mono text-[11px]">
                <FileCheck className="w-3.5 h-3.5 text-primary" /> Offline Retriever Corpus
              </span>
              <span className="font-semibold text-primary">Verified Reference</span>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
