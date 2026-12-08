import React, { useState, useEffect } from "react";
import Header from "./components/Header";
import Sidebar from "./components/Sidebar";
import PatientDirectory from "./components/PatientDirectory";
import PatientIntake from "./components/PatientIntake";
import PrimaryRiskSummary from "./components/PrimaryRiskSummary";
import AllDiseasesOverview from "./components/AllDiseasesOverview";
import AboutModel from "./components/AboutModel";
import ClinicalGuidelines from "./components/ClinicalGuidelines";
import PatientCounselling from "./components/PatientCounselling";
import AuditHistory from "./components/AuditHistory";
import { INITIAL_PATIENTS, predictCDSS, exportFHIRBundle } from "./services/api";

export default function App() {
  const [activeView, setActiveView] = useState("directory");
  const [patients, setPatients] = useState(INITIAL_PATIENTS);
  const [selectedPatient, setSelectedPatient] = useState(INITIAL_PATIENTS[0]);
  const [prediction, setPrediction] = useState(null);
  const [lang, setLang] = useState("en");
  const [viewerRole, setViewerRole] = useState("clinician");
  const [killSwitchActive, setKillSwitchActive] = useState(false);
  const [isRegisterOpen, setIsRegisterOpen] = useState(false);

  // Re-evaluate automatically when selectedPatient, viewerRole, or killSwitchActive changes
  useEffect(() => {
    if (selectedPatient) {
      predictCDSS(selectedPatient, viewerRole, killSwitchActive).then((res) => {
        setPrediction(res);
      });
    }
  }, [selectedPatient, viewerRole, killSwitchActive]);

  const handleSelectPatient = (patient) => {
    setSelectedPatient(patient);
  };

  const handleUpdatePatient = (updated) => {
    setSelectedPatient(updated);
    setPatients((prev) => prev.map((p) => (p.id === updated.id ? updated : p)));
  };

  const handleRegisterPatient = (newPatient) => {
    setPatients((prev) => [newPatient, ...prev]);
    setSelectedPatient(newPatient);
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
      statusType: res?.safe_fallback_active ? "error" : "success"
    });

    setActiveView("risk_summary");
  };

  const handleExportFHIR = () => {
    if (selectedPatient && prediction) {
      exportFHIRBundle(selectedPatient, prediction);
    }
  };

  return (
    <div className={`min-h-screen bg-surface flex flex-col ${lang === "ur" ? "lang-ur" : ""}`}>
      <Header
        activeView={activeView}
        setActiveView={setActiveView}
        lang={lang}
        setLang={setLang}
        viewerRole={viewerRole}
        setViewerRole={setViewerRole}
        killSwitchActive={killSwitchActive}
        setKillSwitchActive={setKillSwitchActive}
        onOpenRegister={() => setIsRegisterOpen(true)}
      />

      <Sidebar
        activeView={activeView}
        setActiveView={setActiveView}
        offlineCount={patients.length}
        killSwitchActive={killSwitchActive}
      />

      <div className="pl-64 pt-24 cdss-main-shell">
        <main className="min-h-[calc(100vh-6rem)] bg-surface w-full p-6">
          <div className="max-w-[1440px] mx-auto w-full">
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

            {activeView === "about" && <AboutModel />}

            {activeView === "guidelines" && <ClinicalGuidelines />}

            {activeView === "counselling" && (
              <PatientCounselling patient={selectedPatient} prediction={prediction} />
            )}

            {activeView === "audit" && <AuditHistory />}
          </div>
        </main>
      </div>
    </div>
  );
}
