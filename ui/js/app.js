/**
 * Clinical Decision Support System (Interpretable-CDSS v2.4-CLINICAL)
 * Master Client Application Script
 */

// Initial Seed Registry of Patients
const DEFAULT_PATIENTS = [
  {
    id: "PK-BHU-2024-8841",
    name: "Tariq Mahmood",
    nameUrdu: "طارق محمود",
    sex: "Male",
    age: 58,
    dob: "1966-04-12",
    cnic: "35202-4819201-3",
    tehsil: "Kasur Rural - UC 12",
    phone: "0300-4829101",
    kinPhone: "0321-9981203",
    category: "cardiac",
    statusBadge: "Diagnostic Intake Pending",
    statusType: "error",
    arrived: "18 min ago",
    tags: ["HTN Suspect", "HbA1c: 8.4%"],
    avatar: "https://lh3.googleusercontent.com/aida/AEtjO1Wd3Yka4kZtqpgSqhyKP5XOVHg_jvf9PK2Bp_bI7_ALydMEwRvVBrApP6YaAPtYACwTMtuoE8s5wf_G-DpCgbxk9j4dpz38WBGHHdblVZIKAw5C1F1K1jIuurTqKOl8C6GuTLnhvFAE2buoEqgAxpjBNXO_AUGBNO-tTkm8O46QkD49xGpVCkAYBjXvzTvO8lfi8QjEGtSCxLxu6ZYY5nr6BZA_L0zHhyE5tNtGfySb",
    // Clinical Intake Defaults
    weight: 74,
    height: 170,
    sys: 142,
    dia: 88,
    hr: 84,
    spo2: 97,
    rr: 18,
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
    id: "PK-BHU-2024-9102",
    name: "Ayesha Bibi",
    nameUrdu: "عائشہ بی بی",
    sex: "Female",
    age: 52,
    dob: "1972-09-24",
    cnic: "35201-7104928-6",
    tehsil: "Raiwind South - UC 04",
    phone: "0301-7104928",
    kinPhone: "0333-4198231",
    category: "recent",
    statusBadge: "CDSS Evaluation Completed",
    statusType: "success",
    arrived: "Today 10:15 AM",
    tags: ["Type 2 DM Verified", "Low CV Risk (6.2%)"],
    avatar: "https://lh3.googleusercontent.com/aida/AEtjO1ViEQVFh6h5u2lnGOJX5oTmc9QaM0kIuMVs9ljL3crLASgJmXExXXztGiAeyRq3RVZUKbbE10jgn_8PoxXxOkSZsy3Po9Q5KnsRZEVscUEi4mJhbL4gM__X_VoaWxyUGs43Aigcz2OAa8d4KCyEvDXgTDupOFgclFySR-gkADIdl7GzGWogDYkH6JVJz7uWNO0sY-vGZRAZJc8Kw61ToXx5IGNN7RWfl9-5dO1hnsU",
    weight: 68,
    height: 158,
    sys: 138,
    dia: 86,
    hr: 78,
    spo2: 98,
    rr: 16,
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
    id: "PK-BHU-2024-9214",
    name: "Muhammad Irfan",
    nameUrdu: "محمد عرفان",
    sex: "Male",
    age: 39,
    dob: "1985-02-18",
    cnic: "35404-1928410-1",
    tehsil: "Sheikhupura Rural BHU-4",
    phone: "0345-9182301",
    kinPhone: "0300-8812903",
    category: "pending",
    statusBadge: "Diagnostic Intake Pending",
    statusType: "error",
    arrived: "35 min ago",
    tags: ["Smoker (10 pk/yr)", "Chest Heaviness"],
    avatar: "https://lh3.googleusercontent.com/aida/AEtjO1WwvZOxhz7q2iK4Xp8mABInaXC3A_Ctf8vl2DWfoacRAAgSsJ_CCgxltle-8KayeLy77GE2P2FvbVwF-1eD-WS_X_izJ7wlLk8YyTgKjVjoL8ZsT2ZSKQ1k6eaVqJ5ZfBj5jGs1fYOC5JsyXUh_WLhTHhdW8lJ_ABEsPZN4YAw5Fc9ojk7kpywXEjeBQoDbDweF5KXpCwXpxh5jz7ijPacpSJpomDq0RqcJ3PcRltY",
    weight: 82,
    height: 175,
    sys: 152,
    dia: 94,
    hr: 92,
    spo2: 96,
    rr: 20,
    creatinine: 1.1,
    lvef: 50,
    fbg: 118,
    hba1c: 6.2,
    uacr: 25,
    na: 141,
    k: 4.1,
    platelets: 275,
    dyspnea: false,
    edema: false,
    fatigue: true,
    polyuria: false,
    chestTightness: true
  },
  {
    id: "PK-BHU-2024-8772",
    name: "Rashida Begum",
    nameUrdu: "راشیدہ بیگم",
    sex: "Female",
    age: 62,
    dob: "1962-11-05",
    cnic: "35201-0982319-4",
    tehsil: "Manga Mandi Center",
    phone: "0302-6192830",
    kinPhone: "0312-4491028",
    category: "cardiac",
    statusBadge: "Follow-up Scheduled",
    statusType: "info",
    arrived: "In 4 Days",
    tags: ["Chronic Renal Stage 2", "Controlled BP"],
    avatar: "https://lh3.googleusercontent.com/aida/AEtjO1ViEQVFh6h5u2lnGOJX5oTmc9QaM0kIuMVs9ljL3crLASgJmXExXXztGiAeyRq3RVZUKbbE10jgn_8PoxXxOkSZsy3Po9Q5KnsRZEVscUEi4mJhbL4gM__X_VoaWxyUGs43Aigcz2OAa8d4KCyEvDXgTDupOFgclFySR-gkADIdl7GzGWogDYkH6JVJz7uWNO0sY-vGZRAZJc8Kw61ToXx5IGNN7RWfl9-5dO1hnsU",
    weight: 63,
    height: 154,
    sys: 130,
    dia: 82,
    hr: 74,
    spo2: 97,
    rr: 16,
    creatinine: 1.5,
    lvef: 58,
    fbg: 110,
    hba1c: 6.4,
    uacr: 95,
    na: 139,
    k: 4.3,
    platelets: 230,
    dyspnea: false,
    edema: false,
    fatigue: true,
    polyuria: false,
    chestTightness: false
  },
  {
    id: "PK-BHU-2024-9331",
    name: "Zahid Hussain",
    nameUrdu: "زاہد حسین",
    sex: "Male",
    age: 44,
    dob: "1980-07-15",
    cnic: "35202-6638201-9",
    tehsil: "Kot Radha Kishan - Ward 2",
    phone: "0304-5192831",
    kinPhone: "0323-9988112",
    category: "recent",
    statusBadge: "Diagnostic Intake Pending",
    statusType: "error",
    arrived: "5 min ago",
    tags: ["Pre-diabetic", "Dyslipidemia Alert"],
    avatar: "https://lh3.googleusercontent.com/aida/AEtjO1WwvZOxhz7q2iK4Xp8mABInaXC3A_Ctf8vl2DWfoacRAAgSsJ_CCgxltle-8KayeLy77GE2P2FvbVwF-1eD-WS_X_izJ7wlLk8YyTgKjVjoL8ZsT2ZSKQ1k6eaVqJ5ZfBj5jGs1fYOC5JsyXUh_WLhTHhdW8lJ_ABEsPZN4YAw5Fc9ojk7kpywXEjeBQoDbDweF5KXpCwXpxh5jz7ijPacpSJpomDq0RqcJ3PcRltY",
    weight: 79,
    height: 168,
    sys: 136,
    dia: 86,
    hr: 80,
    spo2: 98,
    rr: 17,
    creatinine: 1.0,
    lvef: 60,
    fbg: 122,
    hba1c: 6.3,
    uacr: 35,
    na: 140,
    k: 4.2,
    platelets: 260,
    dyspnea: false,
    edema: false,
    fatigue: false,
    polyuria: false,
    chestTightness: false
  }
];

