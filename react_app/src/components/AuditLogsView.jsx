import React, { useEffect, useState } from "react";
import { Lock, CheckCircle2, AlertTriangle, Search } from "lucide-react";
import { fetchAuditChain } from "../services/api";

export default function AuditLogsView() {
  const [audit, setAudit] = useState(null);
  const [q, setQ] = useState("");

  useEffect(() => {
    fetchAuditChain().then(setAudit);
  }, []);

  const valid = Boolean(audit?.integrity?.valid);
  const rows = (audit?.entries || []).filter((e) => {
    if (!q.trim()) return true;
    return JSON.stringify(e).toLowerCase().includes(q.toLowerCase());
  });

  return (
    <div className="space-y-5 w-full">
      <div className="cdss-page-header">
        <div>
          <div className="flex items-center gap-2 text-navy font-bold text-lg">
            <Lock className="w-5 h-5" />
            <span>SHA-256 Hash-Chained Audit Logs</span>
          </div>
          <p className="text-xs text-on-surface-variant mt-1">
            Append-only evaluation log with direct PII redacted (name, CNIC, phone, email, MRN, passport, DOB, address) prior to hashing.
          </p>
        </div>
        <div
          className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full text-xs font-bold border ${
            valid
              ? "bg-[#DDF5EE] text-[#0E6254] border-emerald-200"
              : "bg-rose-50 text-rose-800 border-rose-200"
          }`}
        >
          {valid ? <CheckCircle2 className="w-4 h-4" /> : <AlertTriangle className="w-4 h-4" />}
          <span>
            Chain {valid ? "VALID" : "CHECK"} · {audit?.integrity?.total_blocks ?? 0} blocks
          </span>
        </div>
      </div>

      <div className="cdss-card p-5 space-y-4">
        <div className="relative max-w-sm">
          <Search className="w-4 h-4 text-outline absolute left-3 top-1/2 -translate-y-1/2" />
          <input
            type="text"
            value={q}
            onChange={(e) => setQ(e.target.value)}
            placeholder="Filter by model or hash…"
            className="cdss-input h-9 pl-9 text-xs"
          />
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-outline-variant text-on-surface-variant font-semibold">
                <th className="py-2.5 pr-4">Block</th>
                <th className="py-2.5 pr-4">Model / Event</th>
                <th className="py-2.5 pr-4">Timestamp (UTC)</th>
                <th className="py-2.5 pr-4">Prev Hash</th>
                <th className="py-2.5">Current SHA-256</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((e, i) => (
                <tr key={e.entry_id ?? i} className="border-b border-outline-variant/60 last:border-0">
                  <td className="py-2.5 pr-4 font-mono font-bold">#{e.entry_id ?? i}</td>
                  <td className="py-2.5 pr-4 font-medium">{e.model_id ?? "event"}</td>
                  <td className="py-2.5 pr-4 font-mono text-on-surface-variant">
                    {e.timestamp_utc ? String(e.timestamp_utc).replace("T", " ").slice(0, 19) : "—"}
                  </td>
                  <td className="py-2.5 pr-4 font-mono text-outline">
                    {String(e.prev_hash ?? "—").slice(0, 14)}…
                  </td>
                  <td className="py-2.5 font-mono text-navy">
                    {String(e.current_hash ?? "—").slice(0, 28)}…
                  </td>
                </tr>
              ))}
              {rows.length === 0 && (
                <tr>
                  <td colSpan={5} className="py-6 text-center text-outline">
                    No matching audit entries.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
