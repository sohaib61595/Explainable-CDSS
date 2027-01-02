/**
 * CDSS Service Layer
 * Connects to the local offline FastAPI Python inference, TreeSHAP, surrogate verification,
 * evidence retrieval, and SHA-256 audit backend.
 */

const TOKEN_KEY = "carepath_cdss_token_v1";

export const getAuthToken = () => {
  try {
    return window.sessionStorage.getItem(TOKEN_KEY) || "";
  } catch {
    return "";
  }
};

export const setAuthToken = (token) => {
  try {
    if (token) window.sessionStorage.setItem(TOKEN_KEY, token);
    else window.sessionStorage.removeItem(TOKEN_KEY);
  } catch { /* restricted context */ }
};

export async function apiFetch(url, options = {}) {
  const token = getAuthToken();
  const headers = { ...(options.headers || {}) };
  if (token) headers.Authorization = `Bearer ${token}`;
  const res = await fetch(url, { ...options, headers });
  if (res.status === 401) setAuthToken(null);
  return res;
}

export const getApiBase = () => {
  if (typeof window !== "undefined" && window.location) {
    const port = window.location.port;
    if (port !== "5173" && port !== "4173") {
      return "";
    }
  }
  return "http://127.0.0.1:8000";
};

export const INITIAL_PATIENTS = [
  {
    id: "SIM-BHU-001",
    name: "Preset A: Cardiometabolic Profile",
    nameUrdu: "نمونہ مریض الف",
    sex: "Male",
    age: 58,
    dob: "1968-01-01",
    cnic: "00000-0000001-0",
    tehsil: "Primary Care Simulation Unit A",
    phone: "N/A (Simulation)",
    kinPhone: "N/A",
    category: "cardiac",
    statusBadge: "Simulation Intake Pending",
    statusType: "error",
    arrived: "Queue #1",
    tags: ["ILLUSTRATIVE SIMULATION", "LVEF: 35%", "HbA1c: 8.4%"],
    weight: 74,
    height: 170,
    sys: 142,
    dia: 88,
    hr: 84,
    spo2: 97,
    rr: 18,
    temp: 98.4,
    creatinine: 1.8,
    lvef: 35,
    fbg: 154,
    hba1c: 8.4,
    uacr: 180,
    na: 136,
    k: 4.4,
    platelets: 240,
    dyspnea: true,
    edema: true,
    fatigue: true,
    polyuria: true,
    chestTightness: false
  },
  {
    id: "SIM-BHU-002",
    name: "Preset B: Glycemic & Renal Profile",
    nameUrdu: "نمونہ مریض ب",
    sex: "Female",
    age: 52,
    dob: "1974-01-01",
    cnic: "00000-0000002-0",
    tehsil: "Primary Care Simulation Unit B",
    phone: "N/A (Simulation)",
    kinPhone: "N/A",
    category: "recent",
    statusBadge: "Evaluation Ready",
    statusType: "success",
    arrived: "Queue #2",
    tags: ["ILLUSTRATIVE SIMULATION", "Creatinine: 2.1", "HbA1c: 9.1%"],
    weight: 68,
    height: 158,
    sys: 138,
    dia: 86,
    hr: 78,
    spo2: 98,
    rr: 16,
    temp: 98.2,
    creatinine: 2.1,
    lvef: 55,
    fbg: 168,
    hba1c: 9.1,
    uacr: 320,
    na: 138,
    k: 4.7,
    platelets: 210,
    dyspnea: false,
    edema: false,
    fatigue: true,
    polyuria: true,
    chestTightness: false
  },
  {
    id: "SIM-BHU-003",
    name: "Preset C: Acute Triage Chest Complaint",
    nameUrdu: "نمونہ مریض ج",
    sex: "Male",
    age: 39,
    dob: "1987-01-01",
    cnic: "00000-0000003-0",
    tehsil: "Primary Care Simulation Unit C",
    phone: "N/A (Simulation)",
    kinPhone: "N/A",
    category: "pending",
    statusBadge: "Simulation Intake Pending",
    statusType: "error",
    arrived: "Queue #3",
    tags: ["ILLUSTRATIVE SIMULATION", "BP 152/94", "Chest Discomfort"],
    weight: 82,
    height: 175,
    sys: 152,
    dia: 94,
    hr: 108,
    spo2: 93,
    rr: 22,
    temp: 99.1,
    creatinine: 1.1,
    lvef: 50,
    fbg: 118,
    hba1c: 6.2,
    uacr: 25,
    na: 141,
    k: 4.1,
    platelets: 275,
    dyspnea: true,
    edema: false,
    fatigue: true,
    polyuria: false,
    chestTightness: true
  }
];

