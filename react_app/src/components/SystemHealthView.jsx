import React, { useEffect, useState } from "react";
import { HeartPulse, CheckCircle2, Cpu, HardDrive, Server } from "lucide-react";
import { fetchModelsInfo, getApiBase } from "../services/api";

export default function SystemHealthView() {
  const [health, setHealth] = useState(null);
  const [info, setInfo] = useState(null);

  useEffect(() => {
    fetch(`${getApiBase()}/api/health`)
      .then((r) => (r.ok ? r.json() : null))
      .then(setHealth)
      .catch(() => setHealth(null));
    fetchModelsInfo().then(setInfo);
  }, []);

  const hw = info?.p12_hardware_profile || {};
  const loaded = health?.models_loaded || [];

  return (
    <div className="space-y-5 w-full">
      <div className="cdss-page-header">
        <div>
          <div className="flex items-center gap-2 text-navy font-bold text-lg">
            <HeartPulse className="w-5 h-5" />
            <span>System Health &amp; Offline CPU Runtime</span>
          </div>
          <p className="text-xs text-on-surface-variant mt-1">
            Live diagnostics from <code>/api/health</code> and <code>p12_hardware_profile</code>. Works fully offline on 64-bit Windows/Linux CPU.
          </p>
        </div>
        <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-[#DDF5EE] text-[#0E6254] text-xs font-bold border border-emerald-200">
          <CheckCircle2 className="w-4 h-4" /> {health?.status === "healthy" ? "Healthy" : "Checking…"}
        </span>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="cdss-card p-5">
          <Cpu className="w-5 h-5 text-navy mb-2" />
          <div className="text-[11px] uppercase font-bold text-outline">Compute Mode</div>
          <div className="text-base font-bold mt-1">{health?.cpu_only === false ? "GPU" : "CPU-Only (Zero GPU)"}</div>
        </div>
        <div className="cdss-card p-5">
          <Server className="w-5 h-5 text-navy mb-2" />
          <div className="text-[11px] uppercase font-bold text-outline">Logical CPUs / RAM</div>
          <div className="text-base font-bold mt-1 font-mono">
            {hw.logical_cpu_count ?? "—"} CPUs · {hw.total_system_ram_gb ?? "—"} GB
          </div>
        </div>
        <div className="cdss-card p-5">
          <HardDrive className="w-5 h-5 text-navy mb-2" />
          <div className="text-[11px] uppercase font-bold text-outline">Python / Idle RSS</div>
          <div className="text-base font-bold mt-1 font-mono">
            {hw.python_version ?? "3.13"} · {hw.process_rss_mb ?? "—"} MB
          </div>
        </div>
        <div className="cdss-card p-5">
          <HeartPulse className="w-5 h-5 text-navy mb-2" />
          <div className="text-[11px] uppercase font-bold text-outline">API Service</div>
          <div className="text-base font-bold mt-1 font-mono">{health?.version ?? "2.5-RESEARCH"}</div>
        </div>
      </div>

      <div className="cdss-card p-6">
        <h3 className="text-sm font-bold text-on-surface mb-4">Loaded Inference Pipelines</h3>
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
          {loaded.map((m) => (
            <div
              key={m}
              className="flex items-center justify-between px-4 py-3 rounded-xl bg-surface-container-low border border-outline-variant text-xs"
            >
              <span className="font-mono font-semibold text-on-surface">
                {m}{m === "triage_acuity" ? " [SYNTHETIC]" : ""}
              </span>
              <span className="px-2.5 py-0.5 rounded-full bg-[#DDF5EE] text-[#0E6254] text-[10px] font-bold">
                Loaded
              </span>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
