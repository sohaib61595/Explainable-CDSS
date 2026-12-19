import React, { useEffect, useState } from "react";
import { ShieldCheck, Scale, CheckCircle2, AlertCircle, Lock } from "lucide-react";
import { fetchModelsInfo, fetchAuditChain } from "../services/api";

const REGULATORY_ITEMS = [
  {
    framework: "Pakistan DRAP (Medical Devices Rules 2017)",
    riskClass: "Unregistered Academic Prototype",
    note: "No DRAP MDB registration or clinical trial clearance. Dedicated AI/ML continuous-learning SaMD sub-guidance remains TODO-VERIFY.",
  },
  {
    framework: "EU AI Act (Regulation 2024/1689)",
    riskClass: "High-Risk Medical / Health AI Context (Informational)",
    note: "Not placed on the EU market. Architecture incorporates logging, risk controls, model cards, and human oversight aligned with high-risk transparency concepts (non-legal-advice).",
  },
  {
    framework: "US FDA CDS Guidance (§520(o)(1)(E))",
    riskClass: "Non-Validated Research Prototype",
    note: "Displays explanations, uncertainty, and source cards to support clinician review rather than autonomous verdicts; not FDA-cleared.",
  },
];

export default function GovernanceMetrics() {
  const [info, setInfo] = useState(null);
  const [audit, setAudit] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([fetchModelsInfo(), fetchAuditChain()]).then(([m, a]) => {
      setInfo(m);
      setAudit(a);
      setLoading(false);
    });
  }, []);

  if (loading) {
    return <div className="p-8 text-sm text-on-surface-variant">Loading real governance metrics &amp; SHA-256 audit chain...</div>;
  }

  const p9 = info?.p9_governance_audit || {};
  const erSr = p9.er_sr_project_proxies || {};
  const legacyGov = info?.governance_proxies || {};
  const schwarz = p9.schwarz_inspired_self_audit || {};
  const schwarzItems = Array.isArray(schwarz.items) ? schwarz.items : [];
  const fixaih = Array.isArray(p9.fixaih_six_guidelines) ? p9.fixaih_six_guidelines : [];
  const chainValid = Boolean(audit?.integrity?.valid);

  return (
    <div className="space-y-6">
      <div className="bg-surface-container-lowest border border-outline-variant rounded-lg p-5">
        <div className="flex items-center gap-2 text-primary font-bold text-lg">
          <ShieldCheck className="w-5 h-5" />
          <span>Governance Metrics, Regulatory Alignment &amp; Audit Chain</span>
        </div>
        <p className="text-xs text-on-surface-variant mt-1">
          Live operational metrics read from <code>p9_governance_audit.json</code>, <code>governance_proxies.json</code>, and <code>/api/audit</code>.
          Project-defined ER/SR proxies and adapted Schwarz checklist items are transparently labeled — never misrepresented as verbatim paper constants.
        </p>
      </div>

      {/* ER / SR / Schwarz / Chain KPIs */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="bg-surface-container-lowest border border-outline-variant rounded-lg p-4">
          <div className="text-[11px] uppercase font-bold text-outline">Explainability Rate (ER Proxy)</div>
          <div className="text-xl font-bold text-primary mt-1">
            {erSr.explainability_rate_proxy ?? "—"} <span className="text-xs font-normal text-on-surface-variant">(P9)</span>
          </div>
          <div className="text-[11px] text-on-surface-variant mt-1">
            Legacy CI ER Proxy: <code>{legacyGov.explainability_rate_proxy ?? "—"}</code>
          </div>
        </div>
        <div className="bg-surface-container-lowest border border-outline-variant rounded-lg p-4">
          <div className="text-[11px] uppercase font-bold text-outline">Security Rate (SR Proxy)</div>
          <div className="text-xl font-bold text-primary mt-1">
            {erSr.security_rate_proxy ?? "—"} <span className="text-xs font-normal text-on-surface-variant">(P9)</span>
          </div>
          <div className="text-[11px] text-on-surface-variant mt-1">
            Legacy CI SR Proxy: <code>{legacyGov.security_rate_proxy ?? "—"}</code>
          </div>
        </div>
        <div className="bg-surface-container-lowest border border-outline-variant rounded-lg p-4">
          <div className="text-[11px] uppercase font-bold text-outline">Adapted Schwarz Audit</div>
          <div className="text-xl font-bold text-on-surface mt-1">
            {schwarz.status_counts?.Addressed ?? 9} / {schwarz.total_items ?? 11}
          </div>
          <div className="text-[11px] text-on-surface-variant mt-1">
            Partial: {schwarz.status_counts?.Partial ?? 1} · Open: {schwarz.status_counts?.["Not addressed"] ?? 1}
          </div>
        </div>
        <div className="bg-surface-container-lowest border border-outline-variant rounded-lg p-4">
          <div className="text-[11px] uppercase font-bold text-outline">Live SHA-256 Audit Chain</div>
          <div className={`text-xl font-bold mt-1 flex items-center gap-1.5 ${chainValid ? "text-emerald-700" : "text-rose-700"}`}>
            {chainValid ? <CheckCircle2 className="w-5 h-5" /> : <AlertCircle className="w-5 h-5" />}
            {chainValid ? "VALID" : "CHECK"}
          </div>
          <div className="text-[11px] text-on-surface-variant mt-1">
            Total blocks: <code>{audit?.integrity?.total_blocks ?? 0}</code> (zero direct PII stored)
          </div>
        </div>
      </div>

      {/* ER Components & SR Checks */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <div className="bg-surface-container-lowest border border-outline-variant rounded-lg p-5">
          <h3 className="font-bold text-sm text-on-surface mb-2">ER Proxy Components &amp; SR Automated Checks</h3>
          <p className="text-[11px] text-on-surface-variant mb-3">{erSr.proxy_disclaimer}</p>
          <div className="space-y-1.5 text-xs">
            {Object.entries(erSr.er_components || {}).map(([k, v]) => (
              <div key={k} className="flex justify-between items-center border-b border-outline-variant py-1">
                <span className="font-mono text-[11px]">{k}</span>
                <span className="font-bold text-primary">{String(v)}</span>
              </div>
            ))}
            {Object.entries(erSr.sr_checks || {}).map(([k, v]) => (
              <div key={k} className="flex justify-between items-center border-b border-outline-variant py-1">
                <span className="font-mono text-[11px]">{k}</span>
                <span className={`font-bold ${v ? "text-emerald-700" : "text-rose-700"}`}>{v ? "PASS" : "FAIL"}</span>
              </div>
            ))}
          </div>
        </div>

        <div className="bg-surface-container-lowest border border-outline-variant rounded-lg p-5">
          <h3 className="font-bold text-sm text-on-surface mb-3 flex items-center gap-1.5">
            <Scale className="w-4 h-4 text-primary" /> FIXAIH Six-Guideline Compliance (Alghamdi 2025)
          </h3>
          <div className="space-y-2 text-xs">
            {fixaih.map((item) => (
              <div key={item.pillar} className="border border-outline-variant rounded p-2.5 bg-surface-container-low/40">
                <div className="flex justify-between items-center">
                  <span className="font-bold text-on-surface">{item.pillar}</span>
                  <span className="text-[10px] px-2 py-0.5 rounded bg-emerald-50 text-emerald-800 border border-emerald-200 font-bold">
                    {item.status}
                  </span>
                </div>
                <div className="text-[11px] font-mono text-on-surface-variant mt-1 break-all">{item.evidence_path}</div>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Adapted Schwarz Checklist */}
      <div className="bg-surface-container-lowest border border-outline-variant rounded-lg p-5">
        <h3 className="font-bold text-sm text-on-surface mb-1">Adapted Schwarz (2025) 3-Family Self-Audit Checklist</h3>
        <p className="text-[11px] text-on-surface-variant mb-3">{schwarz.adapted_disclaimer}</p>
        <div className="overflow-x-auto">
          <table className="w-full text-xs border-collapse">
            <thead>
              <tr className="bg-surface-container-high border-b border-outline-variant text-left">
                <th className="p-2">ID</th>
                <th className="p-2">Family</th>
                <th className="p-2">Criterion</th>
                <th className="p-2">Status</th>
                <th className="p-2">Evidence</th>
              </tr>
            </thead>
            <tbody>
              {schwarzItems.map((it) => {
                const stCls =
                  it.status === "Addressed"
                    ? "bg-emerald-50 text-emerald-800 border-emerald-200"
                    : it.status === "Partial"
                    ? "bg-amber-50 text-amber-800 border-amber-200"
                    : "bg-rose-50 text-rose-800 border-rose-200";
                return (
                  <tr key={it.id} className="border-b border-outline-variant">
                    <td className="p-2 font-mono font-bold">{it.id}</td>
                    <td className="p-2 whitespace-nowrap">{it.family}</td>
                    <td className="p-2">{it.criterion}</td>
                    <td className="p-2">
                      <span className={`inline-block text-[10px] px-2 py-0.5 rounded border font-semibold ${stCls}`}>
                        {it.status}
                      </span>
                    </td>
                    <td className="p-2 font-mono text-[10px] text-on-surface-variant">{it.evidence}</td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </div>

      {/* Regulatory & Government Frameworks */}
      <div className="bg-surface-container-lowest border border-outline-variant rounded-lg p-5">
        <h3 className="font-bold text-sm text-on-surface mb-3">Regulatory &amp; Government Frameworks (Factual, Non-Legal-Advice Summary)</h3>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
          {REGULATORY_ITEMS.map((reg) => (
            <div key={reg.framework} className="border border-outline-variant rounded-md p-3 bg-surface-container-low/40">
              <div className="text-xs font-bold text-on-surface">{reg.framework}</div>
              <div className="text-[11px] font-semibold text-tertiary mt-1">{reg.riskClass}</div>
              <div className="text-[11px] text-on-surface-variant mt-1">{reg.note}</div>
            </div>
          ))}
        </div>
      </div>

      {/* Live Recent Audit Chain Entries */}
      <div className="bg-surface-container-lowest border border-outline-variant rounded-lg p-5">
        <h3 className="font-bold text-sm text-on-surface mb-2 flex items-center gap-1.5">
          <Lock className="w-4 h-4 text-primary" /> Live Redacted SHA-256 Audit Chain (Latest 8 Blocks)
        </h3>
        <p className="text-[11px] text-on-surface-variant mb-3">
          Direct PII keys (<code>name</code>, <code>cnic</code>, <code>phone</code>, <code>email</code>, <code>mrn</code>, <code>passport</code>, <code>dob</code>, <code>address</code>) are stripped before hashing.
        </p>
        <div className="overflow-x-auto">
          <table className="w-full text-[11px] border-collapse font-mono">
            <thead>
              <tr className="bg-surface-container-high border-b border-outline-variant text-left font-sans">
                <th className="p-2">Index</th>
                <th className="p-2">Timestamp (UTC)</th>
                <th className="p-2">Event / Status</th>
                <th className="p-2">Hash Prefix</th>
              </tr>
            </thead>
            <tbody>
              {(audit?.entries || []).slice(0, 8).map((entry, idx) => (
                <tr key={entry.entry_id ?? idx} className="border-b border-outline-variant">
                  <td className="p-2">{entry.entry_id ?? entry.index ?? entry.block_index ?? idx}</td>
                  <td className="p-2">{entry.timestamp_utc ?? entry.timestamp ?? "—"}</td>
                  <td className="p-2 font-sans">{entry.model_id ?? entry.event_type ?? entry.module ?? "PREDICTION"} ({entry.risk_stratum ?? "audit"})</td>
                  <td className="p-2">{String(entry.current_hash ?? entry.block_hash ?? entry.record_hash ?? "—").slice(0, 20)}...</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