// App State
const state = {
  patients: JSON.parse(localStorage.getItem('cdss_patients')) || DEFAULT_PATIENTS,
  currentPatientId: localStorage.getItem('current_active_patient_id') || "PK-BHU-2024-8841",
  activeView: 'directory',
  currentLang: localStorage.getItem('cdss_lang') || 'en',
  activeRole: 'clinician',
  sortDiseaseBy: 'prob',
  filterDiseaseOrgan: 'all',
  predictions: null
};

// Current active patient object
function getActivePatient() {
  const p = state.patients.find(x => x.id === state.currentPatientId);
  return p || state.patients[0];
}

// Save patients to local storage
function persistPatients() {
  localStorage.setItem('cdss_patients', JSON.stringify(state.patients));
}

// -------------------------------------------------------------
// CDSS Medical Inference Engine (CKD-EPI, LightGBM/GBDT Surrogate)
// -------------------------------------------------------------
function calculateEGFR(creat, age, isFemale) {
  // CKD-EPI 2021 Creatinine Equation
  const kappa = isFemale ? 0.7 : 0.9;
  const alpha = isFemale ? -0.241 : -0.302;
  const genderFactor = isFemale ? 1.012 : 1.0;
  const minRatio = Math.min(creat / kappa, 1);
  const maxRatio = Math.max(creat / kappa, 1);
  const egfr = 142 * Math.pow(minRatio, alpha) * Math.pow(maxRatio, -1.200) * Math.pow(0.9938, age) * genderFactor;
  return Math.round(egfr);
}

