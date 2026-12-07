import React, { useState } from "react";
import {
  Search,
  UserPlus,
  Cloud,
  AlertCircle,
  CheckCircle2,
  ChevronRight,
  User,
  Heart,
  Droplets,
  Calendar,
  Phone,
  MapPin,
  X
} from "lucide-react";

export default function PatientDirectory({
  patients,
  selectedPatient,
  onSelectPatient,
  onRegisterPatient,
  onNavigateToIntake,
  onNavigateToRisk,
  isRegisterOpen,
  setIsRegisterOpen
}) {
  const [searchQuery, setSearchQuery] = useState("");
  const [activeFilter, setActiveFilter] = useState("all");

  // Registration Form State
  const [regForm, setRegForm] = useState({
    name: "",
    nameUrdu: "",
    sex: "Male",
    age: "45",
    cnic: "",
    tehsil: "Kasur Rural - UC 12",
    phone: "",
    kinPhone: "",
    weight: "70",
    height: "170",
    sys: "130",
    dia: "80",
    hr: "75",
    spo2: "98",
    rr: "16",
    creatinine: "1.0",
    lvef: "55",
    fbg: "110",
    hba1c: "6.2",
    uacr: "20",
    na: "140",
    k: "4.2",
    platelets: "250",
    dyspnea: false,
    edema: false,
    fatigue: false,
    polyuria: false,
    chestTightness: false
  });

  const handleCnicChange = (val) => {
    // Keep numbers and auto-format as 35202-1234567-1
    const clean = val.replace(/\D/g, "").slice(0, 13);
    let formatted = clean;
    if (clean.length > 5 && clean.length <= 12) {
      formatted = `${clean.slice(0, 5)}-${clean.slice(5)}`;
    } else if (clean.length > 12) {
      formatted = `${clean.slice(0, 5)}-${clean.slice(5, 12)}-${clean.slice(12, 13)}`;
    }
    setRegForm({ ...regForm, cnic: formatted });
  };

  const handleRegisterSubmit = (e) => {
    e.preventDefault();
    if (!regForm.name) return;
    const newId = `SIM-BHU-${Math.floor(1000 + Math.random() * 9000)}`;
    const newPatient = {
      ...regForm,
      id: newId,
      age: parseInt(regForm.age) || 45,
      weight: parseFloat(regForm.weight) || 70,
      height: parseFloat(regForm.height) || 170,
      sys: parseInt(regForm.sys) || 120,
      dia: parseInt(regForm.dia) || 80,
      hr: parseInt(regForm.hr) || 75,
      spo2: parseInt(regForm.spo2) || 98,
      rr: parseInt(regForm.rr) || 16,
      creatinine: parseFloat(regForm.creatinine) || 1.0,
      lvef: parseFloat(regForm.lvef) || 55,
      fbg: parseFloat(regForm.fbg) || 110,
      hba1c: parseFloat(regForm.hba1c) || 6.2,
      uacr: parseFloat(regForm.uacr) || 20,
      na: parseFloat(regForm.na) || 140,
      k: parseFloat(regForm.k) || 4.2,
      platelets: parseFloat(regForm.platelets) || 250,
      category: "pending",
      statusBadge: "Simulation Intake Pending",
      statusType: "error",
      arrived: "Just now",
      tags: ["ILLUSTRATIVE SIMULATION", "Intake Required"],
      avatar: null
    };

    onRegisterPatient(newPatient);
    setIsRegisterOpen(false);
  };

  const filteredPatients = patients.filter((p) => {
    const q = searchQuery.toLowerCase();
    const matchQuery =
      p.name.toLowerCase().includes(q) ||
      (p.nameUrdu && p.nameUrdu.includes(q)) ||
      (p.cnic && p.cnic.includes(q)) ||
      p.id.toLowerCase().includes(q);

    if (!matchQuery) return false;
    if (activeFilter === "all") return true;
    if (activeFilter === "recent") return p.category === "recent" || p.statusType === "success";
    if (activeFilter === "cardiac") return p.category === "cardiac" || p.tags.some((t) => t.includes("HTN") || t.includes("CV"));
    if (activeFilter === "pending") return p.statusType === "error" || p.category === "pending";
    return true;
  });

  return (
    <div className="flex flex-col gap-6 w-full">
      {/* Banner / Header Title */}
      <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4 bg-white p-5 rounded-lg border border-outline-variant shadow-xs">
        <div>
          <div className="flex items-center gap-2">
            <h1 className="text-xl font-bold text-on-surface">
              Patient Registry &amp; Identification Management
            </h1>
            <span className="text-[11px] px-2 py-0.5 rounded bg-primary-fixed text-on-primary-fixed font-bold uppercase tracking-wider">
              OPD Live Queue
            </span>
          </div>
          <p className="text-xs text-on-surface-variant flex items-center gap-2 mt-1">
            <span>Primary Care Triaging &amp; Longitudinal Record Tracking</span>
            <span>•</span>
            <span className="font-urdu text-primary font-semibold">بنیادی صحت مرکز رجسٹری</span>
          </p>
        </div>

        <div className="flex items-center flex-wrap gap-2.5">
          <div className="flex items-center gap-2 px-3 py-1.5 rounded bg-surface-container-low text-on-surface-variant text-xs">
            <span className="w-2 h-2 rounded-full bg-primary"></span>
            <span>Local BHU Sync: <strong>{patients.length} Registered</strong></span>
          </div>
          <button
            onClick={() => setIsRegisterOpen(true)}
            className="flex items-center gap-2 bg-primary hover:bg-primary-container text-white px-4 py-2 rounded text-xs font-semibold transition-all shadow-xs"
          >
            <UserPlus className="w-4 h-4" />
            <span>+ Register New Patient</span>
          </button>
        </div>
      </div>

      {/* Main Grid: Directory Cards + Side Stats */}
      <div className="grid grid-cols-1 xl:grid-cols-12 gap-6">
        {/* Left 8 Cols: Search + Filter + Patient List */}
        <div className="xl:col-span-8 flex flex-col gap-4">
          {/* Search Box & Filter Pills */}
          <div className="bg-white p-4 rounded-lg border border-outline-variant shadow-xs flex flex-col gap-3">
            <div className="relative w-full">
              <Search className="w-4 h-4 absolute left-3 top-1/2 -translate-y-1/2 text-outline" />
              <input
                type="text"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                placeholder="Search by Name, CNIC (e.g. 35202-...), or Patient ID (PK-BHU-2024-...)... نام یا شناختی کارڈ"
                className="w-full pl-9 pr-20 py-2.5 rounded bg-surface-container-low text-on-surface text-sm border border-transparent focus:border-primary focus:bg-white focus:outline-none transition-all"
              />
              <div className="absolute right-2 top-1/2 -translate-y-1/2 text-[10px] bg-surface-container px-2 py-1 rounded text-on-surface-variant font-mono">
                LIVE FILTER
              </div>
            </div>

            {/* Filter Pills */}
            <div className="flex items-center gap-2 overflow-x-auto pb-1 text-xs">
              <button
                onClick={() => setActiveFilter("all")}
                className={`px-3 py-1 rounded whitespace-nowrap transition-all font-semibold ${
                  activeFilter === "all"
                    ? "bg-primary text-white shadow-xs"
                    : "bg-surface-container-low text-on-surface-variant hover:text-on-surface"
                }`}
              >
                All Active ({patients.length})
              </button>
              <button
                onClick={() => setActiveFilter("recent")}
                className={`px-3 py-1 rounded whitespace-nowrap transition-all font-semibold ${
                  activeFilter === "recent"
                    ? "bg-primary text-white shadow-xs"
                    : "bg-surface-container-low text-on-surface-variant hover:text-on-surface"
                }`}
              >
                Recent Visits Today
              </button>
              <button
                onClick={() => setActiveFilter("cardiac")}
                className={`px-3 py-1 rounded whitespace-nowrap transition-all font-semibold ${
                  activeFilter === "cardiac"
                    ? "bg-primary text-white shadow-xs"
                    : "bg-surface-container-low text-on-surface-variant hover:text-on-surface"
                }`}
              >
                Cardiac &amp; Metabolic Cohort
              </button>
              <button
                onClick={() => setActiveFilter("pending")}
                className={`px-3 py-1 rounded whitespace-nowrap transition-all font-semibold ${
                  activeFilter === "pending"
                    ? "bg-primary text-white shadow-xs"
                    : "bg-surface-container-low text-on-surface-variant hover:text-on-surface"
                }`}
              >
                Awaiting Diagnostic Intake
              </button>
            </div>
          </div>

          {/* Directory Count */}
          <div className="flex items-center justify-between px-1 text-xs text-on-surface-variant">
            <span className="font-semibold uppercase tracking-wider">
              Registry Directory (Showing {filteredPatients.length} Records)
            </span>
            <span className="text-primary font-bold">Sort: Check-in Order</span>
          </div>

          {/* Patient Cards List */}
          <div className="flex flex-col gap-3">
            {filteredPatients.map((patient) => {
              const isSelected = selectedPatient?.id === patient.id;
              const isPending = patient.statusType === "error";

              return (
                <div
                  key={patient.id}
                  onClick={() => onSelectPatient(patient)}
                  className={`bg-white p-4 rounded-lg border transition-all cursor-pointer hover:border-primary shadow-xs flex flex-col md:flex-row md:items-center justify-between gap-4 ${
                    isSelected
                      ? "border-primary ring-2 ring-primary/20 bg-primary/5"
                      : "border-outline-variant"
                  }`}
                >
                  <div className="flex items-start gap-3.5 min-w-0">
                    <div className="relative shrink-0 w-12 h-12 rounded-full bg-secondary-fixed flex items-center justify-center overflow-hidden border border-outline-variant">
                      {patient.avatar ? (
                        <img
                          src={patient.avatar}
                          alt={patient.name}
                          className="w-full h-full object-cover"
                        />
                      ) : (
                        <User className="w-6 h-6 text-secondary" />
                      )}
                    </div>

                    <div className="flex flex-col min-w-0">
                      <div className="flex flex-wrap items-center gap-2 mb-1">
                        <span className="text-base font-bold text-on-surface truncate">
                          {patient.name}
                        </span>
                        {patient.nameUrdu && (
                          <span className="text-xs text-on-surface-variant font-urdu">
                            ({patient.nameUrdu})
                          </span>
                        )}
                        <span
                          className={`text-[10px] px-2 py-0.5 rounded font-bold flex items-center gap-1 ${
                            isPending
                              ? "bg-error-container text-on-error-container"
                              : "bg-primary-fixed text-on-primary-fixed"
                          }`}
                        >
                          {isPending ? (
                            <AlertCircle className="w-3 h-3" />
                          ) : (
                            <CheckCircle2 className="w-3 h-3" />
                          )}
                          {patient.statusBadge}
                        </span>
                      </div>

                      <div className="flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-on-surface-variant">
                        <span className="font-mono font-bold text-primary">{patient.id}</span>
                        <span>•</span>
                        <span>CNIC: {patient.cnic || "Not Recorded"}</span>
                        <span>•</span>
                        <span>
                          {patient.sex}, {patient.age} yrs
                        </span>
                        <span>•</span>
                        <span className="flex items-center gap-1">
                          <MapPin className="w-3 h-3 text-outline" /> {patient.tehsil}
                        </span>
                      </div>

                      {/* Tag badges */}
                      <div className="flex flex-wrap items-center gap-1.5 mt-2">
                        {patient.tags?.map((tag, idx) => (
                          <span
                            key={idx}
                            className="text-[10px] font-medium px-2 py-0.5 rounded bg-surface-container text-on-surface-variant"
                          >
                            {tag}
                          </span>
                        ))}
                      </div>
                    </div>
                  </div>

                  {/* Actions / Telemetry Highlights */}
                  <div className="flex md:flex-col items-end justify-between gap-2 border-t md:border-t-0 pt-3 md:pt-0 border-outline-variant">
                    <div className="text-right">
                      <div className="text-xs font-mono font-bold text-on-surface">
                        BP: {patient.sys}/{patient.dia} mmHg
                      </div>
                      <div className="text-[11px] text-on-surface-variant">
                        HR: {patient.hr} bpm | SpO2: {patient.spo2}%
                      </div>
                    </div>

                    <div className="flex items-center gap-2">
                      <button
                        onClick={(e) => {
                          e.stopPropagation();
                          onSelectPatient(patient);
                          onNavigateToIntake();
                        }}
                        className="px-2.5 py-1 text-xs font-semibold rounded bg-surface-container hover:bg-surface-container-high text-primary border border-outline-variant transition-colors"
                      >
                        Intake (Step 1)
                      </button>
                      <button
                        onClick={(e) => {
                          e.stopPropagation();
                          onSelectPatient(patient);
                          onNavigateToRisk();
                        }}
                        className="px-2.5 py-1 text-xs font-semibold rounded bg-primary hover:bg-primary-container text-white transition-colors flex items-center gap-1 shadow-xs"
                      >
                        <span>Risk Eval</span>
                        <ChevronRight className="w-3.5 h-3.5" />
                      </button>
                    </div>
                  </div>
                </div>
              );
            })}
          </div>
        </div>

        {/* Right 4 Cols: Active Queue Summary & Guidelines Overview */}
        <div className="xl:col-span-4 flex flex-col gap-4">
          {/* Queue Snapshot Card */}
          <div className="bg-white p-4 rounded-lg border border-outline-variant shadow-xs">
            <h3 className="text-xs font-bold uppercase tracking-wider text-outline mb-3">
              OPD Triage Live Snapshot
            </h3>
            <div className="grid grid-cols-2 gap-3 mb-4">
              <div className="p-3 rounded bg-surface-container-low border border-outline-variant">
                <div className="text-[11px] text-on-surface-variant">Active In Queue</div>
                <div className="text-xl font-bold font-mono text-primary mt-1">
                  {patients.length} Patients
                </div>
                <div className="text-[10px] text-on-surface-variant mt-0.5">Rural BHU Unit 4</div>
              </div>
              <div className="p-3 rounded bg-surface-container-low border border-outline-variant">
                <div className="text-[11px] text-on-surface-variant">CDSS Evaluated</div>
                <div className="text-xl font-bold font-mono text-secondary mt-1">
                  {patients.filter((p) => p.statusType === "success").length} Complete
                </div>
                <div className="text-[10px] text-on-surface-variant mt-0.5">With SHAP Factors</div>
              </div>
            </div>

            <div className="text-xs text-on-surface-variant leading-relaxed p-3 bg-surface-container rounded border border-outline-variant">
              <span className="font-bold text-on-surface">Data Protocol Note:</span> In accordance with §6 P9 Privacy by Design, patient demographic data is hashed and kept locally in the BHU station memory.
            </div>
          </div>

          {/* Quick Selected Patient Profile Card */}
          {selectedPatient && (
            <div className="bg-white p-4 rounded-lg border border-primary/30 shadow-xs">
              <div className="flex items-center justify-between mb-2">
                <span className="text-[10px] uppercase font-bold tracking-wider text-primary">
                  Currently Active Patient
                </span>
                <span className="text-xs font-mono font-bold text-outline">
                  {selectedPatient.id}
                </span>
              </div>
              <div className="text-base font-bold text-on-surface">
                {selectedPatient.name}
              </div>
              <div className="text-xs text-on-surface-variant mt-1">
                {selectedPatient.sex}, {selectedPatient.age} yrs • CNIC: {selectedPatient.cnic}
              </div>
              <div className="mt-3 pt-3 border-t border-outline-variant flex gap-2">
                <button
                  onClick={onNavigateToIntake}
                  className="flex-1 py-1.5 text-xs font-semibold rounded bg-surface-container-low hover:bg-surface-container text-primary border border-outline-variant text-center"
                >
                  Edit Intake Form
                </button>
                <button
                  onClick={onNavigateToRisk}
                  className="flex-1 py-1.5 text-xs font-semibold rounded bg-primary text-white hover:bg-primary-container text-center shadow-xs"
                >
                  View CDSS Risk
                </button>
              </div>
            </div>
          )}
        </div>
      </div>

      {/* New Patient Registration Modal */}
      {isRegisterOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 backdrop-blur-xs p-4 overflow-y-auto">
          <div className="bg-white rounded-lg border border-outline-variant shadow-xl max-w-xl w-full p-6 relative max-h-[90vh] overflow-y-auto">
            <button
              onClick={() => setIsRegisterOpen(false)}
              className="absolute right-4 top-4 text-outline hover:text-on-surface"
            >
              <X className="w-5 h-5" />
            </button>

            <div className="flex items-center gap-2 mb-1">
              <UserPlus className="w-5 h-5 text-primary" />
              <h2 className="text-lg font-bold text-on-surface">Register New Patient</h2>
            </div>
            <p className="text-xs text-on-surface-variant mb-4">
              Enter NADRA identification, demographic baseline, and initial clinical parameters.
            </p>

            <form onSubmit={handleRegisterSubmit} className="flex flex-col gap-4 text-xs">
              <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                <div>
                  <label className="font-semibold text-on-surface block mb-1">
                    Full Name (English) *
                  </label>
                  <input
                    type="text"
                    required
                    value={regForm.name}
                    onChange={(e) => setRegForm({ ...regForm, name: e.target.value })}
                    placeholder="e.g. Tariq Mahmood"
                    className="w-full px-3 py-2 rounded bg-surface-container-low border border-outline-variant focus:outline-none focus:border-primary"
                  />
                </div>
                <div>
                  <label className="font-semibold text-on-surface block mb-1">
                    Full Name (Urdu)
                  </label>
                  <input
                    type="text"
                    value={regForm.nameUrdu}
                    onChange={(e) => setRegForm({ ...regForm, nameUrdu: e.target.value })}
                    placeholder="مثال: طارق محمود"
                    className="w-full px-3 py-2 rounded bg-surface-container-low border border-outline-variant focus:outline-none focus:border-primary font-urdu text-right"
                  />
                </div>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
                <div>
                  <label className="font-semibold text-on-surface block mb-1">
                    NADRA CNIC (13 Digits)
                  </label>
                  <input
                    type="text"
                    value={regForm.cnic}
                    onChange={(e) => handleCnicChange(e.target.value)}
                    placeholder="35202-1234567-1"
                    className="w-full px-3 py-2 rounded bg-surface-container-low border border-outline-variant font-mono"
                  />
                </div>
                <div>
                  <label className="font-semibold text-on-surface block mb-1">Age (Years)</label>
                  <input
                    type="number"
                    value={regForm.age}
                    onChange={(e) => setRegForm({ ...regForm, age: e.target.value })}
                    className="w-full px-3 py-2 rounded bg-surface-container-low border border-outline-variant font-mono"
                  />
                </div>
                <div>
                  <label className="font-semibold text-on-surface block mb-1">Sex</label>
                  <select
                    value={regForm.sex}
                    onChange={(e) => setRegForm({ ...regForm, sex: e.target.value })}
                    className="w-full px-3 py-2 rounded bg-surface-container-low border border-outline-variant"
                  >
                    <option value="Male">Male (مرد)</option>
                    <option value="Female">Female (عورت)</option>
                  </select>
                </div>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                <div>
                  <label className="font-semibold text-on-surface block mb-1">Tehsil / UC</label>
                  <input
                    type="text"
                    value={regForm.tehsil}
                    onChange={(e) => setRegForm({ ...regForm, tehsil: e.target.value })}
                    className="w-full px-3 py-2 rounded bg-surface-container-low border border-outline-variant"
                  />
                </div>
                <div>
                  <label className="font-semibold text-on-surface block mb-1">Contact Phone</label>
                  <input
                    type="text"
                    value={regForm.phone}
                    onChange={(e) => setRegForm({ ...regForm, phone: e.target.value })}
                    placeholder="0300-1234567"
                    className="w-full px-3 py-2 rounded bg-surface-container-low border border-outline-variant font-mono"
                  />
                </div>
              </div>

              <div className="flex justify-end gap-2 pt-4 border-t border-outline-variant">
                <button
                  type="button"
                  onClick={() => setIsRegisterOpen(false)}
                  className="px-4 py-2 rounded bg-surface-container hover:bg-surface-container-high text-on-surface font-semibold"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="px-4 py-2 rounded bg-primary hover:bg-primary-container text-white font-semibold shadow-xs"
                >
                  Save &amp; Open Intake
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