export function calculateEGFR(creat, age, isFemale) {
  const safeCreat = Math.max(parseFloat(creat) || 1.0, 0.1);
  const kappa = isFemale ? 0.7 : 0.9;
  const alpha = isFemale ? -0.241 : -0.302;
  const genderFactor = isFemale ? 1.012 : 1.0;
  const minRatio = Math.min(safeCreat / kappa, 1.0);
  const maxRatio = Math.max(safeCreat / kappa, 1.0);
  const egfr =
    142 *
    Math.pow(minRatio, alpha) *
    Math.pow(maxRatio, -1.2) *
    Math.pow(0.9938, age) *
    genderFactor;
  return Math.round(egfr * 10) / 10;
}

export async function predictCDSS(patient, viewerRole = "clinician", killSwitchActive = false) {
  const apiBase = getApiBase();
  const payload = {
    ...patient,
    viewerRole,
    killSwitchActive
  };

  let fallbackReason = killSwitchActive
    ? "Clinician manual safety kill-switch activated."
    : "Local Python ML inference backend (127.0.0.1:8000) unreachable — start backend via 'uvicorn ml_pipeline.server:app --host 127.0.0.1 --port 8000' (or launch Interpretable-CDSS.exe).";

  try {
    const res = await apiFetch(`${apiBase}/api/predict`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload)
    });
    if (res.ok) {
      const json = await res.json();
      return { ...json.data, backend_connected: true };
    }
    const errBody = await res.text().catch(() => "");
    fallbackReason = `Backend API returned HTTP ${res.status}: ${errBody || res.statusText}`;
  } catch (err) {
    console.warn("Backend API unreachable; entering Safe Fallback state:", err);
  }

  // L8 Fail-Safe Fallback: Never silently guess probabilities when ML backend is offline!
  const age = parseFloat(patient?.age) || 50;
  const isFemale = (patient?.sex || "").toLowerCase() === "female";
  const egfr = calculateEGFR(patient?.creatinine || 1.1, age, isFemale);

  return {
    backend_connected: false,
    safe_fallback_active: true,
    egfr,
    kill_switch: {
      safe_fallback_active: true,
      ml_inference_allowed: false,
      status: "SAFE_FALLBACK_ACTIVE",
      trigger_reasons: [fallbackReason],
      fallback_guidance:
        "ML inference is safely suppressed (§9 & L8 Kill-Switch). Rely directly on recorded bedside vitals and clinical examination."
    },
    data_compliance: {
      compliant: !killSwitchActive,
      status: killSwitchActive ? "SAFE_FALLBACK_ACTIVE" : "BACKEND_OFFLINE",
      warnings: []
    },
    diseases: [],
    primary: null,
    primary_disease: null,
    coPrimary: null,
    shap_risk_drivers: [],
    shap_protective_factors: [],
    shap_waterfall_steps: [],
    surrogate_rule: null,
    evidence_cards: []
  };
}

