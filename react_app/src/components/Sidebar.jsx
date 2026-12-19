import React from "react";
import {
  FolderOpen,
  ClipboardList,
  Activity,
  LayoutGrid,
  BarChart3,
  ShieldCheck,
  Database,
  AlertTriangle
} from "lucide-react";

export default function Sidebar({ activeView, setActiveView, offlineCount = 3, killSwitchActive = false }) {
  const navItems = [
    { id: "directory", label: "Simulation Directory", icon: FolderOpen },
    { id: "intake", label: "Patient Intake (Step 1)", icon: ClipboardList },
    { id: "risk_summary", label: "Risk & XAI (Step 2)", icon: Activity },
    { id: "all_diseases", label: "All Diseases (Step 3)", icon: LayoutGrid },
  ];

  const secondaryItems = [
    { id: "metrics", label: "Evaluation Metrics", icon: BarChart3 },
    { id: "governance", label: "Governance & Audit", icon: ShieldCheck },
    { id: "datasets", label: "Datasets & Models", icon: Database },
    { id: "usage_notice", label: "Usage Guide & Notice", icon: AlertTriangle },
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
              Governance, Evidence &amp; Safety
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
          {offlineCount} simulation records loaded · Privacy redaction &amp; SHA-256 audit enabled (§6 P9).
        </p>
      </div>
    </aside>
  );
}