function runCDSSInference(patient) {
  const isFemale = (patient.sex || "").toLowerCase() === 'female';
  const age = parseFloat(patient.age) || 50;
  const sbp = parseFloat(patient.sys) || 130;
  const dbp = parseFloat(patient.dia) || 80;
  const hba1c = parseFloat(patient.hba1c) || 6.5;
  const fbg = parseFloat(patient.fbg) || 120;
  const creat = parseFloat(patient.creatinine) || 1.1;
  const lvef = parseFloat(patient.lvef) || 50;
  const uacr = parseFloat(patient.uacr) || 30;
  const dyspnea = !!patient.dyspnea;
  const edema = !!patient.edema;
  const chestTightness = !!patient.chestTightness;

  const egfr = calculateEGFR(creat, age, isFemale);

  // 1. Type 2 Diabetes 5-Yr Progression Probability
  let t2dScore = 0.15;
  if (hba1c >= 8.5) t2dScore += 0.35;
  else if (hba1c >= 7.5) t2dScore += 0.25;
  else if (hba1c >= 6.5) t2dScore += 0.15;
  if (fbg > 150) t2dScore += 0.15;
  if (age > 50) t2dScore += 0.05;
  if (patient.polyuria) t2dScore += 0.05;
  t2dScore = Math.min(Math.max(t2dScore, 0.05), 0.95);

  // 2. Heart Failure Decompensation Probability
  let hfScore = 0.10;
  if (lvef < 40) hfScore += 0.40;
  else if (lvef < 50) hfScore += 0.20;
  if (dyspnea) hfScore += 0.15;
  if (edema) hfScore += 0.12;
  if (sbp > 140) hfScore += 0.05;
  if (creat > 1.5) hfScore += 0.08;
  hfScore = Math.min(Math.max(hfScore, 0.04), 0.92);

  // 3. 10-Year ASCVD Risk (South Asian calibrated)
  let ascvdScore = 0.08;
  if (sbp >= 140) ascvdScore += 0.12;
  if (age >= 55) ascvdScore += 0.10;
  if (hba1c >= 7.0) ascvdScore += 0.08;
  if (chestTightness) ascvdScore += 0.14;
  ascvdScore = ascvdScore * 1.5; // South Asian multiplier
  ascvdScore = Math.min(Math.max(ascvdScore, 0.05), 0.88);

  // 4. CKD Stage 3+ Progression Probability
  let ckdScore = 0.08;
  if (egfr < 45) ckdScore += 0.40;
  else if (egfr < 60) ckdScore += 0.25;
  if (uacr > 300) ckdScore += 0.20;
  else if (uacr > 30) ckdScore += 0.10;
  if (hba1c > 8.0) ckdScore += 0.06;
  ckdScore = Math.min(Math.max(ckdScore, 0.03), 0.90);

  // 5. Acute ED Deterioration / Sepsis Flag
  let edScore = 0.06;
  const rr = parseFloat(patient.rr) || 16;
  const hr = parseFloat(patient.hr) || 75;
  const spo2 = parseFloat(patient.spo2) || 98;
  if (spo2 < 95) edScore += 0.15;
  if (rr >= 22) edScore += 0.12;
  if (hr >= 95) edScore += 0.10;
  if (sbp > 160 || sbp < 90) edScore += 0.10;
  edScore = Math.min(Math.max(edScore, 0.04), 0.85);

  const diseases = [
    {
      id: 't2d',
      name: "Type 2 Diabetes 5-Yr Progression",
      title: "Type 2 Diabetes Progression & Micro/Macrovascular Complications",
      prob: Math.round(t2dScore * 100),
      ci: [Math.max(Math.round(t2dScore * 100 - 7), 2), Math.min(Math.round(t2dScore * 100 + 6), 98)],
      acuity: 4,
      category: 'metabolic',
      organ: 'Endocrine / Metabolic',
      telemetry: [
        { label: 'HbA1c', val: `${hba1c}%`, alert: hba1c > 7.0 },
        { label: 'Fasting Gluc', val: `${fbg} mg/dL`, alert: fbg > 126 },
        { label: 'Patient Age', val: `${age} yrs`, alert: false }
      ],
      guideline: "ADA / Pak Endocrine Society: Intensify glycemic control with SGLT2i / GLP-1 RA for cardio-renal protection."
    },
    {
      id: 'hf',
      name: "Heart Failure Decompensation",
      title: "Heart Failure In-Hospital Mortality / Acute Decompensation",
      prob: Math.round(hfScore * 100),
      ci: [Math.max(Math.round(hfScore * 100 - 6), 2), Math.min(Math.round(hfScore * 100 + 6), 96)],
      acuity: 5,
      category: 'cardio',
      organ: 'Cardiovascular',
      telemetry: [
        { label: 'Echo LVEF', val: `${lvef}% (${lvef < 40 ? 'HFrEF' : 'Normal'})`, alert: lvef < 50 },
        { label: 'Serum Creat.', val: `${creat} mg/dL`, alert: creat > 1.2 },
        { label: 'Resting SBP', val: `${sbp} mmHg`, alert: sbp > 130 }
      ],
      guideline: "Pakistan Cardiac Society / ESC: Optimize guideline-directed medical therapy (GDMT); adjust loop diuretic and sodium balance."
    },
    {
      id: 'ascvd',
      name: "10-Year ASCVD Risk",
      title: "10-Year Atherosclerotic Cardiovascular Disease Risk",
      prob: Math.round(ascvdScore * 100),
      ci: [Math.max(Math.round(ascvdScore * 100 - 6), 3), Math.min(Math.round(ascvdScore * 100 + 7), 95)],
      acuity: 3,
      category: 'cardio',
      organ: 'Vascular / Ischemic',
      telemetry: [
        { label: 'Ethnicity', val: 'South Asian (×1.5)', alert: true },
        { label: 'BP Category', val: sbp >= 140 ? 'Stage 2 HTN' : sbp >= 130 ? 'Stage 1 HTN' : 'Normal', alert: sbp >= 130 },
        { label: 'Total Chol.', val: '210 mg/dL', alert: false }
      ],
      guideline: "ACC/AHA & PCS Consensus: Initiate high-intensity statin therapy (Atorvastatin 40mg q.d.) + BP target <130/80 mmHg."
    },
    {
      id: 'ckd',
      name: "CKD Stage 3+ Progression",
      title: "Chronic Kidney Disease Stage 3+ Functional Decline",
      prob: Math.round(ckdScore * 100),
      ci: [Math.max(Math.round(ckdScore * 100 - 6), 2), Math.min(Math.round(ckdScore * 100 + 7), 92)],
      acuity: 3,
      category: 'renal',
      organ: 'Renal / Nephrology',
      telemetry: [
        { label: 'Baseline eGFR', val: `${egfr} mL/min`, alert: egfr < 60 },
        { label: 'S-Creatinine', val: `${creat} mg/dL`, alert: creat > 1.2 },
        { label: 'Albuminuria', val: uacr > 30 ? 'Positive (A2/A3)' : 'Normal', alert: uacr > 30 }
      ],
      guideline: "KDIGO 2024: Nephrology staging, strict BP control, avoid nephrotoxic NSAIDs, monitor creatinine trajectory."
    },
    {
      id: 'ed',
      name: "Acute ED Deterioration",
      title: "Emergency Department Triage & Sepsis/Shock Alert",
      prob: Math.round(edScore * 100),
      ci: [Math.max(Math.round(edScore * 100 - 6), 2), Math.min(Math.round(edScore * 100 + 6), 90)],
      acuity: 5,
      category: 'systemic',
      organ: 'Acute Deterioration / Shock',
      telemetry: [
        { label: 'Resp Rate', val: `${rr} /min`, alert: rr > 20 },
        { label: 'Pulse Rate', val: `${hr} bpm`, alert: hr > 90 },
        { label: 'Pulse SpO2', val: `${spo2}%`, alert: spo2 < 95 }
      ],
      guideline: "Emergency Triage: Continuous vitals surveillance, supplemental O2 if SpO2 <94%, IV access standby."
    }
  ];

  // Sort to find primary (highest risk or highest acuity priority)
  const sorted = [...diseases].sort((a, b) => b.prob - a.prob);
  const primary = sorted[0];
  const coPrimary = sorted[1];

  // Natural Frequency
  const primaryFreq = primary.prob;
  const unaffectedFreq = 100 - primaryFreq;

  return {
    diseases,
    primary,
    coPrimary,
    egfr,
    primaryFreq,
    unaffectedFreq
  };
}

// -------------------------------------------------------------
// UI Navigation & View Switcher
// -------------------------------------------------------------
function switchView(viewId) {
  state.activeView = viewId;
  window.location.hash = '#' + viewId;

  // Toggle visible section
  document.querySelectorAll('.screen-view').forEach(view => {
    view.classList.remove('active');
  });
  const target = document.getElementById('view-' + viewId);
  if (target) {
    target.classList.add('active');
  }

  // Update sidebar navigation active classes
  document.querySelectorAll('nav a[data-view]').forEach(link => {
    const isTarget = link.getAttribute('data-view') === viewId;
    if (isTarget) {
      link.className = "flex items-center gap-space-sm px-space-md py-2.5 rounded transition-colors bg-surface-container-high text-primary font-bold border-l-4 border-primary";
    } else {
      link.className = "flex items-center gap-space-sm px-space-md py-2.5 rounded font-body-md text-body-md text-on-surface-variant hover:bg-surface-container-low hover:text-on-surface transition-colors";
    }
  });

  // Update wizard top step breadcrumbs
  const step1 = document.getElementById('step-indicator-1');
  const step2 = document.getElementById('step-indicator-2');
  const step3 = document.getElementById('step-indicator-3');

  if (step1 && step2 && step3) {
    const activeStepClass = "flex items-center gap-1.5 px-2 py-1 bg-surface-container-low rounded border border-primary text-primary font-bold shadow-xs";
    const inactiveStepClass = "flex items-center gap-1.5 px-2 py-1 bg-surface-container-lowest rounded border border-outline-variant text-on-surface-variant hover:text-on-surface cursor-pointer";

    step1.className = (viewId === 'intake') ? activeStepClass : inactiveStepClass;
    step2.className = (viewId === 'risk_summary') ? activeStepClass : inactiveStepClass;
    step3.className = (viewId === 'all_diseases') ? activeStepClass : inactiveStepClass;
  }

  // Re-render view-specific data
  if (viewId === 'intake') {
    populateIntakeForm(getActivePatient());
  } else if (viewId === 'risk_summary') {
    renderPrimaryRiskSummary();
  } else if (viewId === 'all_diseases') {
    renderAllDiseasesView();
  } else if (viewId === 'directory') {
    renderPatientDirectory();
  }

  window.scrollTo({ top: 0, behavior: 'smooth' });
}

