import React, { useEffect, useState } from "react";
import { Database, AlertTriangle, Cpu, ShieldAlert } from "lucide-react";
import { fetchModelsInfo } from "../services/api";

const VERBATIM_S9 =
  "Research prototype for educational and decision-support research purposes. Not a medical device. Not validated for clinical use. It does not diagnose, treat, or replace clinical judgement. Predictions come from models trained on small, non-Pakistani-primary-care datasets (see each module's training population) and may be inaccurate for your patient. Explanations show how the model reached a score, not why the patient is ill.";

const DATASETS_META = [
  {
    key: "heart_failure",
    title: "Heart Failure Clinical Records (UCI #519)",
    origin: "Faisalabad Institute of Cardiology & Allied Hospital, Punjab, Pakistan (2015)",
    pakistani: true,
    synthetic: false,
    license: "CC-BY-4.0",
    rows: "299 rows · 11 deployable features (96 deaths, 32.1%)",
    target: "DEATH_EVENT (binary)",
    traps: "Follow-up duration 'time' causes fatal outcome leakage — excluded from deployable models (retained only in a non-deployable comparison ablation). Small n (~96 events) limits tree depth.",
  },
  {
    key: "diabetes_early",
    title: "Early-Stage Diabetes Risk Prediction (UCI #529)",
    origin: "Sylhet Diabetes Hospital, Bangladesh",
    pakistani: false,
    synthetic: false,
    license: "CC-BY-4.0",
    rows: "520 rows · 16 symptom/demographic features (~61.5% positive)",
    target: "class (Positive / Negative)",
    traps: "Hospital sample (not population prevalence) → requires Bayes prior-shift slider for primary care. Contains 269 exact duplicate feature profiles → duplicate-group StratifiedGroupKFold enforced.",
  },
  {
    key: "ckd",
    title: "Chronic Kidney Disease (UCI #336)",
    origin: "Apollo Hospitals, Tamil Nadu, India (2015)",
    pakistani: false,
    synthetic: false,
    license: "CC-BY-4.0",
    rows: "400 rows · 24 clinical/lab features (250 ckd, 62.5%)",
    target: "class (ckd / notckd expert label)",
    traps: "Dirty strings ('\\tno', '?') cleaned deterministically. Heavy missingness (up to ~38%). Near-definitional renal markers (sc, bu, sg, al, su) cause label circularity. No 'sex' column ⇒ CKD-EPI eGFR cannot be computed.",
  },
  {
    key: "ed_triage",
    title: "ED Triage Acuity — Yale-New Haven ED (Hong et al., 2018)",
    origin: "Yale-New Haven Health System, 3 US Emergency Departments (2014–2017)",
    pakistani: false,
    synthetic: false,
    license: "CC-BY-4.0",
    rows: "560,486 total visits · 270,814 complete-6-vitals rows · 13 bedside features (25.3% ESI 1–2)",
    target: "esi <= 2 (High Acuity, without using ESI or disposition as input)",
    traps: "US hospital data (not Pakistani primary care). Missing triage vitals are strongly MNAR (86.5–91.4% missing in ESI-1 resuscitations), so the deployed model uses complete-6-vitals visits to avoid missingness shortcuts. No numeric pain score; post-triage vitals, labs, imaging, disposition & demographics strictly deny-listed.",
  },
  {
    key: "mimic_demo",
    title: "MIMIC-IV Clinical Database Demo (Relational Reference)",
    origin: "Beth Israel Deaconess Medical Center, US (100 patients)",
    pakistani: false,
    synthetic: false,
    license: "ODbL-1.0",
    rows: "Relational CSVs currently absent from data/raw/mimic_demo/ (OQ-006)",
    target: "None (no headline model trained)",
    traps: "Adapter pattern, lab/ICD-10 dictionary & FHIR R4 realism tests only — never trained on.",
  },
];

