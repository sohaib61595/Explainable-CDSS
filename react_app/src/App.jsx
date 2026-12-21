import React, { useState, useEffect } from "react";
import Header from "./components/Header";
import Sidebar from "./components/Sidebar";
import { ClinicianLogin, AdminLogin } from "./components/AuthPortals";
import ClinicianDashboard from "./components/ClinicianDashboard";
import AdminConsole from "./components/AdminConsole";
import AdminClinicians from "./components/AdminClinicians";
import AdminPatientsAnalytics from "./components/AdminPatientsAnalytics";
import AuditLogsView from "./components/AuditLogsView";
import SystemHealthView from "./components/SystemHealthView";
import PatientDirectory from "./components/PatientDirectory";
import PatientIntake from "./components/PatientIntake";
import PrimaryRiskSummary from "./components/PrimaryRiskSummary";
import AllDiseasesOverview from "./components/AllDiseasesOverview";
import EvaluationMetrics from "./components/EvaluationMetrics";
import DatasetsAndModels from "./components/DatasetsAndModels";
import {
  INITIAL_PATIENTS,
  fetchPatients,
  savePatient,
  predictCDSS,
  exportFHIRBundle,
} from "./services/api";

const SESSION_KEY = "carepath_cdss_session_v1";

function loadSavedSession() {
  try {
    const raw = window.localStorage.getItem(SESSION_KEY);
    if (!raw) return null;
    const parsed = JSON.parse(raw);
    if (parsed && (parsed.mode === "clinician" || parsed.mode === "admin")) {
      return parsed;
    }
  } catch {
    // Ignore storage errors in restricted contexts
  }
  return null;
}