export const DEFAULT_ADAPTERS_METADATA = {
  disjoint_cohorts_disclosure:
    "Modular Multi-Disease Architecture (§2.1 #4): Each condition is modeled by an independent pipeline trained on its own disjoint clinical cohort (no patient overlaps between CKD, Diabetes, Pakistan Heart Failure, and ED Triage). Results are aligned horizontally in one panel rather than via a joint multi-label classifier.",
  diseases: [
    {
      disease_id: "chronic_kidney_disease",
      display_name: "Chronic Kidney Disease (CKD)",
      display_name_ur: "گردوں کی دائمی بیماری",
      icd10_reference: "N18.9",
      organ_system: "Renal"
    },
    {
      disease_id: "early_stage_diabetes",
      display_name: "Type-2 Diabetes Mellitus (Early Screening)",
      display_name_ur: "ذیابیطس ٹائپ 2 کی ابتدائی اسکریننگ",
      icd10_reference: "E11.9",
      organ_system: "Endocrine"
    },
    {
      disease_id: "pakistan_heart_failure",
      display_name: "Heart Failure Decompensation & Survival",
      display_name_ur: "دل کی کمزوری / فیلیئر کا خطرہ",
      icd10_reference: "I50.9",
      organ_system: "Cardiovascular"
    },
    {
      disease_id: "triage_acuity",
      display_name: "Acute Emergency Triage Escalation (ESI 1–2)",
      display_name_ur: "ہنگامی ٹرائیج اسکیل",
      icd10_reference: "R57.9 / Z03.89",
      organ_system: "Multi-System / Emergency"
    }
  ],
  form_fields: [
    { key: "age", field_type: "int", unit: "years", valid_range: [1, 115], default_value: 55, label_en: "Patient Age", label_ur: "مریض کی عمر", group: "demographics", used_by_diseases: ["chronic_kidney_disease", "early_stage_diabetes", "pakistan_heart_failure", "triage_acuity"] },
    { key: "sex", field_type: "category", unit: "class", valid_range: [0, 1], category_options: ["Male", "Female"], default_value: "Male", label_en: "Biological Sex", label_ur: "جنس", group: "demographics", used_by_diseases: ["early_stage_diabetes", "triage_acuity"] },
    { key: "sys", field_type: "float", unit: "mmHg", valid_range: [40, 260], default_value: 130, label_en: "Systolic Blood Pressure", label_ur: "سسٹولک بلڈ پریشر", group: "vitals", used_by_diseases: ["pakistan_heart_failure", "triage_acuity"] },
    { key: "dia", field_type: "float", unit: "mmHg", valid_range: [20, 160], default_value: 80, label_en: "Diastolic Blood Pressure", label_ur: "ڈائیسٹولک بلڈ پریشر", group: "vitals", used_by_diseases: ["chronic_kidney_disease", "triage_acuity"] },
    { key: "hr", field_type: "float", unit: "bpm", valid_range: [20, 240], default_value: 80, label_en: "Heart Rate", label_ur: "دل کی دھڑکن", group: "vitals", used_by_diseases: ["triage_acuity"] },
    { key: "rr", field_type: "float", unit: "/min", valid_range: [4, 60], default_value: 18, label_en: "Respiratory Rate", label_ur: "سانس کی رفتار", group: "vitals", used_by_diseases: ["triage_acuity"] },
    { key: "spo2", field_type: "float", unit: "%", valid_range: [40, 100], default_value: 98, label_en: "Pulse Oximetry SpO2", label_ur: "آکسیجن کی سطح", group: "vitals", used_by_diseases: ["triage_acuity"] },
    { key: "temp", field_type: "float", unit: "°F", valid_range: [90.0, 108.0], default_value: 98.4, label_en: "Body Temperature", label_ur: "جسم کا درجہ حرارت", group: "vitals", used_by_diseases: ["triage_acuity"] },
    { key: "creatinine", field_type: "float", unit: "mg/dL", valid_range: [0.1, 35.0], default_value: 1.3, label_en: "Serum Creatinine (SC)", label_ur: "سیرم کریٹینائن", group: "labs", used_by_diseases: ["chronic_kidney_disease", "pakistan_heart_failure"] },
    { key: "lvef", field_type: "float", unit: "%", valid_range: [5, 85], default_value: 45, label_en: "Echo Left Ventricular EF (LVEF)", label_ur: "ای سی او ایل وی ای ایف", group: "labs", used_by_diseases: ["pakistan_heart_failure"] },
    { key: "fbg", field_type: "float", unit: "mg/dL", valid_range: [20, 900], default_value: 121, label_en: "Blood Glucose Random / Fasting", label_ur: "بلڈ گلوکوز", group: "labs", used_by_diseases: ["chronic_kidney_disease", "early_stage_diabetes"] },
    { key: "hba1c", field_type: "float", unit: "%", valid_range: [3.0, 20.0], default_value: 6.5, label_en: "HbA1c (Glycated Hemoglobin)", label_ur: "ایچ بی اے ون سی", group: "labs", used_by_diseases: ["early_stage_diabetes"] },
    { key: "uacr", field_type: "float", unit: "mg/g", valid_range: [0, 5000], default_value: 30, label_en: "Urine Albumin-to-Creatinine (uACR)", label_ur: "پیشاب میں البیومن", group: "labs", used_by_diseases: ["chronic_kidney_disease"] },
    { key: "na", field_type: "float", unit: "mEq/L", valid_range: [90, 180], default_value: 138, label_en: "Serum Sodium", label_ur: "سیرم سوڈیم", group: "labs", used_by_diseases: ["chronic_kidney_disease", "pakistan_heart_failure"] },
    { key: "k", field_type: "float", unit: "mEq/L", valid_range: [1.5, 10.0], default_value: 4.4, label_en: "Serum Potassium", label_ur: "سیرم پوٹاشیم", group: "labs", used_by_diseases: ["chronic_kidney_disease"] },
    { key: "platelets", field_type: "float", unit: "×10³/µL", valid_range: [10, 1200], default_value: 250, label_en: "Platelet Count", label_ur: "پلیٹ لیٹس", group: "labs", used_by_diseases: ["pakistan_heart_failure"] },
    { key: "edema", field_type: "binary", unit: "bool", valid_range: [0, 1], default_value: 0, label_en: "Pedal / Ankle Edema", label_ur: "پاؤں کی سوجن", group: "symptoms", used_by_diseases: ["chronic_kidney_disease"] },
    { key: "polyuria", field_type: "binary", unit: "bool", valid_range: [0, 1], default_value: 0, label_en: "Polyuria (Excessive Urination)", label_ur: "پیشاب کی زیادتی", group: "symptoms", used_by_diseases: ["early_stage_diabetes"] },
    { key: "fatigue", field_type: "binary", unit: "bool", valid_range: [0, 1], default_value: 0, label_en: "Asthenia / Chronic Weakness", label_ur: "کمزوری اور تھکاوٹ", group: "symptoms", used_by_diseases: ["early_stage_diabetes"] },
    { key: "dyspnea", field_type: "binary", unit: "bool", valid_range: [0, 1], default_value: 0, label_en: "Exertional Dyspnea", label_ur: "سانس پھولنا", group: "symptoms", used_by_diseases: ["pakistan_heart_failure", "triage_acuity"] },
    { key: "chestTightness", field_type: "binary", unit: "bool", valid_range: [0, 1], default_value: 0, label_en: "Chest Tightness / Pain", label_ur: "سینے میں دباؤ یا درد", group: "symptoms", used_by_diseases: ["triage_acuity"] }
  ]
};

