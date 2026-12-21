import React from "react";
import {
  LayoutDashboard,
  Users,
  UserPlus,
  ClipboardList,
  Activity,
  LayoutGrid,
  Database,
  BarChart3,
  FileText,
  HeartPulse,
  Shield,
  Stethoscope,
  LogOut,
  Home,
} from "lucide-react";
import { CarePathLogo, CarePathShieldLogo, NetworkMeshBg } from "./CarePathBrand";

export default function Sidebar({
  mode = "clinician",
  activeView,
  setActiveView,
  onAddNewPatient,
  onSwitchMode,
  onSignOut,
  killSwitchActive = false,
}) {
  const isAdmin = mode === "admin";

  const clinicianMain = [
    { id: "dashboard", label: "Dashboard", icon: LayoutDashboard },
    { id: "directory", label: "All Patients Directory", icon: Users },
    { id: "intake", label: "Patient Intake (Step 1)", icon: ClipboardList },
    { id: "risk_summary", label: "Risk & XAI (Step 2)", icon: Activity },
    { id: "all_diseases", label: "All Diseases (Step 3)", icon: LayoutGrid },
  ];

  const clinicianSafety = [
    { id: "model_care", label: "Model & Care Label", icon: Database },
    { id: "metrics_governance", label: "Metrics & Governance", icon: BarChart3 },
  ];

  const adminNav = [
    { id: "admin_overview", label: "Overview", icon: Home },
    { id: "model_care", label: "AI Models & Care Label", icon: Database },
    { id: "metrics_governance", label: "Metrics & Audits", icon: BarChart3 },
    { id: "admin_audit", label: "Audit Logs", icon: FileText },
    { id: "admin_health", label: "System Health", icon: HeartPulse },
  ];

  const renderItem = (item) => {
    const Icon = item.icon;
    const isActive = activeView === item.id;
    return (
      <button
        key={item.id}
        onClick={() => setActiveView(item.id)}
        className={`w-full flex items-center gap-3 px-3.5 py-2.5 rounded-lg text-[13px] text-left transition-all ${
          isActive
            ? "bg-white/20 text-white font-semibold shadow-sm"
            : "text-white/80 hover:bg-white/10 hover:text-white font-medium"
        }`}
      >
        <Icon className={`w-4 h-4 shrink-0 ${isActive ? "text-white" : "text-white/75"}`} />
        <span className="truncate">{item.label}</span>
      </button>
    );
  };

  return (
    <aside
      className={`fixed left-0 top-0 bottom-0 w-64 z-50 flex flex-col justify-between overflow-hidden text-white no-print ${
        isAdmin ? "cp-navy-gradient" : "cp-teal-gradient"
      }`}
    >
      {/* Subtle geometric network watermark at bottom */}
      <NetworkMeshBg
        position="bottom"
        className="absolute bottom-0 left-0 w-full h-72 opacity-80"
      />

      {/* Top Brand + Navigation */}
      <div className="relative z-10 flex flex-col min-h-0 flex-1 overflow-y-auto px-4 pt-6 pb-4">
        {/* Brand Lockup */}
        <button
          onClick={() => setActiveView(isAdmin ? "admin_overview" : "dashboard")}
          className="flex flex-col items-center text-center mb-6 focus:outline-none group"
        >
          {isAdmin ? (
            <CarePathShieldLogo className="w-11 h-12 text-white mb-2 group-hover:scale-105 transition-transform" />
          ) : (
            <CarePathLogo className="w-14 h-11 text-white mb-2 group-hover:scale-105 transition-transform" />
          )}
          <span className="text-lg font-bold tracking-tight text-white leading-none">
            CarePath CDSS
          </span>
          <span className="text-[10px] uppercase tracking-widest text-white/60 font-semibold mt-1">
            {isAdmin ? "Admin Console" : "Clinical Workspace"}
          </span>
        </button>

        {/* Clinician Direct Add Patient Action */}
        {!isAdmin && (
          <button
            onClick={onAddNewPatient}
            className="w-full flex items-center justify-center gap-2 px-3 py-2.5 mb-4 rounded-lg text-[13px] font-bold bg-white text-primary hover:bg-white/90 transition-colors shadow-sm"
          >
            <UserPlus className="w-4 h-4 shrink-0" />
            <span>Add New Patient</span>
          </button>
        )}

        <nav className="flex flex-col gap-1">
          {isAdmin ? (
            adminNav.map(renderItem)
          ) : (
            <>
              {clinicianMain.map(renderItem)}
              <div className="my-3 border-t border-white/15" />
              <div className="px-3.5 mb-1">
                <span className="text-[10px] uppercase tracking-widest text-white/55 font-bold">
                  Model &amp; Safety
                </span>
              </div>
              {clinicianSafety.map(renderItem)}
            </>
          )}
        </nav>
      </div>

      {/* Bottom Status + Role Switch + Sign Out */}
      <div className="relative z-10 px-4 py-4 border-t border-white/15 space-y-2 bg-black/10">
        <div className="flex items-center gap-2 px-2 text-[11px] text-white/80">
          <span
            className={`w-2 h-2 rounded-full shrink-0 ${
              killSwitchActive ? "bg-rose-400 animate-pulse" : "bg-emerald-300"
            }`}
          />
          <span className="truncate font-medium">
            {killSwitchActive ? "Kill-Switch Fallback Active" : "Offline CPU Engine Ready"}
          </span>
        </div>

        <button
          onClick={onSwitchMode}
          className="w-full flex items-center gap-2.5 px-3 py-2 rounded-lg text-xs font-medium text-white/85 hover:bg-white/10 hover:text-white transition-colors"
        >
          {isAdmin ? (
            <>
              <Stethoscope className="w-4 h-4 shrink-0" />
              <span>Switch to Clinician</span>
            </>
          ) : (
            <>
              <Shield className="w-4 h-4 shrink-0" />
              <span>Admin Console</span>
            </>
          )}
        </button>

        <button
          onClick={onSignOut}
          className="w-full flex items-center gap-2.5 px-3 py-2 rounded-lg text-xs font-medium text-white/85 hover:bg-white/10 hover:text-white transition-colors"
        >
          <LogOut className="w-4 h-4 shrink-0" />
          <span>Sign Out</span>
        </button>
      </div>
    </aside>
  );
}
