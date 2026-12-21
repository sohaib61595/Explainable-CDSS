import React, { useState } from "react";
import {
  AlertTriangle,
  Search,
  Bell,
  UserRound,
  Power,
  ShieldAlert,
  Stethoscope,
  CheckCircle2,
} from "lucide-react";

export default function Header({
  mode = "clinician",
  sessionUser,
  searchQuery = "",
  onSearchChange,
  onSearchSubmit,
  lang,
  setLang,
  viewerRole,
  setViewerRole,
  killSwitchActive,
  setKillSwitchActive,
  offlineCount = 0,
  onOpenAuditLogs,
}) {
  const [bellOpen, setBellOpen] = useState(false);
  const isAdmin = mode === "admin";
  const displayName = sessionUser?.name || (isAdmin ? "Admin" : "Dr. Clinician");

  const handleKeyDown = (e) => {
    if (e.key === "Enter" && onSearchSubmit) {
      onSearchSubmit(searchQuery);
    }
  };

  return (
    <header className="fixed top-0 left-64 right-0 z-40 bg-white border-b border-outline-variant shadow-xs no-print">
      {/* Compact Mandatory §9 Safety Strip */}
      <div className="h-7 px-6 bg-[#FBF6EC] border-b border-amber-200/70 flex items-center justify-between gap-4 text-[11px] overflow-hidden">
        <div className="flex items-center gap-1.5 min-w-0 truncate">
          <AlertTriangle className="w-3.5 h-3.5 text-tertiary shrink-0" />
          <span className="font-semibold text-tertiary uppercase tracking-wide shrink-0">
            Not a medical device — research prototype (§9)
          </span>
          <span className="text-amber-300 hidden md:inline">•</span>
          <span className="text-on-surface-variant truncate hidden md:inline">
            Risk estimates &amp; evidence pointers only; no automated diagnosis or prescriptions.
          </span>
        </div>
        <span className="hidden xl:inline font-mono text-[10px] text-on-surface-variant shrink-0">
          CPU-ONLY · TREESHAP + FORMAL RULES
        </span>
      </div>

      {/* Main Clean App Bar */}
      <div className="h-16 px-6 flex items-center justify-between gap-4">
        {/* Left: Admin Title OR Search Input */}
        <div className="flex items-center gap-3 min-w-0 flex-1 max-w-xl">
          {isAdmin ? (
            <>
              <h1 className="text-xl font-bold text-on-surface tracking-tight whitespace-nowrap">
                Admin Console
              </h1>
              <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-emerald-50 border border-emerald-200 text-emerald-800 text-[11px] font-semibold whitespace-nowrap">
                <span className="w-2 h-2 rounded-full bg-emerald-500" />
                Offline Engine Ready
              </span>
            </>
          ) : (
            <div className="relative w-full max-w-sm">
              <Search className="w-4 h-4 text-outline absolute left-3 top-1/2 -translate-y-1/2" />
              <input
                type="text"
                value={searchQuery}
                onChange={(e) => onSearchChange?.(e.target.value)}
                onKeyDown={handleKeyDown}
                placeholder="Search patient ID or name..."
                className="w-full h-9 pl-9 pr-3 rounded-lg bg-surface-container-low border border-outline-variant text-xs text-on-surface placeholder:text-outline focus:outline-none focus:ring-2 focus:ring-primary/20 focus:border-primary focus:bg-white transition-colors"
              />
            </div>
          )}
        </div>

        {/* Right: Context Pills & Controls */}
        <div className="flex items-center gap-2.5 shrink-0">
          {!isAdmin && (
            <span className="hidden lg:inline-flex items-center h-8 px-3 rounded-full bg-primary-fixed text-primary text-[11px] font-semibold whitespace-nowrap">
              Primary Care Unit · {offlineCount} in queue
            </span>
          )}

          {!isAdmin && (
            <div className="hidden xl:flex items-center gap-1.5 h-8 bg-surface-container-low px-2.5 rounded-lg border border-outline-variant text-xs">
              <Stethoscope className="w-3.5 h-3.5 text-primary shrink-0" />
              <select
                aria-label="Explanation View Role"
                value={viewerRole}
                onChange={(e) => setViewerRole(e.target.value)}
                className="bg-transparent text-on-surface font-semibold focus:outline-none cursor-pointer text-xs"
              >
                <option value="clinician">Clinician (Full XAI)</option>
                <option value="nurse_chw">CHW / Nurse</option>
                <option value="patient">Patient View</option>
              </select>
            </div>
          )}

          <button
            onClick={() => setKillSwitchActive(!killSwitchActive)}
            title="L8 Safety Kill-Switch: Suppresses ML Risk Scores"
            className={`inline-flex items-center gap-1.5 h-8 px-2.5 rounded-lg border text-xs font-semibold transition-colors ${
              killSwitchActive
                ? "bg-rose-600 text-white border-rose-700"
                : "bg-white text-on-surface-variant border-outline-variant hover:border-rose-400 hover:text-rose-700"
            }`}
          >
            {killSwitchActive ? (
              <ShieldAlert className="w-3.5 h-3.5 shrink-0" />
            ) : (
              <Power className="w-3.5 h-3.5 shrink-0" />
            )}
            <span className="hidden 2xl:inline">
              {killSwitchActive ? "KILL-SWITCH ON" : "Kill-Switch"}
            </span>
          </button>

          <div className="inline-flex items-center h-8 bg-surface-container-low p-0.5 rounded-lg border border-outline-variant text-xs font-semibold">
            <button
              onClick={() => setLang("en")}
              className={`h-full px-2 rounded-md transition-colors ${
                lang === "en" ? "bg-white text-primary shadow-xs font-bold" : "text-on-surface-variant"
              }`}
            >
              EN
            </button>
            <button
              onClick={() => setLang("ur")}
              className={`h-full px-2 rounded-md transition-colors font-urdu ${
                lang === "ur" ? "bg-white text-primary shadow-xs font-bold" : "text-on-surface-variant"
              }`}
            >
              اردو
            </button>
          </div>

          <div className="relative">
            <button
              type="button"
              onClick={() => setBellOpen((v) => !v)}
              aria-label="System status alerts"
              title="View live safety & system alerts"
              className="relative w-8 h-8 rounded-lg border border-outline-variant bg-white flex items-center justify-center text-on-surface-variant hover:bg-surface-container-low"
            >
              <Bell className="w-4 h-4" />
              {killSwitchActive && (
                <span className="w-2 h-2 rounded-full bg-rose-500 absolute top-1.5 right-1.5" />
              )}
            </button>
            {bellOpen && (
              <div className="absolute right-0 mt-2 w-72 bg-white rounded-xl border border-outline-variant shadow-lg p-3.5 z-50 text-xs space-y-2.5">
                <div className="font-bold text-on-surface flex items-center justify-between">
                  <span>System Alerts</span>
                  <button
                    type="button"
                    onClick={() => setBellOpen(false)}
                    className="text-[11px] text-outline hover:text-on-surface"
                  >
                    Close
                  </button>
                </div>
                <div className={`p-2.5 rounded-lg border flex items-start gap-2 ${
                  killSwitchActive ? "bg-rose-50 border-rose-200 text-rose-900" : "bg-[#DDF5EE] border-emerald-200 text-[#0E6254]"
                }`}>
                  {killSwitchActive ? (
                    <ShieldAlert className="w-4 h-4 shrink-0 mt-0.5" />
                  ) : (
                    <CheckCircle2 className="w-4 h-4 shrink-0 mt-0.5" />
                  )}
                  <div>
                    <div className="font-bold">
                      {killSwitchActive ? "Kill-Switch Active" : "All 4 Models Ready"}
                    </div>
                    <div className="text-[11px] opacity-90">
                      {killSwitchActive
                        ? "ML scores suppressed; rely on bedside vitals."
                        : `Offline CPU engine online · ${offlineCount} patient records.`}
                    </div>
                  </div>
                </div>
                {isAdmin && onOpenAuditLogs && (
                  <button
                    type="button"
                    onClick={() => {
                      setBellOpen(false);
                      onOpenAuditLogs();
                    }}
                    className="w-full cdss-btn-navy h-8 text-[11px]"
                  >
                    Open SHA-256 Audit Logs
                  </button>
                )}
              </div>
            )}
          </div>

          <div className="inline-flex items-center gap-2 h-8 px-3 rounded-lg border border-outline-variant bg-white text-xs font-semibold text-on-surface">
            <UserRound className={`w-3.5 h-3.5 ${isAdmin ? "text-navy" : "text-primary"}`} />
            <span className="max-w-[130px] truncate">
              {isAdmin ? `Admin: ${displayName}` : displayName}
            </span>
          </div>
        </div>
      </div>
    </header>
  );
}
