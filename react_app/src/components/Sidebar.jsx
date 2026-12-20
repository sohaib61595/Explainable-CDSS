import React from "react";
import {
  Users,
  UserPlus,
  ClipboardList,
  Activity,
  LayoutGrid,
  Database,
  BarChart3
} from "lucide-react";

export default function Sidebar({
  activeView,
  setActiveView,
  onAddNewPatient,
  offlineCount = 3,
  killSwitchActive = false
}) {
  const navItems = [
    { id: "directory", label: "All Patients Directory", icon: Users },
    { id: "intake", label: "Patient Intake (Step 1)", icon: ClipboardList },
    { id: "risk_summary", label: "Risk & XAI (Step 2)", icon: Activity },
    { id: "all_diseases", label: "All Diseases (Step 3)", icon: LayoutGrid },
  ];

  const secondaryItems = [
    { id: "model_care", label: "Model & Care Label", icon: Database },
    { id: "metrics_governance", label: "Metrics & Governance", icon: BarChart3 },
  ];

  return (
    <aside className="fixed left-0 top-24 bottom-0 w-64 bg-surface-container-lowest border-r border-outline-variant z-40 flex flex-col justify-between overflow-y-auto no-print">
      <div className="px-3 py-5">
        <div className="px-3 mb-2">
          <span className="text-[11px] uppercase tracking-wider text-outline font-bold">
            Clinical Workflow
          </span>
        </div>

        <nav className="flex flex-col gap-1">
          {/* Direct Add New Patient Action */}
          <button
            onClick={onAddNewPatient}
            className="flex items-center gap-3 px-3 py-2.5 mb-1 rounded-md text-sm text-left font-bold bg-primary text-white hover:opacity-90 transition-opacity shadow-sm"
          >
            <UserPlus className="w-4 h-4 shrink-0" />
            <span>Add New Patient</span>
          </button>

          {navItems.map((item) => {
            const Icon = item.icon;
            const isActive = activeView === item.id;
            return (
              <button
                key={item.id}
                onClick={() => setActiveView(item.id)}
                className={`flex items-center gap-3 px-3 py-2.5 rounded-md text-sm text-left transition-colors border-l-4 ${isActive
                    ? "bg-surface-container-high text-primary font-bold border-primary shadow-sm"
                    : "border-transparent text-on-surface-variant hover:bg-surface-container-low hover:text-on-surface font-medium"
                  }`}
              >
                <Icon className={`w-4 h-4 shrink-0 ${isActive ? "text-primary" : "text-outline"}`} />
                <span>{item.label}</span>
              </button>
            );
          })}

          <div className="my-3 border-t border-outline-variant"></div>

          <div className="px-3 mb-2">
            <span className="text-[10px] uppercase tracking-wider text-outline font-bold">
              Model &amp; Safety
            </span>
          </div>

          {secondaryItems.map((item) => {
            const Icon = item.icon;
            const isActive = activeView === item.id;
            return (
              <button
                key={item.id}
                onClick={() => setActiveView(item.id)}
                className={`flex items-center gap-3 px-3 py-2.5 rounded-md text-sm text-left transition-colors border-l-4 ${isActive
                    ? "bg-surface-container-high text-primary font-bold border-primary shadow-sm"
                    : "border-transparent text-on-surface-variant hover:bg-surface-container-low hover:text-on-surface font-medium"
                  }`}
              >
                <Icon className={`w-4 h-4 shrink-0 ${isActive ? "text-primary" : "text-outline"}`} />
                <span>{item.label}</span>
              </button>
            );
          })}
        </nav>
      </div>

      {/* Bottom Offline CPU & Safety Status */}
      <div className="p-4 bg-surface-container-low border-t border-outline-variant">
        <div className="flex items-center gap-2 mb-1.5">
          <span className="relative flex h-2.5 w-2.5">
            <span
              className={`animate-ping absolute inline-flex h-full w-full rounded-full opacity-75 ${killSwitchActive ? "bg-rose-600" : "bg-primary"
                }`}
            ></span>
            <span
              className={`relative inline-flex rounded-full h-2.5 w-2.5 ${killSwitchActive ? "bg-rose-600" : "bg-primary"
                }`}
            ></span>
          </span>
          <span className="text-xs font-bold text-on-surface">
            {killSwitchActive ? "Kill-Switch Fallback Active" : "Offline CPU Engine Ready"}
          </span>
        </div>
        <p className="text-[11px] text-on-surface-variant leading-relaxed">
          {offlineCount} patients loaded · Privacy redaction &amp; SHA-256 audit enabled (§6 P9).
        </p>
      </div>
    </aside>
  );
}