export async function fetchAdaptersMetadata() {
  const apiBase = getApiBase();
  try {
    const res = await apiFetch(`${apiBase}/api/adapters`);
    if (res.ok) {
      return await res.json();
    }
  } catch (err) {
    console.warn("Failed to load /api/adapters; using offline fallback metadata:", err);
  }
  return DEFAULT_ADAPTERS_METADATA;
}

export async function fetchModelsInfo() {
  const apiBase = getApiBase();
  try {
    const res = await apiFetch(`${apiBase}/api/models-info`);
    if (res.ok) {
      return await res.json();
    }
  } catch (err) {
    console.warn("Failed to load /api/models-info:", err);
  }
  return null;
}

export async function fetchAuditChain() {
  const apiBase = getApiBase();
  try {
    const res = await apiFetch(`${apiBase}/api/audit`);
    if (res.ok) {
      return await res.json();
    }
  } catch (err) {
    console.warn("Failed to load /api/audit:", err);
  }
  return null;
}

export async function fetchClinicians() {
  const res = await apiFetch(`${getApiBase()}/api/clinicians`);
  if (!res.ok) throw new Error("Failed to load clinicians");
  const data = await res.json();
  return data.clinicians || [];
}

export async function addClinician(payload) {
  const res = await apiFetch(`${getApiBase()}/api/clinicians`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.detail || "Could not add clinician");
  return data.clinician;
}

