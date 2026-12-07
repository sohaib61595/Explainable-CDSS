import React from "react";
import {
  AlertTriangle,
  Activity,
  UserPlus,
  Stethoscope,
  ArrowRight,
  Power,
  ShieldAlert
} from "lucide-react";

export default function Header({
  activeView,
  setActiveView,
  lang,
  setLang,
  viewerRole,
  setViewerRole,
  killSwitchActive,
  setKillSwitchActive,
  onOpenRegister
}) {
  return (
    <header className="fixed top-0 left-0 right-0 z-50 bg-white border-b border-outline-variant shadow-xs no-print">
      {/* Regulatory Safety Disclaimer Ribbon (§9 Mandatory) */}
      <div className="bg-surface-container-high px-4 py-1 flex flex-wrap items-center justify-between border-b border-outline-variant text-xs">
        <div className="flex items-center gap-2">
          <AlertTriangle className="w-3.5 h-3.5 text-tertiary" />
          <span className="font-semibold uppercase tracking-wider text-tertiary">
            NOT A MEDICAL DEVICE — CLINICAL DECISION SUPPORT RESEARCH PROTOTYPE
          </span>
          <span className="text-outline-variant hidden sm:inline">|</span>
          <span className="uppercase tracking-wider text-on-surface-variant font-medium hidden sm:inline">
            RISK ESTIMATES &amp; EVIDENCE POINTERS ONLY · NO TREATMENT RECOMMENDATIONS (§9)
          </span>
        </div>
        <div className="flex items-center gap-3">
          <span className="text-on-surface-variant font-mono text-[11px]">
            CPU-ONLY · ZERO DATA LEAKAGE · TREESHAP + FORMAL RULES
          </span>
        </div>
      </div>

      {/* Main App Bar */}
      <div className="h-16 px-4 flex items-center justify-between gap-3">
        {/* Left: Brand Logo & Title */}
        <div className="flex items-center gap-4">
          <button
            onClick={() => setActiveView("directory")}
            className="flex items-center gap-3 text-left focus:outline-none"
          >
            <div className="w-9 h-9 bg-primary flex items-center justify-center rounded shadow-xs text-white">
              <Activity className="w-5 h-5" />
            </div>
            <div>
              <div className="text-base font-bold tracking-tight text-on-surface flex items-center gap-1.5">
                Interpretable-CDSS
                <span className="text-[11px] bg-primary-fixed text-on-primary-fixed px-1.5 py-0.5 rounded font-bold">
                  v2.5-RESEARCH
                </span>
              </div>
              <div className="text-[11px] text-on-surface-variant">
                Primary Care &amp; BHU Tree-Ensemble Decision Support
              </div>
            </div>
          </button>

          {/* Center: 3-Step Wizard Breadcrumbs */}
          <div className="hidden 2xl:flex items-center pl-4 border-l border-outline-variant">
            <div className="flex items-center gap-1.5 text-xs">
              <button
                onClick={() => setActiveView("intake")}
                className={`flex items-center gap-1.5 px-2.5 py-1.5 rounded border transition-all ${
                  activeView === "intake"
                    ? "bg-surface-container-high border-primary text-primary font-bold shadow-xs"
                    : "bg-surface-container-lowest border-outline-variant text-on-surface-variant hover:border-primary"
                }`}
              >
                <span className={`w-2 h-2 rounded-full ${activeView === "intake" ? "bg-primary" : "bg-outline"}`}></span>
                <span>Step 1: Intake</span>
              </button>

              <ArrowRight className="w-3.5 h-3.5 text-outline-variant" />

              <button
                onClick={() => setActiveView("risk_summary")}
                className={`flex items-center gap-1.5 px-2.5 py-1.5 rounded border transition-all ${
                  activeView === "risk_summary"
                    ? "bg-surface-container-high border-secondary text-secondary font-bold shadow-xs"
                    : "bg-surface-container-lowest border-outline-variant text-on-surface-variant hover:border-secondary"
                }`}
              >
                <span className={`w-2 h-2 rounded-full ${activeView === "risk_summary" ? "bg-secondary" : "bg-outline"}`}></span>
                <span>Step 2: Risk &amp; XAI</span>
              </button>

              <ArrowRight className="w-3.5 h-3.5 text-outline-variant" />

              <button
                onClick={() => setActiveView("all_diseases")}
                className={`flex items-center gap-1.5 px-2.5 py-1.5 rounded border transition-all ${
                  activeView === "all_diseases"
                    ? "bg-surface-container-high border-primary text-primary font-bold shadow-xs"
                    : "bg-surface-container-lowest border-outline-variant text-on-surface-variant hover:border-primary"
                }`}
              >
                <span className={`w-2 h-2 rounded-full ${activeView === "all_diseases" ? "bg-primary" : "bg-outline"}`}></span>
                <span>Step 3: Multi-Disease</span>
              </button>
            </div>
          </div>
        </div>

        {/* Right: Role Switcher (L7), Kill Switch (L8), Language, + New Patient */}
        <div className="flex items-center gap-2.5">
          {/* L7 Role-Specific Explanation Switcher */}
          <div className="hidden lg:flex items-center gap-1.5 bg-surface-container-low px-2 py-1 rounded border border-outline-variant text-xs">
            <Stethoscope className="w-3.5 h-3.5 text-primary" />
            <span className="text-on-surface-variant font-medium">View Role:</span>
            <select
              aria-label="Explanation View Role"
              value={viewerRole}
              onChange={(e) => setViewerRole(e.target.value)}
              className="bg-transparent text-primary font-bold focus:outline-none cursor-pointer"
            >
              <option value="clinician">Clinician (Full XAI)</option>
              <option value="nurse_chw">CHW / Nurse (Triage)</option>
              <option value="patient">Patient (Plain Freq.)</option>
            </select>
          </div>

          {/* L8 Clinical Safety Kill-Switch Toggle */}
          <button
            onClick={() => setKillSwitchActive(!killSwitchActive)}
            title="L8 Safety Kill-Switch: Suppresses ML Risk Scores and activates Safe Checklist Fallback"
            className={`flex items-center gap-1.5 px-2.5 py-1.5 rounded border text-xs font-bold transition-colors ${
              killSwitchActive
                ? "bg-rose-600 text-white border-rose-700 shadow-xs"
                : "bg-surface-container-low text-on-surface-variant border-outline-variant hover:border-rose-400 hover:text-rose-700"
            }`}
          >
            {killSwitchActive ? <ShieldAlert className="w-3.5 h-3.5" /> : <Power className="w-3.5 h-3.5" />}
            <span className="hidden xl:inline">
              {killSwitchActive ? "KILL-SWITCH ON" : "Kill-Switch"}
            </span>
          </button>

          {/* Bilingual Language Switcher */}
          <div className="flex items-center bg-surface-container-low p-0.5 rounded border border-outline-variant text-xs font-semibold">
            <button
              onClick={() => setLang("en")}
              className={`px-2 py-1 rounded transition-colors ${
                lang === "en"
                  ? "bg-white text-primary shadow-xs font-bold"
                  : "text-on-surface-variant hover:text-on-surface"
              }`}
            >
              EN
            </button>
            <button
              onClick={() => setLang("ur")}
              className={`px-2 py-1 rounded transition-colors font-urdu ${
                lang === "ur"
                  ? "bg-white text-primary shadow-xs font-bold"
                  : "text-on-surface-variant hover:text-on-surface"
              }`}
            >
              اردو
            </button>
          </div>

          {/* New Patient Registration Trigger */}
          <button
            onClick={onOpenRegister}
            className="flex items-center gap-1.5 bg-primary hover:bg-primary-container text-white px-3 py-1.5 rounded text-xs font-semibold transition-colors shadow-xs"
          >
            <UserPlus className="w-4 h-4" />
            <span className="hidden sm:inline">+ New Sim Case</span>
          </button>
        </div>
      </div>
    </header>
  );
}
