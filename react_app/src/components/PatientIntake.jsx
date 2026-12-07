import React, { useMemo, useState, useEffect } from "react";
import {
  Activity,
  Heart,
  Droplet,
  CheckCircle,
  AlertTriangle,
  ArrowRight,
  RefreshCw,
  Zap,
  Sliders,
  Scale,
  Info
} from "lucide-react";
import {
  calculateEGFR,
  INITIAL_PATIENTS,
  fetchAdaptersMetadata,
  DEFAULT_ADAPTERS_METADATA
} from "../services/api";

export default function PatientIntake({
  patient,
  onUpdatePatient,
  onRunCDSS,
  onSelectPreset,
  onBackToDirectory
}) {
  const [adaptersMeta, setAdaptersMeta] = useState(DEFAULT_ADAPTERS_METADATA);

  useEffect(() => {
    let active = true;
    fetchAdaptersMetadata().then((meta) => {
      if (active && meta?.form_fields?.length) {
        setAdaptersMeta(meta);
      }
    });
    return () => {
      active = false;
    };
  }, []);
  if (!patient) {
    return (
      <div className="p-8 text-center bg-white rounded-lg border border-outline-variant">
        <p className="text-on-surface-variant text-sm mb-4">No patient selected for intake.</p>
        <button
          onClick={onBackToDirectory}
          className="px-4 py-2 bg-primary text-white text-xs font-semibold rounded"
        >
          Return to Directory
        </button>
      </div>
    );
  }

  // Live BMI calculation
  const bmi = useMemo(() => {
    const h = parseFloat(patient.height) || 0;
    const w = parseFloat(patient.weight) || 0;
    if (h > 50 && w > 20) {
      const hm = h / 100;
      return Math.round((w / (hm * hm)) * 10) / 10;
    }
    return 24.5;
  }, [patient.height, patient.weight]);

  const bmiCategory = useMemo(() => {
    if (bmi < 18.5) return { label: "Underweight", color: "text-amber-600 bg-amber-50" };
    if (bmi < 23.0) return { label: "Normal (South Asian)", color: "text-emerald-700 bg-emerald-50" };
    if (bmi < 27.5) return { label: "Overweight (Elevated Risk)", color: "text-amber-700 bg-amber-50" };
    return { label: "Obese (High Metabolic Risk)", color: "text-rose-700 bg-rose-50" };
  }, [bmi]);

  // Live eGFR
  const egfr = useMemo(() => {
    const creat = parseFloat(patient.creatinine) || 1.0;
    const age = parseFloat(patient.age) || 50;
    const isFemale = (patient.sex || "").toLowerCase() === "female";
    return calculateEGFR(creat, age, isFemale);
  }, [patient.creatinine, patient.age, patient.sex]);

  // Readiness calculation
  const readiness = useMemo(() => {
    let score = 0;
    if (patient.sys && patient.dia) score += 20;
    if (patient.hr && patient.spo2) score += 20;
    if (patient.creatinine) score += 20;
    if (patient.hba1c || patient.fbg) score += 20;
    if (patient.lvef) score += 20;
    return score;
  }, [patient]);

  const handleChange = (field, value) => {
    onUpdatePatient({ ...patient, [field]: value });
  };

  const formFields = adaptersMeta?.form_fields || [];
  const demoFields = formFields.filter((f) => f.group === "demographics");
  const vitalsFields = formFields.filter((f) => f.group === "vitals");
  const symptomsFields = formFields.filter((f) => f.group === "symptoms");
  const labsFields = formFields.filter((f) => f.group === "labs");

  const isOutOfRange = (field, rawVal) => {
    if (rawVal === undefined || rawVal === null || rawVal === "") return false;
    if (field.field_type === "binary" || field.field_type === "category") return false;
    const num = parseFloat(rawVal);
    if (Number.isNaN(num)) return false;
    const [lo, hi] = field.valid_range || [];
    if (lo !== undefined && num < lo) return true;
    if (hi !== undefined && num > hi) return true;
    return false;
  };

  const renderAdapterInput = (field) => {
    const val = patient[field.key] ?? "";
    const outOfRange = isOutOfRange(field, val);
    const rangeLabel =
      field.valid_range?.length === 2 ? `[${field.valid_range[0]}–${field.valid_range[1]}]` : "";

    if (field.field_type === "category") {
      return (
        <div key={field.key}>
          <label className="font-semibold text-on-surface block mb-1">
            {field.label_en}
            {field.label_ur ? <span className="text-outline font-normal ml-1">({field.label_ur})</span> : null}
          </label>
          <select
            value={val || field.default_value || "Male"}
            onChange={(e) => handleChange(field.key, e.target.value)}
            className="w-full px-3 py-2 rounded bg-surface-container-low border border-outline-variant text-sm"
          >
            {(field.category_options || ["Male", "Female"]).map((opt) => (
              <option key={opt} value={opt}>
                {opt}
              </option>
            ))}
          </select>
        </div>
      );
    }

    return (
      <div key={field.key}>
        <label className="font-semibold text-on-surface block mb-1">
          <span>{field.label_en}</span>
          {field.unit ? <span className="text-outline font-normal ml-1">({field.unit})</span> : null}
        </label>
        <input
          type="number"
          step={field.field_type === "int" ? "1" : "0.1"}
          value={val}
          onChange={(e) => handleChange(field.key, e.target.value)}
          className={`w-full px-3 py-2 rounded bg-surface-container-low border font-mono text-sm ${
            outOfRange ? "border-rose-500 ring-1 ring-rose-300" : "border-outline-variant"
          }`}
        />
        <div className="flex items-center justify-between text-[10px] mt-0.5">
          <span className="text-outline">{field.label_ur || ""}</span>
          <span className={outOfRange ? "text-rose-700 font-bold" : "text-outline"}>
            {outOfRange ? `Out of bounds ${rangeLabel}` : rangeLabel}
          </span>
        </div>
      </div>
    );
  };

  return (
    <div className="flex flex-col gap-6 w-full">
      {/* Step Header & Preset Selector */}
      <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4 bg-white p-5 rounded-lg border border-outline-variant shadow-xs">
        <div>
          <div className="flex items-center gap-2">
            <span className="text-xs px-2 py-0.5 rounded bg-primary text-white font-bold uppercase tracking-wider">
              Step 1 of 3
            </span>
            <h1 className="text-xl font-bold text-on-surface">
              Patient Context &amp; Diagnostic Intake
            </h1>
          </div>
          <p className="text-xs text-on-surface-variant mt-1">
            Standardized physiological vitals, clinical symptom checklist, and laboratory biomarkers.
          </p>
        </div>

        {/* Clinical Presets */}
        <div className="flex items-center flex-wrap gap-2 text-xs">
          <span className="text-outline font-semibold">Simulation Profiles (Illustrative):</span>
          {INITIAL_PATIENTS.map((preset) => (
            <button
              key={preset.id}
              onClick={() => onSelectPreset(preset)}
              className={`px-2.5 py-1.5 rounded border text-xs font-semibold transition-all ${
                patient.id === preset.id
                  ? "bg-primary text-white border-primary shadow-xs"
                  : "bg-surface-container-low text-on-surface hover:bg-surface-container border-outline-variant"
              }`}
            >
              {preset.name} ({preset.sex[0]}, {preset.age})
            </button>
          ))}
        </div>
      </div>

      {/* Patient Info Banner */}
      <div className="bg-surface-container-low p-4 rounded-lg border border-outline-variant flex flex-wrap items-center justify-between gap-4 text-xs">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-full bg-secondary-fixed flex items-center justify-center font-bold text-secondary text-sm">
            {patient.sex === "Female" ? "F" : "M"}
          </div>
          <div>
            <div className="text-sm font-bold text-on-surface flex items-center gap-2">
              <span>{patient.name}</span>
              {patient.nameUrdu && <span className="font-urdu text-xs">({patient.nameUrdu})</span>}
            </div>
            <div className="text-on-surface-variant font-mono">
              ID: {patient.id} • CNIC: {patient.cnic || "Unrecorded"} • {patient.sex}, {patient.age} yrs
            </div>
          </div>
        </div>

        <div className="flex items-center gap-4">
          <div className="text-right">
            <div className="text-[10px] uppercase font-bold text-outline">Decision Readiness</div>
            <div className="flex items-center gap-1.5 mt-0.5">
              <div className="w-24 bg-surface-container-high rounded-full h-2 overflow-hidden">
                <div
                  className="bg-primary h-full transition-all duration-300"
                  style={{ width: `${readiness}%` }}
                ></div>
              </div>
              <span className="font-mono font-bold text-primary">{readiness}%</span>
            </div>
          </div>

          <button
            onClick={onRunCDSS}
            className="flex items-center gap-1.5 px-4 py-2 bg-primary hover:bg-primary-container text-white text-xs font-bold rounded shadow-xs transition-colors"
          >
            <span>Run CDSS Inference</span>
            <ArrowRight className="w-4 h-4" />
          </button>
        </div>
      </div>

      {/* Disjoint Cohort & Plug-in Adapter Disclosure (§2.1 #4, §2.2) */}
      <div className="bg-surface-container-low border border-outline-variant rounded-lg px-4 py-2.5 flex flex-col sm:flex-row sm:items-center justify-between gap-2 text-xs">
        <div className="flex items-start gap-2 text-on-surface-variant">
          <Info className="w-4 h-4 text-primary shrink-0 mt-0.5" />
          <span>
            <strong className="text-on-surface">Plug-in Schema-Driven Intake (§2.2):</strong>{" "}
            {adaptersMeta.disjoint_cohorts_disclosure}
          </span>
        </div>
        <div className="flex flex-wrap gap-1 shrink-0">
          {(adaptersMeta.diseases || []).map((d) => (
            <span
              key={d.disease_id}
              className="text-[10px] font-mono px-2 py-0.5 rounded bg-white border border-outline-variant text-primary font-semibold"
            >
              {d.disease_id}
            </span>
          ))}
        </div>
      </div>

      {/* Main Diagnostic Intake Form Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Left Column (8 cols): Adapter-Generated Vitals + Symptoms + Labs */}
        <div className="lg:col-span-8 flex flex-col gap-6">
          {/* Section 1: Demographics, Anthropometrics & Resting Vitals */}
          <div className="bg-white p-5 rounded-lg border border-outline-variant shadow-xs">
            <div className="flex items-center justify-between gap-2 mb-4 pb-2 border-b border-outline-variant">
              <div className="flex items-center gap-2">
                <Activity className="w-4 h-4 text-primary" />
                <h2 className="text-sm font-bold text-on-surface uppercase tracking-wider">
                  1. Demographics, Anthropometrics &amp; Vitals ({demoFields.length + vitalsFields.length} adapter fields)
                </h2>
              </div>
              <span className="text-[10px] font-mono text-outline">YAML Metadata Generated</span>
            </div>

            <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 text-xs">
              <div>
                <label className="font-semibold text-on-surface block mb-1">Height (cm)</label>
                <input
                  type="number"
                  value={patient.height || ""}
                  onChange={(e) => handleChange("height", e.target.value)}
                  className="w-full px-3 py-2 rounded bg-surface-container-low border border-outline-variant font-mono text-sm"
                />
              </div>
              <div>
                <label className="font-semibold text-on-surface block mb-1">Weight (kg)</label>
                <input
                  type="number"
                  value={patient.weight || ""}
                  onChange={(e) => handleChange("weight", e.target.value)}
                  className="w-full px-3 py-2 rounded bg-surface-container-low border border-outline-variant font-mono text-sm"
                />
              </div>
              <div className="col-span-2 p-2.5 rounded bg-surface-container border border-outline-variant flex flex-col justify-center">
                <div className="text-[10px] uppercase font-bold text-outline">Calculated BMI</div>
                <div className="flex items-center justify-between mt-1">
                  <span className="text-lg font-mono font-bold text-on-surface">{bmi} kg/m²</span>
                  <span className={`text-[10px] font-bold px-2 py-0.5 rounded ${bmiCategory.color}`}>
                    {bmiCategory.label}
                  </span>
                </div>
              </div>

              {demoFields.map(renderAdapterInput)}
              {vitalsFields.map(renderAdapterInput)}
            </div>
          </div>

          {/* Section 2: Clinical Symptoms Checklist (Adapter-Driven) */}
          <div className="bg-white p-5 rounded-lg border border-outline-variant shadow-xs">
            <div className="flex items-center justify-between gap-2 mb-4 pb-2 border-b border-outline-variant">
              <div className="flex items-center gap-2">
                <Heart className="w-4 h-4 text-tertiary" />
                <h2 className="text-sm font-bold text-on-surface uppercase tracking-wider">
                  2. Clinical Symptoms Checklist ({symptomsFields.length} adapter flags)
                </h2>
              </div>
              <span className="text-[10px] font-mono text-outline">Bilingual EN / UR</span>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs">
              {symptomsFields.map((field) => (
                <label
                  key={field.key}
                  className="flex items-start gap-3 p-3 rounded bg-surface-container-low border border-outline-variant cursor-pointer hover:bg-surface-container transition-colors"
                >
                  <input
                    type="checkbox"
                    checked={!!patient[field.key]}
                    onChange={(e) => handleChange(field.key, e.target.checked)}
                    className="mt-0.5 h-4 w-4 rounded text-primary focus:ring-primary"
                  />
                  <div>
                    <div className="font-bold text-on-surface">
                      {field.label_en} {field.label_ur ? `(${field.label_ur})` : ""}
                    </div>
                    <div className="text-[10px] font-mono text-outline mt-0.5">
                      Models: {(field.used_by_diseases || []).join(", ")}
                    </div>
                  </div>
                </label>
              ))}
            </div>
          </div>

          {/* Section 3: Laboratory Biomarkers (Adapter-Driven) */}
          <div className="bg-white p-5 rounded-lg border border-outline-variant shadow-xs">
            <div className="flex items-center justify-between gap-2 mb-4 pb-2 border-b border-outline-variant">
              <div className="flex items-center gap-2">
                <Droplet className="w-4 h-4 text-secondary" />
                <h2 className="text-sm font-bold text-on-surface uppercase tracking-wider">
                  3. Laboratory Biomarkers &amp; Diagnostics ({labsFields.length} adapter labs)
                </h2>
              </div>
              <span className="text-[10px] font-mono text-outline">Range-Validated Inputs</span>
            </div>

            <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 text-xs">
              {labsFields.map(renderAdapterInput)}
            </div>
          </div>

          {/* Section 4: Prior-Shift Community Prevalence Calibration (§3.2a) */}
          <div className="bg-white p-5 rounded-lg border border-outline-variant shadow-xs">
            <div className="flex flex-wrap items-center justify-between gap-2 mb-3 pb-2 border-b border-outline-variant">
              <div className="flex items-center gap-2">
                <Sliders className="w-4 h-4 text-primary" />
                <h2 className="text-sm font-bold text-on-surface uppercase tracking-wider">
                  4. Prior-Shift Calibration Control — Diabetes Screening (§3.2a)
                </h2>
              </div>
              <div className="flex items-center gap-1.5 text-[10px]">
                <button
                  type="button"
                  onClick={() => handleChange("expectedDiabetesPrevalence", 0.6154)}
                  className="px-2 py-0.5 rounded bg-surface-container border border-outline-variant font-mono hover:bg-surface-container-high"
                >
                  61.5% Sylhet Raw
                </button>
                <button
                  type="button"
                  onClick={() => handleChange("expectedDiabetesPrevalence", 0.12)}
                  className="px-2 py-0.5 rounded bg-primary/10 border border-primary/30 text-primary font-mono font-bold hover:bg-primary/20"
                >
                  12% Community BHU
                </button>
              </div>
            </div>

            <div className="flex flex-col sm:flex-row sm:items-center gap-4 text-xs">
              <div className="flex-1">
                <div className="flex items-center justify-between mb-1">
                  <label className="font-semibold text-on-surface">
                    Expected Target Screening Prevalence (%)
                  </label>
                  <span className="font-mono font-bold text-primary">
                    {Math.round(((patient.expectedDiabetesPrevalence ?? 0.6154) * 100) * 10) / 10}%
                  </span>
                </div>
                <input
                  type="range"
                  min="5"
                  max="62"
                  step="1"
                  value={Math.round((patient.expectedDiabetesPrevalence ?? 0.6154) * 100)}
                  onChange={(e) =>
                    handleChange("expectedDiabetesPrevalence", Number(e.target.value) / 100.0)
                  }
                  className="w-full accent-primary cursor-pointer"
                />
                <div className="flex justify-between text-[10px] font-mono text-outline mt-0.5">
                  <span>5% (Low-risk outreach)</span>
                  <span>12% (Community primary care)</span>
                  <span>61.5% (Sylhet hospital sample)</span>
                </div>
              </div>
            </div>

            <div className="mt-3 p-2.5 rounded bg-amber-50 border border-amber-300 text-[11px] text-amber-900 flex items-start gap-2">
              <AlertTriangle className="w-4 h-4 shrink-0 mt-0.5 text-amber-700" />
              <span>
                <strong>Calibration Warning (§3.2):</strong> The Sylhet Diabetes cohort is hospital-enriched (~61.5% positive). Unadjusted scores overestimate absolute probability in general primary care unless logit-shifted to expected setting prevalence.
              </span>
            </div>
          </div>
        </div>

        {/* Right Column (4 cols): Live Calculated Renal & Protocol Card */}
        <div className="lg:col-span-4 flex flex-col gap-6">
          {/* Live CKD-EPI Staging Card */}
          <div className="bg-white p-5 rounded-lg border border-outline-variant shadow-xs">
            <h3 className="text-xs font-bold uppercase tracking-wider text-outline mb-3">
              Automated Renal Function (CKD-EPI 2021)
            </h3>
            <div className="p-4 rounded bg-surface-container-low border border-outline-variant mb-4">
              <div className="text-[11px] text-on-surface-variant">Estimated GFR</div>
              <div className="text-2xl font-mono font-bold text-primary mt-1">
                {egfr} <span className="text-xs font-normal">mL/min/1.73m²</span>
              </div>
              <div className="mt-2 text-xs">
                {egfr >= 90 ? (
                  <span className="text-emerald-700 font-bold">Stage 1: Normal Renal Function</span>
                ) : egfr >= 60 ? (
                  <span className="text-emerald-600 font-bold">Stage 2: Mild GFR Reduction</span>
                ) : egfr >= 45 ? (
                  <span className="text-amber-600 font-bold">Stage 3a: Mild-to-Moderate CKD</span>
                ) : egfr >= 30 ? (
                  <span className="text-amber-700 font-bold">Stage 3b: Moderate-to-Severe CKD</span>
                ) : (
                  <span className="text-rose-700 font-bold">Stage 4-5: Severe Renal Impairment</span>
                )}
              </div>
            </div>

            <div className="text-[11px] text-on-surface-variant leading-relaxed p-3 bg-surface-container rounded border border-outline-variant">
              <strong>KDIGO 2024 Rule:</strong> Computed live from entered intake Age ({patient.age}) &amp; Sex ({patient.sex}). Note (§3.3): the Apollo CKD training CSV lacks a sex column, so CKD-EPI eGFR is never fabricated during dataset training.
            </div>
          </div>

          {/* Action triggers */}
          <div className="bg-white p-5 rounded-lg border border-primary/30 shadow-xs flex flex-col gap-3">
            <h3 className="text-xs font-bold uppercase tracking-wider text-primary">
              Ready for Decision Support
            </h3>
            <p className="text-xs text-on-surface-variant">
              Pass collected telemetry through the verified CPU-only ensemble pipelines to compute calibrated probabilities and SHAP feature attributions.
            </p>
            <button
              onClick={onRunCDSS}
              className="w-full py-2.5 bg-primary hover:bg-primary-container text-white text-xs font-bold rounded shadow-xs flex items-center justify-center gap-2 transition-colors"
            >
              <Zap className="w-4 h-4" />
              <span>Execute Model Evaluation</span>
            </button>
            <button
              onClick={onBackToDirectory}
              className="w-full py-2 bg-surface-container-low hover:bg-surface-container text-on-surface text-xs font-semibold rounded border border-outline-variant"
            >
              Back to Patient Directory
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
