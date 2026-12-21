import React, { useEffect, useState } from "react";
import {
  Users,
  Activity,
  Download,
  Play,
  Search,
  Trash2,
  Eye,
  X,
} from "lucide-react";
import {
  deletePatient,
  fetchPatientAnalytics,
  runBatchEvaluatePatients,
} from "../services/api";

const SYMPTOM_LABELS = {
  dyspnea: "Dyspnea",
  edema: "Pedal Edema",
  fatigue: "Fatigue / Weakness",
  polyuria: "Polyuria",
  chestTightness: "Chest Tightness",
};

const FLAG_LABELS = {
  hypertension_bp_ge_140_90: "BP ≥ 140/90 mmHg",
  hypoxia_spo2_lt_94: "SpO2 < 94%",
  tachycardia_hr_gt_100: "HR > 100 bpm",
  fever_temp_ge_100_4f: "Temp ≥ 100.4 °F",
  elevated_creatinine_gt_1_3: "Creatinine > 1.3 mg/dL",
  reduced_lvef_lt_40: "LVEF < 40%",
  elevated_hba1c_ge_6_5: "HbA1c ≥ 6.5%",
  elevated_fbg_ge_126: "FBG ≥ 126 mg/dL",
  albuminuria_uacr_ge_30: "uACR ≥ 30 mg/g",
};

const FEATURE_META = [
  ["age", "Age", "yrs"],
  ["weight", "Weight", "kg"],
  ["height", "Height", "cm"],
  ["sys", "Systolic BP", "mmHg"],
  ["dia", "Diastolic BP", "mmHg"],
  ["hr", "Heart Rate", "bpm"],
  ["spo2", "SpO2", "%"],
  ["rr", "Resp. Rate", "/min"],
  ["temp", "Temperature", "°F"],
  ["creatinine", "Creatinine", "mg/dL"],
  ["lvef", "LVEF", "%"],
  ["fbg", "Fasting Glucose", "mg/dL"],
  ["hba1c", "HbA1c", "%"],
  ["uacr", "uACR", "mg/g"],
  ["na", "Sodium", "mEq/L"],
  ["k", "Potassium", "mEq/L"],
  ["platelets", "Platelets", "×10³/µL"],
];