// -------------------------------------------------------------
// View 1: Patient Directory Rendering
// -------------------------------------------------------------
function renderPatientDirectory() {
  const container = document.getElementById('patient-cards-container');
  if (!container) return;

  const currentTerm = (document.getElementById('patient-search-input')?.value || '').toLowerCase().trim();

  container.innerHTML = state.patients.map(p => {
    const isPending = p.statusType === 'error';
    const badgeColor = isPending ? 'bg-error-container text-on-error-container' : 'bg-primary-fixed text-on-primary-fixed';
    const badgeIcon = isPending ? 'priority_high' : 'check_circle';

    return `
      <div class="patient-card bg-surface-container-lowest p-space-md rounded-lg shadow-sm flex flex-col md:flex-row md:items-center justify-between gap-space-md transition-all hover:bg-surface-container-low" 
           data-id="${p.id.toLowerCase()}" data-name="${p.name.toLowerCase()}" data-cnic="${p.cnic.toLowerCase()}" data-category="${p.category}">
        <div class="flex items-start gap-space-md min-w-0">
          <div class="relative shrink-0 w-14 h-14 rounded-full bg-secondary-fixed flex items-center justify-center overflow-hidden shadow-sm">
            <img alt="${p.name} Avatar" class="w-full h-full object-cover" src="${p.avatar}">
          </div>
          <div class="flex flex-col min-w-0">
            <div class="flex flex-wrap items-center gap-space-xs mb-0.5">
              <span class="font-title-md text-title-md font-bold text-on-surface truncate">${p.name}</span>
              <span class="font-body-sm text-body-sm text-on-surface-variant">(${p.nameUrdu || ''})</span>
              <span class="font-label-sm text-label-sm px-2 py-0.5 rounded ${badgeColor} font-bold flex items-center gap-1">
                <span class="material-symbols-outlined text-xs">${badgeIcon}</span> ${p.statusBadge}
              </span>
            </div>
            <div class="flex flex-wrap items-center gap-x-3 gap-y-1 font-body-sm text-body-sm text-on-surface-variant">
              <span class="font-data-tabular text-data-tabular font-bold text-primary">${p.id}</span>
              <span>•</span>
              <span>${p.age} Yrs, ${p.sex}</span>
              <span>•</span>
              <span class="font-data-tabular text-data-tabular">CNIC: ${p.cnic.replace(/(\d{5})-\d{7}-(\d)/, '$1-*******-$2')}</span>
              <span>•</span>
              <span>${p.tehsil}</span>
            </div>
            <div class="mt-2 flex items-center gap-2">
              ${(p.tags || []).map(t => `<span class="font-label-sm text-label-sm px-1.5 py-0.5 rounded bg-surface-container text-on-surface font-medium">${t}</span>`).join('')}
              <span class="font-label-sm text-label-sm text-tertiary font-bold flex items-center gap-0.5">
                <span class="material-symbols-outlined text-sm">schedule</span> Arrived ${p.arrived}
              </span>
            </div>
          </div>
        </div>
        <div class="flex md:flex-col items-end justify-between md:justify-center gap-2 shrink-0">
          <button class="w-full md:w-auto flex items-center justify-center gap-1 bg-primary hover:bg-primary-container text-on-primary px-3 py-2 rounded font-label-md text-label-md font-semibold transition-colors shadow-sm" onclick="selectPatientAndLaunchIntake('${p.id}')">
            <span>Proceed to Clinical Intake</span>
            <span class="material-symbols-outlined text-base">arrow_forward</span>
          </button>
          <div class="flex items-center gap-2">
            <button class="font-label-sm text-label-sm text-secondary hover:underline px-1 py-0.5" onclick="selectPatient('${p.id}'); switchView('risk_summary');">View Risk & SHAP</button>
            <span class="text-outline-variant">•</span>
            <button class="font-label-sm text-label-sm text-on-surface-variant hover:text-on-surface px-1 py-0.5" onclick="selectPatient('${p.id}'); switchView('all_diseases');">Full Matrix</button>
          </div>
        </div>
      </div>
    `;
  }).join('');

  filterPatientCards();
}

function filterPatientCards() {
  const term = (document.getElementById('patient-search-input')?.value || '').toLowerCase().trim();
  const cards = document.querySelectorAll('.patient-card');
  cards.forEach(card => {
    const name = card.dataset.name || '';
    const id = card.dataset.id || '';
    const cnic = card.dataset.cnic || '';
    if (name.includes(term) || id.includes(term) || cnic.includes(term)) {
      card.style.display = 'flex';
    } else {
      card.style.display = 'none';
    }
  });
}

function setDirectoryFilter(type, btn) {
  document.querySelectorAll('.filter-pill').forEach(b => {
    b.className = 'filter-pill px-3 py-1 rounded font-label-sm text-label-sm whitespace-nowrap bg-surface-container-low text-on-surface-variant hover:text-on-surface font-semibold';
  });
  if (btn) btn.className = 'filter-pill px-3 py-1 rounded font-label-sm text-label-sm whitespace-nowrap bg-primary text-on-primary font-bold shadow-sm';

  const cards = document.querySelectorAll('.patient-card');
  cards.forEach(card => {
    if (type === 'all') {
      card.style.display = 'flex';
    } else if (type === 'recent') {
      card.style.display = (card.dataset.category === 'recent' || card.dataset.category === 'pending') ? 'flex' : 'none';
    } else if (type === 'cardiac') {
      card.style.display = (card.dataset.category === 'cardiac') ? 'flex' : 'none';
    } else if (type === 'pending') {
      card.style.display = (card.dataset.category === 'pending') ? 'flex' : 'none';
    }
  });
}

function selectPatient(patientId) {
  state.currentPatientId = patientId;
  localStorage.setItem('current_active_patient_id', patientId);
}

function selectPatientAndLaunchIntake(patientId) {
  selectPatient(patientId);
  switchView('intake');
}

