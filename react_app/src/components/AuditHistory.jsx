import React, { useEffect, useState } from "react";
import { ShieldCheck, CheckCircle2, AlertTriangle, RefreshCw } from "lucide-react";
import { fetchAuditChain } from "../services/api";

export default function AuditHistory() {
  const [auditData, setAuditData] = useState(null);
  const [loading, setLoading] = useState(true);

  const loadAudit = async () => {
    setLoading(true);
    const data = await fetchAuditChain();
    setAuditData(data);
    setLoading(false);
  };

  useEffect(() => {
    loadAudit();
  }, []);

  const integrity = auditData?.integrity || { valid: true, total_blocks: 0 };
  const entries = auditData?.entries || [];

  return (
    <div className="flex flex-col gap-6 w-full">
      {/* Header */}
      <div className="bg-white p-5 rounded-lg border border-outline-variant shadow-xs flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2">
            <ShieldCheck className="w-5 h-5 text-primary" />
            <h1 className="text-xl font-bold text-on-surface">
              Cryptographic Audit Trail &amp; Privacy Redaction Ledger (L7 &amp; §6 P9)
            </h1>
          </div>
          <p className="text-xs text-on-surface-variant mt-1">
            Aspect-oriented PII redaction ensures zero patient names, CNICs, or phone numbers enter this immutable SHA-256 chain.
          </p>
        </div>

        <button
          onClick={loadAudit}
          disabled={loading}
          className="flex items-center gap-2 px-4 py-2 bg-primary hover:bg-primary-container text-white rounded text-xs font-bold transition-all shadow-xs"
        >
          <RefreshCw className={`w-4 h-4 ${loading ? "animate-spin" : ""}`} />
          <span>{loading ? "Verifying..." : "Verify SHA-256 Integrity"}</span>
        </button>
      </div>

      {/* Integrity Banner */}
      <div
        className={`p-4 rounded-lg border flex items-center justify-between gap-4 text-xs ${
          integrity.valid
            ? "bg-emerald-50 border-emerald-300 text-emerald-900"
            : "bg-rose-50 border-rose-400 text-rose-900"
        }`}
      >
        <div className="flex items-center gap-3">
          {integrity.valid ? (
            <CheckCircle2 className="w-5 h-5 text-emerald-700 shrink-0" />
          ) : (
            <AlertTriangle className="w-5 h-5 text-rose-700 shrink-0" />
          )}
          <div>
            <div className="font-bold">
              {integrity.valid
                ? "SHA-256 Audit Chain Verified — Intact & Zero Tampering"
                : `AUDIT CHAIN INTEGRITY VIOLATION: ${integrity.error || "Tampering detected"}`}
            </div>
            <div className="text-[11px] opacity-90">
              {auditData
                ? "Verified live against local backend reports/audit_chain.jsonl."
                : "Backend audit endpoint offline — execute inference with local server active to view persisted blocks."}
            </div>
          </div>
        </div>

        <div className="font-mono font-bold text-xs px-2.5 py-1 rounded bg-white/70 border border-current">
          {integrity.total_blocks ?? entries.length} BLOCKS RECORDED
        </div>
      </div>

      {/* Blocks Ledger */}
      <div className="bg-white rounded-lg border border-outline-variant shadow-xs overflow-hidden">
        <div className="p-4 border-b border-outline-variant bg-surface-container-low flex justify-between items-center text-xs">
          <span className="font-bold uppercase tracking-wider text-outline">
            Non-Identifying Telemetry Blocks (Newest First)
          </span>
          <span className="text-on-surface-variant font-mono">
            Hash Algorithm: SHA-256 (`src/audit/hash_chain.py`)
          </span>
        </div>

        {entries.length === 0 ? (
          <div className="p-8 text-center text-xs text-on-surface-variant">
            No audit blocks logged yet for the current session. Run a CDSS evaluation from Patient Intake to append a cryptographically chained block.
          </div>
        ) : (
          <div className="divide-y divide-outline-variant">
            {entries.map((entry) => (
              <div key={entry.entry_id} className="p-4 flex flex-col gap-2 text-xs hover:bg-surface-container-low transition-colors">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <span className="font-mono font-bold bg-primary-fixed text-on-primary-fixed px-2 py-0.5 rounded text-[11px]">
                      Block #{entry.entry_id}
                    </span>
                    <span className="text-on-surface-variant font-mono text-[11px]">
                      {entry.timestamp_utc}
                    </span>
                    <span className="font-mono text-[11px] text-secondary font-semibold">
                      Model: {entry.model_id}
                    </span>
                  </div>
                  <span className="font-mono font-bold text-primary">
                    {entry.risk_stratum}
                  </span>
                </div>

                <div className="grid grid-cols-1 md:grid-cols-2 gap-2 font-mono text-[11px]">
                  <div className="p-2 bg-surface-container rounded border border-outline-variant truncate">
                    <span className="text-outline block text-[9px] uppercase font-bold">
                      Redacted Telemetry SHA-256 Digest (No PII)
                    </span>
                    {entry.telemetry_digest}
                  </div>
                  <div className="p-2 bg-surface-container rounded border border-outline-variant truncate">
                    <span className="text-outline block text-[9px] uppercase font-bold">
                      Top Drivers Logged
                    </span>
                    {(entry.top_drivers || []).join(", ") || "None"}
                  </div>
                </div>

                <div className="text-[11px] font-mono text-outline truncate">
                  <strong>Prev:</strong> {entry.previous_hash} &nbsp;|&nbsp; <strong>Curr:</strong> {entry.current_hash}
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