export default function AdminPatientsAnalytics({ patients = [], onPatientsChanged }) {
  const [analytics, setAnalytics] = useState(null);
  const [batch, setBatch] = useState(null);
  const [runningBatch, setRunningBatch] = useState(false);
  const [q, setQ] = useState("");
  const [inspectPatient, setInspectPatient] = useState(null);
  const [err, setErr] = useState("");

  const loadAnalytics = async () => {
    try {
      const a = await fetchPatientAnalytics();
      setAnalytics(a);
    } catch (e) {
      setErr(e.message);
    }
  };

  useEffect(() => {
    loadAnalytics();
  }, [patients.length]);

  const handleRunBatch = async () => {
    setRunningBatch(true);
    setErr("");
    try {
      const res = await runBatchEvaluatePatients();
      setBatch(res);
    } catch (e) {
      setErr(e.message);
    } finally {
      setRunningBatch(false);
    }
  };

  const handleExportCsv = () => {
    const cols = [
      "id", "sex", "age", "tehsil", "weight", "height", "sys", "dia", "hr",
      "spo2", "rr", "temp", "creatinine", "lvef", "fbg", "hba1c", "uacr",
      "na", "k", "platelets", "dyspnea", "edema", "fatigue", "polyuria",
      "chestTightness", "statusBadge",
    ];
    const header = cols.join(",");
    const lines = patients.map((p) =>
      cols.map((c) => JSON.stringify(p[c] ?? "")).join(",")
    );
    const blob = new Blob([[header, ...lines].join("\n")], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "carepath_patients_deidentified_analytics.csv";
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
  };

  const handleDelete = async (pid) => {
    setErr("");
    try {
      await deletePatient(pid);
      onPatientsChanged?.();
      if (inspectPatient?.id === pid) setInspectPatient(null);
    } catch (e) {
      setErr(e.message);
    }
  };

  const filtered = patients.filter((p) => {
    if (!q.trim()) return true;
    const ql = q.toLowerCase();
    return (
      String(p.id || "").toLowerCase().includes(ql) ||
      String(p.name || "").toLowerCase().includes(ql) ||
      String(p.tehsil || "").toLowerCase().includes(ql)
    );
  });

  const total = analytics?.total_patients ?? patients.length;
  const meanAge = analytics?.feature_stats?.age?.mean ?? "—";
  const bpFlag = analytics?.clinical_flags?.hypertension_bp_ge_140_90 ?? 0;

  return (
    <div className="space-y-5 w-full">
      {/* Header */}
      <div className="cdss-page-header">
        <div>
          <div className="flex items-center gap-2 text-navy font-bold text-lg">
            <Users className="w-5 h-5" />
            <span>All Patients &amp; Live Patient Analytics</span>
          </div>
          <p className="text-xs text-on-surface-variant mt-1">
            Admin view of every registered patient record (illustrative simulation presets + added cases), computed clinical distributions, feature statistics, and live batch model scoring.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <button onClick={handleExportCsv} className="cdss-btn-secondary">
            <Download className="w-3.5 h-3.5" />
            <span>Export De-Identified CSV</span>
          </button>
          <button onClick={handleRunBatch} disabled={runningBatch} className="cdss-btn-navy">
            <Play className="w-3.5 h-3.5" />
            <span>{runningBatch ? "Scoring…" : "Run Live Batch Scoring"}</span>
          </button>
        </div>
      </div>

      {err && (
        <div className="p-3 rounded-lg bg-rose-50 border border-rose-200 text-xs text-rose-800">
          {err}
        </div>
      )}

      {/* KPI Strip */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="cdss-card p-5">
          <div className="text-[11px] uppercase font-bold text-outline">Total Patients</div>
          <div className="text-3xl font-bold font-mono mt-1">{total}</div>
          <div className="text-[11px] text-on-surface-variant mt-1">All units combined</div>
        </div>
        <div className="cdss-card p-5">
          <div className="text-[11px] uppercase font-bold text-outline">Mean Age</div>
          <div className="text-3xl font-bold font-mono mt-1">{meanAge}</div>
          <div className="text-[11px] text-on-surface-variant mt-1">
            Range: {analytics?.feature_stats?.age?.min ?? "—"}–{analytics?.feature_stats?.age?.max ?? "—"} yrs
          </div>
        </div>
        <div className="cdss-card p-5">
          <div className="text-[11px] uppercase font-bold text-outline">Hypertension Flag</div>
          <div className="text-3xl font-bold font-mono mt-1 text-tertiary">
            {bpFlag}/{total}
          </div>
          <div className="text-[11px] text-on-surface-variant mt-1">BP ≥ 140/90 mmHg</div>
        </div>
        <div className="cdss-card p-5">
          <div className="text-[11px] uppercase font-bold text-outline">High-Risk Batch (≥70%)</div>
          <div className="text-3xl font-bold font-mono mt-1 text-navy">
            {batch ? `${batch.high_risk_patients}/${batch.total_evaluated}` : "—"}
          </div>
          <div className="text-[11px] text-on-surface-variant mt-1">
            {batch ? "Live /api/predict batch" : "Click Run Live Batch Scoring"}
          </div>
        </div>
      </div>

      {/* Live Batch Disease Risk Summary */}
      {batch?.disease_summary?.length > 0 && (
        <div className="cdss-card p-6">
          <h2 className="text-sm font-bold text-on-surface mb-4 flex items-center gap-2">
            <Activity className="w-4 h-4 text-navy" />
            Live Batch Risk Distribution Across All Patients
          </h2>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
            {batch.disease_summary.map((ds) => (
              <div key={ds.id} className="p-4 rounded-xl border border-outline-variant bg-surface-container-low/50">
                <div className="text-xs font-bold text-on-surface truncate">
                  {ds.name}{ds.is_synthetic ? " [SYN]" : ""}
                </div>
                <div className="text-2xl font-mono font-bold text-navy mt-1">
                  {ds.mean_prob}%
                </div>
                <div className="text-[10px] text-outline mt-1">Mean predicted risk</div>
                <div className="mt-3 space-y-1 text-[11px] font-mono">
                  <div className="flex justify-between">
                    <span className="text-rose-700 font-semibold">High (≥70%)</span>
                    <span>{ds.high_ge_70}</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-amber-700 font-semibold">Mod (40–69%)</span>
                    <span>{ds.mod_40_69}</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-emerald-700 font-semibold">Low (&lt;40%)</span>
                    <span>{ds.low_lt_40}</span>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Demographics, Symptom Prevalence & Clinical Threshold Flags */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
        {/* Sex & Units */}
        <div className="cdss-card p-5 space-y-4">
          <h3 className="text-sm font-bold text-on-surface">Demographics</h3>
          <div className="space-y-2.5">
            {Object.entries(analytics?.sex_counts || {}).map(([sx, cnt]) => (
              <div key={sx}>
                <div className="flex justify-between text-xs mb-1">
                  <span className="font-medium">{sx}</span>
                  <span className="font-mono font-bold">{cnt} ({total ? Math.round((cnt / total) * 100) : 0}%)</span>
                </div>
                <div className="h-2 bg-surface-container rounded-full overflow-hidden">
                  <div className="h-full bg-navy rounded-full" style={{ width: `${total ? (cnt / total) * 100 : 0}%` }} />
                </div>
              </div>
            ))}
          </div>
          <div className="pt-3 border-t border-outline-variant space-y-1.5">
            <div className="text-[11px] font-bold uppercase text-outline">Units / Locations</div>
            {Object.entries(analytics?.unit_counts || {}).map(([u, cnt]) => (
              <div key={u} className="flex justify-between text-xs">
                <span className="truncate text-on-surface-variant">{u}</span>
                <span className="font-mono font-bold shrink-0">{cnt}</span>
              </div>
            ))}
          </div>
        </div>

        {/* Symptom Prevalence */}
        <div className="cdss-card p-5">
          <h3 className="text-sm font-bold text-on-surface mb-4">Symptom Prevalence</h3>
          <div className="space-y-3">
            {Object.entries(analytics?.symptom_counts || {}).map(([k, cnt]) => (
              <div key={k}>
                <div className="flex justify-between text-xs mb-1">
                  <span className="font-medium">{SYMPTOM_LABELS[k] || k}</span>
                  <span className="font-mono font-bold">{cnt}/{total}</span>
                </div>
                <div className="h-2 bg-surface-container rounded-full overflow-hidden">
                  <div className="h-full bg-primary rounded-full" style={{ width: `${total ? (cnt / total) * 100 : 0}%` }} />
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Clinical Threshold Flags */}
        <div className="cdss-card p-5">
          <h3 className="text-sm font-bold text-on-surface mb-4">Clinical Threshold Flags</h3>
          <div className="space-y-2 text-xs">
            {Object.entries(analytics?.clinical_flags || {}).map(([k, cnt]) => (
              <div key={k} className="flex justify-between items-center border-b border-outline-variant/60 pb-1.5 last:border-0">
                <span className="text-on-surface-variant">{FLAG_LABELS[k] || k}</span>
                <span
                  className={`px-2 py-0.5 rounded-full font-mono text-[10px] font-bold ${
                    cnt > 0 ? "bg-[#FEF0D8] text-[#9A4A07]" : "bg-surface-container-low text-outline"
                  }`}
                >
                  {cnt}
                </span>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Full Feature Statistics Table */}
      <div className="cdss-card p-6">
        <h3 className="text-sm font-bold text-on-surface mb-3">
          Cohort Vitals &amp; Labs Feature Statistics (All 17 Numeric Features)
        </h3>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-outline-variant text-on-surface-variant font-semibold">
                <th className="py-2 pr-4">Feature</th>
                <th className="py-2 pr-4">Unit</th>
                <th className="py-2 pr-4">n</th>
                <th className="py-2 pr-4">Mean</th>
                <th className="py-2 pr-4">Min</th>
                <th className="py-2">Max</th>
              </tr>
            </thead>
            <tbody>
              {FEATURE_META.map(([key, label, unit]) => {
                const s = analytics?.feature_stats?.[key] || {};
                return (
                  <tr key={key} className="border-b border-outline-variant/50 last:border-0">
                    <td className="py-2 pr-4 font-semibold">{label}</td>
                    <td className="py-2 pr-4 font-mono text-outline">{unit}</td>
                    <td className="py-2 pr-4 font-mono">{s.count ?? 0}</td>
                    <td className="py-2 pr-4 font-mono font-bold text-navy">{s.mean ?? "—"}</td>
                    <td className="py-2 pr-4 font-mono">{s.min ?? "—"}</td>
                    <td className="py-2 font-mono">{s.max ?? "—"}</td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </div>

      {/* All Patients Table */}
      <div className="cdss-card p-6 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <h3 className="text-sm font-bold text-on-surface">
            All Registered Patients ({filtered.length})
          </h3>
          <div className="relative w-full max-w-xs">
            <Search className="w-4 h-4 text-outline absolute left-3 top-1/2 -translate-y-1/2" />
            <input
              type="text"
              value={q}
              onChange={(e) => setQ(e.target.value)}
              placeholder="Search ID, name, or unit…"
              className="cdss-input h-9 pl-9 text-xs"
            />
          </div>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-outline-variant text-on-surface-variant font-semibold">
                <th className="py-2.5 pr-3">ID</th>
                <th className="py-2.5 pr-3">Name</th>
                <th className="py-2.5 pr-3">Age/Sex</th>
                <th className="py-2.5 pr-3">BP / HR / SpO2</th>
                <th className="py-2.5 pr-3">Cr / LVEF / HbA1c</th>
                <th className="py-2.5 pr-3">Status</th>
                <th className="py-2.5 text-right">Actions</th>
              </tr>
            </thead>
            <tbody>
              {filtered.map((p) => (
                <tr key={p.id} className="border-b border-outline-variant/60 last:border-0">
                  <td className="py-3 pr-3 font-mono font-bold">{p.id}</td>
                  <td className="py-3 pr-3">
                    <div className="font-semibold text-on-surface">{p.name}</div>
                    <div className="text-[10px] text-outline">{p.tehsil || "—"}</div>
                  </td>
                  <td className="py-3 pr-3 font-mono">{p.age}y {p.sex?.[0]}</td>
                  <td className="py-3 pr-3 font-mono">
                    {p.sys}/{p.dia} · {p.hr} · {p.spo2}%
                  </td>
                  <td className="py-3 pr-3 font-mono">
                    {p.creatinine} · {p.lvef}% · {p.hba1c}%
                  </td>
                  <td className="py-3 pr-3">
                    <span className="px-2 py-0.5 rounded-full bg-surface-container-low border border-outline-variant text-[10px] font-semibold">
                      {p.statusBadge || "Queued"}
                    </span>
                  </td>
                  <td className="py-3 text-right whitespace-nowrap">
                    <button
                      onClick={() => setInspectPatient(p)}
                      className="inline-flex items-center gap-1 px-2 py-1 rounded border border-outline-variant bg-white hover:bg-surface-container-low text-[11px] font-semibold mr-1.5"
                    >
                      <Eye className="w-3.5 h-3.5" /> Inspect
                    </button>
                    <button
                      onClick={() => handleDelete(p.id)}
                      className="inline-flex items-center gap-1 px-2 py-1 rounded border border-rose-200 bg-rose-50 text-rose-700 hover:bg-rose-100 text-[11px] font-semibold"
                    >
                      <Trash2 className="w-3.5 h-3.5" />
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Patient Full Feature Inspector Modal */}
      {inspectPatient && (
        <div className="fixed inset-0 z-50 bg-black/40 flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl border border-outline-variant shadow-xl max-w-2xl w-full max-h-[85vh] overflow-y-auto p-6">
            <div className="flex items-start justify-between gap-3 pb-3 border-b border-outline-variant mb-4">
              <div>
                <h3 className="text-lg font-bold text-on-surface">{inspectPatient.name}</h3>
                <p className="text-xs font-mono text-outline">
                  {inspectPatient.id} · {inspectPatient.age}y {inspectPatient.sex} · {inspectPatient.tehsil}
                </p>
              </div>
              <button
                onClick={() => setInspectPatient(null)}
                className="p-1.5 rounded-lg hover:bg-surface-container-low text-outline"
                aria-label="Close inspector"
              >
                <X className="w-5 h-5" />
              </button>
            </div>
            <div className="grid grid-cols-2 sm:grid-cols-3 gap-2.5 text-xs mb-4">
              {FEATURE_META.map(([key, label, unit]) => (
                <div key={key} className="p-2.5 rounded-lg border border-outline-variant bg-surface-container-low/50">
                  <div className="text-[10px] text-outline uppercase font-bold">{label}</div>
                  <div className="font-mono font-bold text-on-surface mt-0.5">
                    {inspectPatient[key] ?? "—"} {unit}
                  </div>
                </div>
              ))}
            </div>
            <div className="flex flex-wrap gap-2 text-xs">
              {Object.entries(SYMPTOM_LABELS).map(([k, lbl]) => (
                <span
                  key={k}
                  className={`px-2.5 py-1 rounded-full font-semibold border ${
                    inspectPatient[k]
                      ? "bg-[#FEF0D8] text-[#9A4A07] border-amber-200"
                      : "bg-surface-container-low text-outline border-outline-variant"
                  }`}
                >
                  {lbl}: {inspectPatient[k] ? "Yes" : "No"}
                </span>
              ))}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