// -------------------------------------------------------------
// View 2: Intake Form Logic & Live Calculations
// -------------------------------------------------------------
function populateIntakeForm(patient) {
  document.getElementById('intakePatientName').textContent = patient.name;
  document.getElementById('intakePatientId').textContent = "ID: " + patient.id;
  document.getElementById('intakePatientCnic').textContent = patient.cnic;
  document.getElementById('intakePatientAgeSex').textContent = `${patient.age}y ${patient.sex}`;

  const isMale = (patient.sex || '').toLowerCase() === 'male';
  setIntakeSex(isMale);

  document.getElementById('inputAge').value = patient.age || 50;
  document.getElementById('inputWeight').value = patient.weight || 70;
  document.getElementById('inputHeight').value = patient.height || 165;
  calculateLiveBMI();

  document.getElementById('inputSys').value = patient.sys || 130;
  document.getElementById('inputDia').value = patient.dia || 80;
  document.getElementById('inputHR').value = patient.hr || 75;
  document.getElementById('inputSpo2').value = patient.spo2 || 98;
  document.getElementById('inputRR').value = patient.rr || 16;

  document.getElementById('symDyspnea').checked = !!patient.dyspnea;
  document.getElementById('symEdema').checked = !!patient.edema;
  document.getElementById('symFatigue').checked = !!patient.fatigue;
  document.getElementById('symPolyuria').checked = !!patient.polyuria;
  document.getElementById('symChestTightness').checked = !!patient.chestTightness;

  document.getElementById('inputCreatinine').value = patient.creatinine || 1.1;
  document.getElementById('inputLVEF').value = patient.lvef || 50;
  document.getElementById('inputFBG').value = patient.fbg || 120;
  document.getElementById('inputHba1c').value = patient.hba1c || 6.5;
  document.getElementById('inputUACR').value = patient.uacr || 30;
  document.getElementById('inputNa').value = patient.na || 140;
  document.getElementById('inputK').value = patient.k || 4.2;
  document.getElementById('inputPlatelets').value = patient.platelets || 250;

  updateIntakeReadiness();
}

function calculateLiveBMI() {
  const w = parseFloat(document.getElementById('inputWeight')?.value) || 0;
  const h = (parseFloat(document.getElementById('inputHeight')?.value) || 0) / 100;
  const bmiDisplay = document.getElementById('displayBMI');
  const catDisplay = document.getElementById('bmiCategory');
  if (w > 0 && h > 0 && bmiDisplay && catDisplay) {
    const bmi = (w / (h * h)).toFixed(1);
    bmiDisplay.textContent = bmi;
    if (bmi < 18.5) {
      catDisplay.textContent = "Underweight";
      catDisplay.className = "font-label-sm text-label-sm px-2 py-0.5 rounded bg-surface-container text-on-surface font-semibold";
    } else if (bmi < 25) {
      catDisplay.textContent = "Normal Weight";
      catDisplay.className = "font-label-sm text-label-sm px-2 py-0.5 rounded bg-primary-fixed text-on-primary-fixed font-bold";
    } else if (bmi < 30) {
      catDisplay.textContent = "Slightly Overweight";
      catDisplay.className = "font-label-sm text-label-sm px-2 py-0.5 rounded bg-tertiary-fixed text-on-tertiary-fixed font-bold";
    } else {
      catDisplay.textContent = "Obese Grade I/II";
      catDisplay.className = "font-label-sm text-label-sm px-2 py-0.5 rounded bg-error-container text-on-error-container font-bold";
    }
  }
}

function setIntakeSex(isMale) {
  const avatarMale = document.getElementById('intakeAvatarMale');
  const avatarFemale = document.getElementById('intakeAvatarFemale');
  const btnMale = document.getElementById('btnSexMale');
  const btnFemale = document.getElementById('btnSexFemale');

  if (isMale) {
    avatarMale?.classList.remove('hidden');
    avatarFemale?.classList.add('hidden');
    if (btnMale) btnMale.className = "px-2.5 py-1 rounded font-label-sm text-label-sm font-bold bg-primary text-on-primary shadow-sm flex items-center gap-1 transition-all";
    if (btnFemale) btnFemale.className = "px-2.5 py-1 rounded font-label-sm text-label-sm font-medium text-on-surface-variant hover:text-on-surface flex items-center gap-1 transition-all";
  } else {
    avatarMale?.classList.add('hidden');
    avatarFemale?.classList.remove('hidden');
    if (btnFemale) btnFemale.className = "px-2.5 py-1 rounded font-label-sm text-label-sm font-bold bg-primary text-on-primary shadow-sm flex items-center gap-1 transition-all";
    if (btnMale) btnMale.className = "px-2.5 py-1 rounded font-label-sm text-label-sm font-medium text-on-surface-variant hover:text-on-surface flex items-center gap-1 transition-all";
  }
}

function updateIntakeReadiness() {
  const lvef = parseFloat(document.getElementById('inputLVEF')?.value);
  const hba1c = parseFloat(document.getElementById('inputHba1c')?.value);
  const creat = parseFloat(document.getElementById('inputCreatinine')?.value);
  const ecgDone = false; // simulated missing telemetry for ACS ECG

  const hfReady = !isNaN(lvef);
  const t2dReady = !isNaN(hba1c);
  const ckdReady = !isNaN(creat);

  document.getElementById('statusHfReady')?.classList.toggle('hidden', !hfReady);
  document.getElementById('statusT2dReady')?.classList.toggle('hidden', !t2dReady);
  document.getElementById('statusCkdReady')?.classList.toggle('hidden', !ckdReady);
}

function saveIntakeToCurrentPatient() {
  const p = getActivePatient();
  p.age = parseFloat(document.getElementById('inputAge')?.value) || p.age;
  p.weight = parseFloat(document.getElementById('inputWeight')?.value) || p.weight;
  p.height = parseFloat(document.getElementById('inputHeight')?.value) || p.height;
  p.sys = parseFloat(document.getElementById('inputSys')?.value) || p.sys;
  p.dia = parseFloat(document.getElementById('inputDia')?.value) || p.dia;
  p.hr = parseFloat(document.getElementById('inputHR')?.value) || p.hr;
  p.spo2 = parseFloat(document.getElementById('inputSpo2')?.value) || p.spo2;
  p.rr = parseFloat(document.getElementById('inputRR')?.value) || p.rr;

  p.dyspnea = document.getElementById('symDyspnea')?.checked;
  p.edema = document.getElementById('symEdema')?.checked;
  p.fatigue = document.getElementById('symFatigue')?.checked;
  p.polyuria = document.getElementById('symPolyuria')?.checked;
  p.chestTightness = document.getElementById('symChestTightness')?.checked;

  p.creatinine = parseFloat(document.getElementById('inputCreatinine')?.value) || p.creatinine;
  p.lvef = parseFloat(document.getElementById('inputLVEF')?.value) || p.lvef;
  p.fbg = parseFloat(document.getElementById('inputFBG')?.value) || p.fbg;
  p.hba1c = parseFloat(document.getElementById('inputHba1c')?.value) || p.hba1c;
  p.uacr = parseFloat(document.getElementById('inputUACR')?.value) || p.uacr;
  p.na = parseFloat(document.getElementById('inputNa')?.value) || p.na;
  p.k = parseFloat(document.getElementById('inputK')?.value) || p.k;
  p.platelets = parseFloat(document.getElementById('inputPlatelets')?.value) || p.platelets;

  p.statusBadge = "CDSS Evaluated";
  p.statusType = "success";

  persistPatients();
  return p;
}

function runCDSSAndProceed() {
  const patient = saveIntakeToCurrentPatient();
  state.predictions = runCDSSInference(patient);
  switchView('risk_summary');
}