export default function App() {
  const [session, setSession] = useState(() => loadSavedSession());
  const [authScreen, setAuthScreen] = useState("clinician_login"); // "clinician_login" | "admin_login"
  const [activeView, setActiveView] = useState(() =>
    loadSavedSession()?.mode === "admin" ? "admin_overview" : "dashboard"
  );
  const [patients, setPatients] = useState(INITIAL_PATIENTS);
  const [selectedPatient, setSelectedPatient] = useState(INITIAL_PATIENTS[0]);
  const [prediction, setPrediction] = useState(null);
  const [lang, setLang] = useState("en");
  const [viewerRole, setViewerRole] = useState("clinician");
  const [killSwitchActive, setKillSwitchActive] = useState(false);
  const [isRegisterOpen, setIsRegisterOpen] = useState(false);
  const [headerSearch, setHeaderSearch] = useState("");

  const refreshPatients = async () => {
    const list = await fetchPatients();
    setPatients(list);
    setSelectedPatient((cur) => {
      if (!list.length) return null;
      const found = cur && list.find((p) => p.id === cur.id);
      return found || list[0];
    });
  };

  useEffect(() => {
    refreshPatients();
  }, []);

  useEffect(() => {
    if (selectedPatient) {
      predictCDSS(selectedPatient, viewerRole, killSwitchActive).then((res) => {
        setPrediction(res);
      });
    }
  }, [selectedPatient, viewerRole, killSwitchActive]);

  const handleSignIn = (userObj) => {
    setSession(userObj);
    if (userObj.remember) {
      try {
        window.localStorage.setItem(SESSION_KEY, JSON.stringify(userObj));
      } catch {
        // Ignore storage errors
      }
    }
    setActiveView(userObj.mode === "admin" ? "admin_overview" : "dashboard");
  };

  const handleSignOut = () => {
    const nextAuth = session?.mode === "admin" ? "admin_login" : "clinician_login";
    setSession(null);
    try {
      window.localStorage.removeItem(SESSION_KEY);
    } catch {
      // Ignore storage errors
    }
    setAuthScreen(nextAuth);
  };

  const handleSwitchMode = () => {
    if (!session) return;
    if (session.mode === "clinician") {
      setAuthScreen("admin_login");
      setSession(null);
      try {
        window.localStorage.removeItem(SESSION_KEY);
      } catch {
        // Ignore
      }
    } else {
      const next = {
        ...session,
        mode: "clinician",
        name: !session.name || session.name.toLowerCase() === "admin" ? "Dr. Clinician" : session.name,
      };
      setSession(next);
      setActiveView("dashboard");
      try {
        window.localStorage.setItem(SESSION_KEY, JSON.stringify(next));
      } catch {
        // Ignore
      }
    }
  };

  const handleSelectPatient = (patient) => {
    setSelectedPatient(patient);
  };

  const handleUpdatePatient = (updated) => {
    setSelectedPatient(updated);
    setPatients((prev) => prev.map((p) => (p.id === updated.id ? updated : p)));
    savePatient(updated);
  };

  const handleAddNewPatient = () => {
    setActiveView("directory");
    setIsRegisterOpen(true);
  };

  const handleRegisterPatient = (newPatient) => {
    setPatients((prev) => [newPatient, ...prev]);
    setSelectedPatient(newPatient);
    savePatient(newPatient);
    setActiveView("intake");
  };

  const handleRunCDSS = async () => {
    if (!selectedPatient) return;
    const res = await predictCDSS(selectedPatient, viewerRole, killSwitchActive);
    setPrediction(res);

    handleUpdatePatient({
      ...selectedPatient,
      statusBadge: res?.safe_fallback_active
        ? "Safe Fallback Active"
        : "CDSS Evaluation Completed",
      statusType: res?.safe_fallback_active ? "error" : "success",
    });

    setActiveView("risk_summary");
  };

  const handleExportFHIR = () => {
    if (selectedPatient && prediction) {
      exportFHIRBundle(selectedPatient, prediction);
    }
  };

  const handleSearchSubmit = (q) => {
    if (!q.trim()) return;
    const match = patients.find(
      (p) =>
        p.name.toLowerCase().includes(q.toLowerCase()) ||
        p.id.toLowerCase().includes(q.toLowerCase())
    );
    if (match) {
      setSelectedPatient(match);
    }
    setActiveView("directory");
  };

  // Unauthenticated Portals (Clinician Teal vs Admin Navy)
  if (!session) {
    if (authScreen === "admin_login") {
      return (
        <AdminLogin
          onSignIn={handleSignIn}
          onSwitchToClinician={() => setAuthScreen("clinician_login")}
        />
      );
    }
    return (
      <ClinicianLogin
        onSignIn={handleSignIn}
        onSwitchToAdmin={() => setAuthScreen("admin_login")}
      />
    );
  }

  const mode = session.mode;

  return (
    <div className={`min-h-screen bg-surface flex flex-col ${lang === "ur" ? "lang-ur" : ""}`}>
      <Sidebar
        mode={mode}
        activeView={activeView}
        setActiveView={setActiveView}
        onAddNewPatient={handleAddNewPatient}
        onSwitchMode={handleSwitchMode}
        onSignOut={handleSignOut}
        killSwitchActive={killSwitchActive}
      />

      <Header
        mode={mode}
        sessionUser={session}
        searchQuery={headerSearch}
        onSearchChange={setHeaderSearch}
        onSearchSubmit={handleSearchSubmit}
        lang={lang}
        setLang={setLang}
        viewerRole={viewerRole}
        setViewerRole={setViewerRole}
        killSwitchActive={killSwitchActive}
        setKillSwitchActive={setKillSwitchActive}
        offlineCount={patients.length}
        onOpenAuditLogs={() => setActiveView("admin_audit")}
      />

      <div className="pl-64 pt-[92px] cdss-main-shell">
        <main className="min-h-[calc(100vh-92px)] bg-surface w-full p-6">
          <div className="max-w-[1440px] mx-auto w-full">
            {activeView === "dashboard" && (
              <ClinicianDashboard
                patients={patients}
                selectedPatient={selectedPatient}
                prediction={prediction}
                onSelectPatient={handleSelectPatient}
                onAddNewPatient={handleAddNewPatient}
                onNavigateToIntake={() => setActiveView("intake")}
                onNavigateToRisk={() => setActiveView("risk_summary")}
                onNavigateToAllDiseases={() => setActiveView("all_diseases")}
                onExportFHIR={handleExportFHIR}
              />
            )}

            {activeView === "directory" && (
              <PatientDirectory
                patients={patients}
                selectedPatient={selectedPatient}
                onSelectPatient={handleSelectPatient}
                onRegisterPatient={handleRegisterPatient}
                onNavigateToIntake={() => setActiveView("intake")}
                onNavigateToRisk={() => setActiveView("risk_summary")}
                isRegisterOpen={isRegisterOpen}
                setIsRegisterOpen={setIsRegisterOpen}
              />
            )}

            {activeView === "intake" && (
              <PatientIntake
                patient={selectedPatient}
                onUpdatePatient={handleUpdatePatient}
                onRunCDSS={handleRunCDSS}
                onSelectPreset={(preset) => setSelectedPatient(preset)}
                onBackToDirectory={() => setActiveView("directory")}
              />
            )}

            {activeView === "risk_summary" && (
              <PrimaryRiskSummary
                patient={selectedPatient}
                prediction={prediction}
                viewerRole={viewerRole}
                onNavigateToAllDiseases={() => setActiveView("all_diseases")}
                onBackToIntake={() => setActiveView("intake")}
                onExportFHIR={handleExportFHIR}
              />
            )}

            {activeView === "all_diseases" && (
              <AllDiseasesOverview
                patient={selectedPatient}
                prediction={prediction}
                onBackToRisk={() => setActiveView("risk_summary")}
                onExportFHIR={handleExportFHIR}
              />
            )}

            {activeView === "admin_overview" && (
              <AdminConsole patientsCount={patients.length} onNavigate={setActiveView} />
            )}

            {mode === "admin" && activeView === "admin_clinicians" && <AdminClinicians />}

            {mode === "admin" && activeView === "admin_patients" && (
              <AdminPatientsAnalytics
                patients={patients}
                onPatientsChanged={refreshPatients}
              />
            )}

            {activeView === "admin_audit" && <AuditLogsView />}

            {activeView === "admin_health" && <SystemHealthView />}

            {mode === "admin" && activeView === "model_care" && <DatasetsAndModels />}

            {mode === "admin" && activeView === "metrics_governance" && <EvaluationMetrics />}
          </div>
        </main>
      </div>
    </div>
  );
}