export default function DatasetsAndModels() {
  const [info, setInfo] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchModelsInfo().then((data) => {
      setInfo(data);
      setLoading(false);
    });
  }, []);

  if (loading) {
    return <div className="p-8 text-sm text-on-surface-variant">Loading datasets, model cards &amp; AI care labels...</div>;
  }

  const p5 = info?.p5_model_selection || {};
  const modelCards = info?.model_cards || {};
  const careLabels = info?.care_labels || {};
  const hw = info?.p12_hardware_profile || {};
  const qaRows = Array.isArray(info?.true_overfit_audit) ? info.true_overfit_audit : [];

  return (
    <div className="space-y-6">
      <div className="bg-rose-50 border-2 border-rose-300 rounded-lg p-4">
        <div className="flex items-start gap-2.5">
          <ShieldAlert className="w-5 h-5 text-rose-700 shrink-0 mt-0.5" />
          <div>
            <div className="text-xs font-bold text-rose-900 uppercase tracking-wide">
              Mandatory Notice — Do Not Rely On This Tool As A Medical Professional
            </div>
            <p className="text-xs text-rose-950 mt-1 leading-relaxed">{VERBATIM_S9}</p>
          </div>
        </div>
      </div>

      <div className="bg-surface-container-lowest border border-outline-variant rounded-lg p-5">
        <div className="flex items-center gap-2 text-primary font-bold text-lg">
          <Database className="w-5 h-5" />
          <span>Model &amp; Care Label (Verified AUC-ROC, Datasets &amp; Provenance)</span>
        </div>
        <p className="text-xs text-on-surface-variant mt-1">
          All four predictive modules are trained independently on <strong>disjoint cohorts</strong> (zero patient overlap across datasets — no joint multi-label pooling).
        </p>
        <div className="mt-3 flex items-start gap-2 text-xs text-amber-900 bg-amber-50 border border-amber-200 rounded p-3">
          <AlertTriangle className="w-4 h-4 shrink-0 mt-0.5 text-amber-700" />
          <span>
            <strong>Provenance Caveat:</strong> {info?.provenance_caveat || "Only the Heart Failure dataset (Faisalabad, n = 299) is Pakistani data. Diabetes is from Bangladesh, CKD is from India, and ED Triage is from Yale-New Haven Health System, USA (Hong et al., 2018, CC BY 4.0)."}
          </span>
        </div>
      </div>

      {/* 5 Datasets */}
      <div className="grid grid-cols-1 gap-4">
        {DATASETS_META.map((ds) => {
          const card = modelCards[ds.key];
          const lbl = careLabels[ds.key];
          const p5Entry = p5[ds.key]?.selection || {};
          const winKey = p5Entry.selected_model_key || card?.metrics_with_cis?.selected_1se_model;
          const p5Win = winKey ? p5[ds.key]?.models?.[winKey] : null;
          const qaWin = qaRows.find((r) => r.dataset === ds.key && r.is_1se_winner);
          const shaPrefix = card?.data?.data_sha256 ? card.data.data_sha256.slice(0, 16) : null;
          return (
            <div key={ds.key} className="bg-surface-container-lowest border border-outline-variant rounded-lg p-5">
              <div className="flex flex-wrap items-center justify-between gap-2 mb-2">
                <div className="font-bold text-sm text-on-surface">{ds.title}</div>
                <div className="flex flex-wrap gap-1.5 text-[10px] font-bold">
                  <span className="px-2 py-0.5 rounded bg-surface-container-high border border-outline-variant">{ds.license}</span>
                  {ds.pakistani && <span className="px-2 py-0.5 rounded bg-emerald-50 text-emerald-800 border border-emerald-200">PAKISTAN COHORT</span>}
                  {ds.synthetic && <span className="px-2 py-0.5 rounded bg-rose-100 text-rose-800 border border-rose-200">SYNTHETIC ONLY</span>}
                  {winKey && <span className="px-2 py-0.5 rounded bg-primary-fixed text-on-primary-fixed">1-SE: {winKey}</span>}
                  {p5Win && (
                    <span className="px-2 py-0.5 rounded bg-emerald-50 text-emerald-900 border border-emerald-200 font-mono">
                      1-SE AUC-ROC: {Number(p5Win.nested_cv_roc_auc_mean).toFixed(4)} [{Number(p5Win.roc_auc_95ci?.[0] ?? 0).toFixed(3)}–{Number(p5Win.roc_auc_95ci?.[1] ?? 0).toFixed(3)}]
                    </span>
                  )}
                  {qaWin && (
                    <span className="px-2 py-0.5 rounded bg-surface-container-low text-on-surface border border-outline-variant font-mono">
                      5F QA AUC: {Number(qaWin.cv_auc).toFixed(4)}
                    </span>
                  )}
                </div>
              </div>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-3 text-xs">
                <div className="space-y-1">
                  <div><strong>Origin:</strong> {ds.origin}</div>
                  <div><strong>Size &amp; Target:</strong> {ds.rows} — <code>{ds.target}</code></div>
                  {shaPrefix && <div><strong>Verified Raw SHA-256:</strong> <code>{shaPrefix}...</code></div>}
                  <div className="text-on-surface-variant"><strong>Known Traps:</strong> {ds.traps}</div>
                </div>
                {lbl ? (
                  <div className="bg-surface-container-low/60 border border-outline-variant rounded p-3 space-y-1">
                    <div className="text-[11px] font-bold text-primary uppercase">AI Care Label (v{lbl.version} · {lbl.update_date})</div>
                    <div><strong>What it does:</strong> {lbl.what_it_does}</div>
                    <div><strong>Performance:</strong> {lbl.performance_plain_words}</div>
                    <div><strong>When NOT to use:</strong> {lbl.when_not_to_use_it}</div>
                  </div>
                ) : (
                  <div className="bg-surface-container-low/60 border border-outline-variant rounded p-3 text-on-surface-variant">
                    <strong>Model Role:</strong> Reference adapter only — no predictive model trained or deployed on this cohort.
                  </div>
                )}
              </div>
            </div>
          );
        })}
      </div>

      {/* Hardware & Runtime Profile */}
      <div className="bg-surface-container-lowest border border-outline-variant rounded-lg p-5">
        <div className="flex items-center gap-2 font-bold text-sm text-on-surface mb-2">
          <Cpu className="w-4 h-4 text-primary" />
          <span>Model Architecture &amp; Offline CPU Runtime Profile</span>
        </div>
        <div className="grid grid-cols-2 md:grid-cols-4 gap-3 text-xs">
          <div className="border border-outline-variant rounded p-2.5 bg-surface-container-low/40">
            <div className="text-[10px] uppercase font-bold text-outline">Compute</div>
            <div className="font-semibold mt-0.5">{hw.gpu_required ? "GPU" : "CPU-Only (Zero GPU)"}</div>
          </div>
          <div className="border border-outline-variant rounded p-2.5 bg-surface-container-low/40">
            <div className="text-[10px] uppercase font-bold text-outline">Host CPUs / RAM</div>
            <div className="font-semibold mt-0.5">{hw.logical_cpu_count ?? 12} CPUs · {hw.total_system_ram_gb ?? 7.41} GB</div>
          </div>
          <div className="border border-outline-variant rounded p-2.5 bg-surface-container-low/40">
            <div className="text-[10px] uppercase font-bold text-outline">Python / Idle RSS</div>
            <div className="font-semibold mt-0.5">{hw.python_version ?? "3.13"} · {hw.process_rss_mb ?? "—"} MB</div>
          </div>
          <div className="border border-outline-variant rounded p-2.5 bg-surface-container-low/40">
            <div className="text-[10px] uppercase font-bold text-outline">Candidate Families</div>
            <div className="font-semibold mt-0.5">LR-L1, CART, EBM, RF, LGBM, XGB, CatBoost, MLP</div>
          </div>
        </div>
      </div>
    </div>
  );
}