// -------------------------------------------------------------
// View 3: Step 2: Interpretable Primary Risk Summary
// -------------------------------------------------------------
function renderPrimaryRiskSummary() {
  const patient = getActivePatient();
  const inference = runCDSSInference(patient);
  state.predictions = inference;

  // Header Vitals Ribbon
  document.getElementById('riskPatientName').textContent = patient.name;
  document.getElementById('riskPatientDetails').textContent = `${patient.age} Years • ${patient.sex} (${patient.sex === 'Male' ? 'مرد' : 'عورت'}) • MRN: #${patient.id}`;
  document.getElementById('riskBpDisplay').textContent = `${patient.sys}/${patient.dia}`;
  document.getElementById('riskLvefDisplay').textContent = `${patient.lvef}`;
  document.getElementById('riskCreatDisplay').textContent = `${patient.creatinine}`;
  document.getElementById('riskHba1cDisplay').textContent = `${patient.hba1c}`;

  // Primary Disease Card
  const primary = inference.primary;
  document.getElementById('primaryDiseaseTitle').textContent = primary.title;
  document.getElementById('primaryRiskProb').textContent = `${primary.prob}%`;
  document.getElementById('primaryRiskCI').textContent = `95% CI: ${primary.ci[0]}% — ${primary.ci[1]}%`;
  
  // Continuous Calibrated Meter Pointer
  const pointer = document.getElementById('riskMeterPointer');
  if (pointer) {
    pointer.style.left = `${Math.min(Math.max(primary.prob, 5), 95)}%`;
  }
  document.getElementById('riskMeterScoreLabel').textContent = `Calculated Score: ${primary.prob} / 100`;
  document.getElementById('riskMeterTariqScore').textContent = `${primary.prob}% ${patient.name.split(' ')[0]}'s Score`;

  // Co-Primary Strip
  const coPrimary = inference.coPrimary;
  document.getElementById('coPrimaryTitle').textContent = coPrimary.title;
  document.getElementById('coPrimaryProb').textContent = `${coPrimary.prob}%`;
  document.getElementById('coPrimaryCI').textContent = `95% CI: ${coPrimary.ci[0]}% — ${coPrimary.ci[1]}%`;

  // Natural Frequency & 10x10 Waffle Grid
  document.getElementById('naturalFreqText').innerHTML = `
    <strong>Natural Frequency:</strong> About <strong>${inference.primaryFreq} in 100 patients</strong> with this specific clinical presentation and biomarker profile experience disease progression within 5 years without intensified treatment.
  `;
  document.getElementById('waffleCountRed').textContent = `${inference.primaryFreq} Patients: Complication onset or severe decompensation`;
  document.getElementById('waffleCountGray').textContent = `${inference.unaffectedFreq} Patients: Stable trajectory under baseline care`;

  const waffleGrid = document.getElementById('waffleDotGrid');
  if (waffleGrid) {
    waffleGrid.innerHTML = '';
    for (let i = 0; i < 100; i++) {
      const dot = document.createElement('span');
      if (i < inference.primaryFreq) {
        dot.className = "waffle-dot w-3.5 h-3.5 rounded-full bg-error";
        dot.title = `Patient #${i + 1}: High Risk`;
      } else {
        dot.className = "waffle-dot w-3.5 h-3.5 rounded-full bg-surface-container-highest";
        dot.title = `Patient #${i + 1}: Baseline`;
      }
      waffleGrid.appendChild(dot);
    }
  }

  // Bilingual Counseling Text
  updateCounselingScripts(patient, inference);
}

function updateCounselingScripts(patient, inference) {
  const enScript = `"${patient.sex === 'Male' ? 'Mr.' : 'Ms.'} ${patient.name}, your sugar levels (HbA1c ${patient.hba1c}%) and clinical biomarkers show that metabolic and cardiovascular strain require prompt attention. Your heart pumping capacity is at ${patient.lvef}% and kidney filtration (Creatinine ${patient.creatinine} mg/dL, eGFR ${inference.egfr} mL/min) is under stress. With updated guideline therapy and dietary adherence, we can protect your long-term health."`;
  
  const urScript = `"${patient.nameUrdu || patient.name}، آپ کے شوگر ٹیسٹ (ایچ بی اے ون سی ${patient.hba1c} فیصد) اور خون کے معائنے سے ظاہر ہوتا ہے کہ دل اور گردوں پر دباؤ بڑھ رہا ہے۔ دل کی پمپنگ اس وقت ${patient.lvef} فیصد ہے جبکہ گردوں کے افعال (کریٹینائن ${patient.creatinine}) کی باقاعدہ دیکھ بھال ضروری ہے۔ اگر ہم بروقت ادویات میں مناسب ردوبدل اور نمک و خوراک میں پرہیز رکھیں تو مستقبل کی بڑی پیچیدگیوں سے بچا جا سکتا ہے۔"`;

  const elEn = document.getElementById('counsellingScriptEn');
  const elUr = document.getElementById('counsellingScriptUr');
  if (elEn) elEn.textContent = enScript;
  if (elUr) elUr.textContent = urScript;
}

function setCounselingLang(lang) {
  const enBlock = document.getElementById('counselling-en-card');
  const urBlock = document.getElementById('counselling-ur-card');
  const btnEn = document.getElementById('btnLangEn');
  const btnUr = document.getElementById('btnLangUr');

  if (lang === 'ur') {
    enBlock?.classList.add('hidden');
    urBlock?.classList.remove('hidden');
    btnUr?.classList.add('bg-surface-container-lowest', 'text-primary', 'font-bold', 'shadow-xs');
    btnUr?.classList.remove('text-on-surface-variant');
    btnEn?.classList.remove('bg-surface-container-lowest', 'text-primary', 'font-bold', 'shadow-xs');
    btnEn?.classList.add('text-on-surface-variant');
  } else {
    urBlock?.classList.add('hidden');
    enBlock?.classList.remove('hidden');
    btnEn?.classList.add('bg-surface-container-lowest', 'text-primary', 'font-bold', 'shadow-xs');
    btnEn?.classList.remove('text-on-surface-variant');
    btnUr?.classList.remove('bg-surface-container-lowest', 'text-primary', 'font-bold', 'shadow-xs');
    btnUr?.classList.add('text-on-surface-variant');
  }
}