export async function removeClinician(id) {
  const res = await apiFetch(`${getApiBase()}/api/clinicians/${encodeURIComponent(id)}`, {
    method: "DELETE",
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.detail || "Could not remove clinician");
  return data;
}

export async function login(id, password) {
  const res = await fetch(`${getApiBase()}/api/auth/login`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ id, password }),
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.detail || "Invalid ID or password");
  setAuthToken(data.token);
  return data.user;
}

export const loginClinician = login;

export async function logout() {
  try { await apiFetch(`${getApiBase()}/api/auth/logout`, { method: "POST" }); } catch { /* offline */ }
  setAuthToken(null);
}

export async function fetchPatients() {
  try {
    const res = await apiFetch(`${getApiBase()}/api/patients`);
    if (res.status === 401) throw new Error("Session expired. Please sign in again.");
    if (res.ok) {
      const data = await res.json();
      if (Array.isArray(data.patients)) return data.patients;
    }
  } catch (err) {
    console.warn("Failed to load /api/patients; using local presets:", err);
  }
  return INITIAL_PATIENTS;
}

export async function savePatient(patient) {
  try {
    const res = await apiFetch(`${getApiBase()}/api/patients`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(patient),
    });
    if (res.ok) {
      const data = await res.json();
      return data.patient || patient;
    }
  } catch (err) {
    console.warn("Failed to persist patient:", err);
  }
  return patient;
}

export async function deletePatient(id) {
  const res = await apiFetch(`${getApiBase()}/api/patients/${encodeURIComponent(id)}`, {
    method: "DELETE",
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.detail || "Could not delete patient");
  return data;
}

export async function fetchPatientAnalytics() {
  const res = await apiFetch(`${getApiBase()}/api/patients/analytics`);
  if (!res.ok) throw new Error("Failed to load patient analytics");
  return await res.json();
}

export async function runBatchEvaluatePatients() {
  const res = await apiFetch(`${getApiBase()}/api/patients/batch-evaluate`, {
    method: "POST",
  });
  if (!res.ok) throw new Error("Batch evaluation failed");
  return await res.json();
}

export function downloadFhirReport(patient, predictions) {
  // Privacy by design (§6 P10): omit direct personal phone/CNIC identifiers in research export
  const bundle = {
    resourceType: "Bundle",
    id: `cdss-research-bundle-${Date.now()}`,
    type: "document",
    timestamp: new Date().toISOString(),
    meta: {
      tag: [{ system: "urn:cdss:research", code: "NOT-A-MEDICAL-DEVICE" }]
    },
    entry: [
      {
        resource: {
          resourceType: "Patient",
          id: patient.id,
          gender: (patient.sex || "male").toLowerCase()
        }
      },
      {
        resource: {
          resourceType: "RiskAssessment",
          status: "final",
          subject: { reference: `Patient/${patient.id}` },
          prediction: (predictions?.diseases || []).map((d) => ({
            outcome: {
              text: d.name,
              coding: d.icd10_reference ? [{ display: d.icd10_reference }] : []
            },
            probabilityDecimal: d.prob / 100
          }))
        }
      }
    ]
  };

  const dataStr =
    "data:text/json;charset=utf-8," + encodeURIComponent(JSON.stringify(bundle, null, 2));
  const dl = document.createElement("a");
  dl.setAttribute("href", dataStr);
  dl.setAttribute("download", `FHIR_Research_Export_${patient.id}.json`);
  document.body.appendChild(dl);
  dl.click();
  dl.remove();
}

export const exportFHIRBundle = downloadFhirReport;