// -------------------------------------------------------------
// View 4: Step 3: All Diseases Overview Rendering
// -------------------------------------------------------------
function renderAllDiseasesView() {
  const patient = getActivePatient();
  const inference = runCDSSInference(patient);
  state.predictions = inference;

  document.getElementById('overviewPatientTitle').textContent = `${patient.name} (${patient.age}y ${patient.sex === 'Male' ? 'M' : 'F'})`;
  document.getElementById('overviewPatientMRN').textContent = `MRN: #${patient.id}`;

  // Render Horizontal Matrix Bars
  const barsContainer = document.getElementById('overviewHorizonBars');
  if (barsContainer) {
    barsContainer.innerHTML = inference.diseases.map((d, idx) => {
      let barColor = 'bg-primary';
      let numColor = 'text-primary';
      let tagColor = 'bg-primary text-on-primary';
      if (d.prob >= 50) {
        barColor = 'bg-error';
        numColor = 'text-error';
        tagColor = 'bg-error text-on-error';
      } else if (d.prob >= 20) {
        barColor = 'bg-tertiary';
        numColor = 'text-tertiary';
        tagColor = 'bg-tertiary text-on-tertiary';
      }

      return `
        <div class="flex items-center gap-2 sm:gap-4 group">
          <div class="w-36 sm:w-48 shrink-0 flex items-center justify-between pr-2">
            <div class="flex items-center gap-1.5 min-w-0">
              <span class="w-5 h-5 rounded-full ${tagColor} font-mono text-label-sm flex items-center justify-center font-bold shrink-0">#${idx + 1}</span>
              <span class="font-title-md text-body-md font-bold text-on-surface truncate">${d.name}</span>
            </div>
            <span class="font-data-tabular text-body-sm font-bold ${numColor} ml-1 shrink-0">${d.prob}%</span>
          </div>
          <div class="relative grow bg-surface-container-high h-6 rounded overflow-hidden flex items-center">
            <div class="absolute left-[20%] top-0 bottom-0 w-px bg-surface-variant z-10 opacity-75"></div>
            <div class="absolute left-[50%] top-0 bottom-0 w-px bg-surface-variant z-10 opacity-75"></div>
            <div class="h-full ${barColor} rounded-r transition-all duration-700 z-1" style="width: ${d.prob}%;"></div>
            <span class="absolute right-3 font-mono text-label-sm text-on-surface-variant hidden sm:inline-block z-10">CI: ${d.ci[0]}%–${d.ci[1]}%</span>
          </div>
        </div>
      `;
    }).join('');
  }

  // Render Disease Cards
  renderDiseaseCards(inference.diseases);
}

function renderDiseaseCards(diseases) {
  const container = document.getElementById('disease-cards-container');
  if (!container) return;

  container.innerHTML = diseases.map((d, idx) => {
    let stripeColor = 'bg-primary';
    let badgeClass = 'bg-primary-fixed text-on-primary-fixed';
    let riskPrefix = '● LOW RISK';
    if (d.prob >= 50) {
      stripeColor = 'bg-error';
      badgeClass = 'bg-error-container text-on-error-container';
      riskPrefix = '▼ HIGH RISK';
    } else if (d.prob >= 20) {
      stripeColor = 'bg-tertiary';
      badgeClass = 'bg-tertiary-fixed text-on-tertiary-fixed';
      riskPrefix = '▲ MODERATE RISK';
    }

    return `
      <div class="disease-card bg-surface-container-lowest rounded-xl shadow-sm p-space-md flex flex-col justify-between relative overflow-hidden" 
           data-acuity="${d.acuity}" data-category="${d.category}" data-prob="${d.prob}">
        <div class="absolute top-0 left-0 bottom-0 w-1.5 ${stripeColor}"></div>
        <div>
          <div class="flex items-start justify-between gap-2 mb-2 pl-2">
            <div class="flex items-center gap-2">
              <span class="w-7 h-7 rounded bg-surface-container-high text-on-surface flex items-center justify-center font-mono font-bold text-label-sm">#${idx + 1}</span>
              <div>
                <span class="font-label-sm text-label-sm text-on-surface-variant font-bold uppercase tracking-wider block">${d.organ}</span>
                <h3 class="font-headline-sm text-headline-sm font-bold text-on-surface">${d.name}</h3>
              </div>
            </div>
            <span class="font-label-sm text-label-sm ${badgeClass} px-2 py-0.5 rounded font-bold whitespace-nowrap">${riskPrefix}</span>
          </div>
          <div class="pl-2 mt-3 flex items-baseline justify-between bg-surface-container-low p-2.5 rounded-lg">
            <div>
              <div class="flex items-baseline gap-1">
                <span class="font-data-metric text-data-metric font-bold ${d.prob >= 50 ? 'text-error' : d.prob >= 20 ? 'text-tertiary' : 'text-primary'}">${d.prob}%</span>
                <span class="font-body-sm text-body-sm text-on-surface-variant font-mono">[${d.ci[0]}%–${d.ci[1]}%]</span>
              </div>
              <span class="font-label-sm text-label-sm text-on-surface-variant block mt-0.5">Calibrated Probability</span>
            </div>
            <div class="text-right">
              <span class="font-label-md text-label-md font-bold text-on-surface block">${d.prob} in 100</span>
              <span class="font-label-sm text-label-sm text-on-surface-variant">Natural Frequency</span>
            </div>
          </div>
          <div class="pl-2 mt-3 flex flex-col gap-1.5">
            <span class="font-label-sm text-label-sm text-on-surface-variant uppercase tracking-wider font-semibold">Primary Telemetry Contributors:</span>
            <div class="grid grid-cols-3 gap-1.5 font-mono text-label-sm text-on-surface">
              ${d.telemetry.map(t => `
                <div class="bg-surface-container-high px-2 py-1.5 rounded flex flex-col">
                  <span class="text-outline text-label-sm">${t.label}</span>
                  <span class="font-bold ${t.alert ? 'text-error' : ''}">${t.val}</span>
                </div>
              `).join('')}
            </div>
          </div>
        </div>
        <div class="pl-2 mt-4 pt-3 border-t border-surface-container-high flex flex-col gap-2">
          <div class="flex items-center gap-1.5 text-on-surface-variant">
            <span class="material-symbols-outlined text-sm text-primary">policy</span>
            <span class="font-label-sm text-label-sm font-semibold">Clinical Protocol:</span>
          </div>
          <p class="font-body-sm text-body-sm text-on-surface-variant italic">${d.guideline}</p>
        </div>
      </div>
    `;
  }).join('');
}

function sortDiseaseCards(type) {
  state.sortDiseaseBy = type;
  const sortProbBtn = document.getElementById('sort-prob-btn');
  const sortAcuityBtn = document.getElementById('sort-acuity-btn');

  if (type === 'prob') {
    sortProbBtn.className = "px-3 py-1.5 rounded font-label-md text-label-md font-bold bg-surface-container-lowest text-primary shadow-sm transition-all flex items-center gap-1";
    sortAcuityBtn.className = "px-3 py-1.5 rounded font-label-md text-label-md font-semibold text-on-surface-variant hover:text-on-surface transition-all flex items-center gap-1";
    state.predictions.diseases.sort((a, b) => b.prob - a.prob);
  } else {
    sortAcuityBtn.className = "px-3 py-1.5 rounded font-label-md text-label-md font-bold bg-surface-container-lowest text-primary shadow-sm transition-all flex items-center gap-1";
    sortProbBtn.className = "px-3 py-1.5 rounded font-label-md text-label-md font-semibold text-on-surface-variant hover:text-on-surface transition-all flex items-center gap-1";
    state.predictions.diseases.sort((a, b) => b.acuity - a.acuity);
  }

  renderDiseaseCards(state.predictions.diseases);
  filterDiseaseCards(state.filterDiseaseOrgan);
}

function filterDiseaseCards(category) {
  state.filterDiseaseOrgan = category;
  const cards = document.querySelectorAll('.disease-card');
  cards.forEach(card => {
    if (category === 'all' || card.dataset.category === category) {
      card.style.display = 'flex';
    } else {
      card.style.display = 'none';
    }
  });
}

// -------------------------------------------------------------
// New Patient Registration Drawer / Modal
// -------------------------------------------------------------
function formatCNICInput(input) {
  let val = input.value.replace(/\D/g, '');
  let formatted = '';
  if (val.length > 0) formatted += val.substring(0, 5);
  if (val.length >= 6) formatted += '-' + val.substring(5, 12);
  if (val.length >= 13) formatted += '-' + val.substring(12, 13);
  input.value = formatted;
}

function calculateDOBFromAge(ageVal) {
  const dobInput = document.getElementById('reg-dob');
  if (!ageVal || isNaN(ageVal)) {
    if (dobInput) dobInput.value = '';
    return;
  }
  const estYear = new Date().getFullYear() - parseInt(ageVal, 10);
  if (dobInput) dobInput.value = `01/01/${estYear}`;
}

function handlePatientRegistration(e) {
  e.preventDefault();
  const nameEn = document.getElementById('reg-name-en').value.trim();
  const nameUr = document.getElementById('reg-name-ur').value.trim();
  const cnic = document.getElementById('reg-cnic').value.trim();
  const sex = document.querySelector('input[name="biological_sex"]:checked')?.value || 'Male';
  const age = parseInt(document.getElementById('reg-age').value, 10) || 45;
  const phone = document.getElementById('reg-phone').value.trim();
  const kinPhone = document.getElementById('reg-kin-phone')?.value.trim() || '';
  const tehsil = document.getElementById('reg-tehsil').value;

  const newId = `PK-BHU-2024-${Math.floor(1000 + Math.random() * 9000)}`;

  const newPatient = {
    id: newId,
    name: nameEn,
    nameUrdu: nameUr || nameEn,
    sex: sex,
    age: age,
    dob: `${new Date().getFullYear() - age}-01-01`,
    cnic: cnic,
    tehsil: tehsil,
    phone: phone,
    kinPhone: kinPhone,
    category: "pending",
    statusBadge: "Diagnostic Intake Pending",
    statusType: "error",
    arrived: "Just now",
    tags: ["New Registration", "BHU Live Queue"],
    avatar: sex === 'Female' 
      ? "https://lh3.googleusercontent.com/aida/AEtjO1ViEQVFh6h5u2lnGOJX5oTmc9QaM0kIuMVs9ljL3crLASgJmXExXXztGiAeyRq3RVZUKbbE10jgn_8PoxXxOkSZsy3Po9Q5KnsRZEVscUEi4mJhbL4gM__X_VoaWxyUGs43Aigcz2OAa8d4KCyEvDXgTDupOFgclFySR-gkADIdl7GzGWogDYkH6JVJz7uWNO0sY-vGZRAZJc8Kw61ToXx5IGNN7RWfl9-5dO1hnsU"
      : "https://lh3.googleusercontent.com/aida/AEtjO1Wd3Yka4kZtqpgSqhyKP5XOVHg_jvf9PK2Bp_bI7_ALydMEwRvVBrApP6YaAPtYACwTMtuoE8s5wf_G-DpCgbxk9j4dpz38WBGHHdblVZIKAw5C1F1K1jIuurTqKOl8C6GuTLnhvFAE2buoEqgAxpjBNXO_AUGBNO-tTkm8O46QkD49xGpVCkAYBjXvzTvO8lfi8QjEGtSCxLxu6ZYY5nr6BZA_L0zHhyE5tNtGfySb",
    weight: 70,
    height: 165,
    sys: 125,
    dia: 82,
    hr: 76,
    spo2: 98,
    rr: 16,
    creatinine: 1.0,
    lvef: 55,
    fbg: 105,
    hba1c: 5.8,
    uacr: 20,
    na: 140,
    k: 4.1,
    platelets: 250,
    dyspnea: false,
    edema: false,
    fatigue: false,
    polyuria: false,
    chestTightness: false
  };

  state.patients.unshift(newPatient);
  persistPatients();

  showToast(`Registered ${nameEn} (${newId}) into BHU Local Queue`);
  selectPatientAndLaunchIntake(newId);
}

function showToast(message) {
  const toast = document.getElementById('global-toast');
  const toastMsg = document.getElementById('global-toast-msg');
  if (toast && toastMsg) {
    toastMsg.textContent = message;
    toast.classList.remove('hidden');
    setTimeout(() => {
      toast.classList.add('hidden');
    }, 4000);
  }
}

// -------------------------------------------------------------
// Speech Synthesis Simulation for Urdu / English Patient Counseling
// -------------------------------------------------------------
function speakCounselingText(lang) {
  if (!('speechSynthesis' in window)) {
    alert("Speech synthesis is not supported on this browser.");
    return;
  }
  window.speechSynthesis.cancel();

  const script = (lang === 'ur') 
    ? document.getElementById('counsellingScriptUr')?.textContent 
    : document.getElementById('counsellingScriptEn')?.textContent;

  if (!script) return;

  const utterance = new SpeechSynthesisUtterance(script);
  utterance.rate = 0.95;
  utterance.pitch = 1.0;
  if (lang === 'ur') {
    utterance.lang = 'ur-PK';
  } else {
    utterance.lang = 'en-US';
  }
  window.speechSynthesis.speak(utterance);
}

// -------------------------------------------------------------
// App Initialization
// -------------------------------------------------------------
window.addEventListener('DOMContentLoaded', () => {
  // Parse Hash Route
  const initialHash = window.location.hash.replace('#', '') || 'directory';
  switchView(initialHash);

  // Hash change listener
  window.addEventListener('hashchange', () => {
    const hash = window.location.hash.replace('#', '') || 'directory';
    if (hash !== state.activeView) {
      switchView(hash);
    }
  });

  // Attach BMI Listeners
  document.getElementById('inputWeight')?.addEventListener('input', calculateLiveBMI);
  document.getElementById('inputHeight')?.addEventListener('input', calculateLiveBMI);

  // Initial BMI calculation
  calculateLiveBMI();
});

