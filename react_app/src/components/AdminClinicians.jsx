import React, { useEffect, useState } from "react";
import { UserPlus, Trash2, Eye, EyeOff, Users, CheckCircle2, AlertCircle } from "lucide-react";
import { addClinician, fetchClinicians, removeClinician } from "../services/api";

export default function AdminClinicians() {
  const [clinicians, setClinicians] = useState([]);
  const [loading, setLoading] = useState(true);
  const [id, setId] = useState("");
  const [name, setName] = useState("");
  const [unit, setUnit] = useState("Primary Care Unit");
  const [password, setPassword] = useState("");
  const [showPw, setShowPw] = useState(false);
  const [msg, setMsg] = useState(null);
  const [confirmId, setConfirmId] = useState(null);

  const load = async () => {
    setLoading(true);
    try {
      const list = await fetchClinicians();
      setClinicians(list);
    } catch (err) {
      setMsg({ type: "error", text: err.message });
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const handleAdd = async (e) => {
    e.preventDefault();
    setMsg(null);
    try {
      const created = await addClinician({ id, name, unit, password });
      setClinicians((prev) => [...prev, created]);
      setId("");
      setName("");
      setPassword("");
      setMsg({ type: "ok", text: `Added clinician '${created.id}' (password stored as salted scrypt hash).` });
    } catch (err) {
      setMsg({ type: "error", text: err.message });
    }
  };

  const handleRemove = async (cid) => {
    setMsg(null);
    try {
      await removeClinician(cid);
      setClinicians((prev) => prev.filter((c) => c.id !== cid));
      setConfirmId(null);
      setMsg({ type: "ok", text: `Removed clinician '${cid}'. They can no longer sign in.` });
    } catch (err) {
      setMsg({ type: "error", text: err.message });
    }
  };

  return (
    <div className="space-y-5 w-full">
      <div className="cdss-page-header">
        <div>
          <div className="flex items-center gap-2 text-navy font-bold text-lg">
            <Users className="w-5 h-5" />
            <span>Clinician Account Management</span>
          </div>
          <p className="text-xs text-on-surface-variant mt-1">
            Add or remove local clinician IDs and passwords. Passwords are stored locally using salted <code>scrypt</code> hashes (never plaintext) in <code>data/interim/clinicians_store.json</code>.
          </p>
        </div>
        <span className="px-3 py-1 rounded-full bg-surface-container-low border border-outline-variant text-xs font-bold text-navy font-mono">
          {clinicians.length} Active Accounts
        </span>
      </div>

      {msg && (
        <div
          className={`rounded-xl border px-4 py-3 text-xs flex items-center gap-2 font-medium ${
            msg.type === "ok"
              ? "bg-[#DDF5EE] border-emerald-200 text-[#0E6254]"
              : "bg-rose-50 border-rose-200 text-rose-800"
          }`}
        >
          {msg.type === "ok" ? <CheckCircle2 className="w-4 h-4 shrink-0" /> : <AlertCircle className="w-4 h-4 shrink-0" />}
          <span>{msg.text}</span>
        </div>
      )}

      {/* Add Clinician Form */}
      <form onSubmit={handleAdd} className="cdss-card p-6">
        <h2 className="text-sm font-bold text-on-surface mb-4 flex items-center gap-2">
          <UserPlus className="w-4 h-4 text-navy" /> Add New Clinician
        </h2>
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
          <div>
            <label className="block text-xs font-semibold text-on-surface mb-1">
              Clinician ID / Email *
            </label>
            <input
              type="text"
              required
              value={id}
              onChange={(e) => setId(e.target.value)}
              placeholder="dr.raza@carepath.local"
              className="cdss-input h-10 text-xs"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-on-surface mb-1">
              Full Name *
            </label>
            <input
              type="text"
              required
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="Dr. H. Raza"
              className="cdss-input h-10 text-xs"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-on-surface mb-1">
              Unit / BHU
            </label>
            <input
              type="text"
              value={unit}
              onChange={(e) => setUnit(e.target.value)}
              placeholder="Primary Care Unit"
              className="cdss-input h-10 text-xs"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-on-surface mb-1">
              Password (min 10 chars) *
            </label>
            <div className="relative">
              <input
                type={showPw ? "text" : "password"}
                required
                minLength={10}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="Set password"
                className="cdss-input h-10 pr-9 text-xs"
              />
              <button
                type="button"
                onClick={() => setShowPw((v) => !v)}
                aria-label="Toggle clinician password visibility"
                className="absolute right-2.5 top-1/2 -translate-y-1/2 text-outline hover:text-on-surface"
              >
                {showPw ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
              </button>
            </div>
          </div>
        </div>
        <div className="mt-4 flex justify-end">
          <button type="submit" className="cdss-btn-navy px-5">
            <UserPlus className="w-4 h-4" />
            <span>Add Clinician</span>
          </button>
        </div>
      </form>

      {/* Clinicians List */}
      <div className="cdss-card p-6">
        <h2 className="text-sm font-bold text-on-surface mb-4">Registered Clinicians</h2>
        {loading ? (
          <p className="text-xs text-outline">Loading clinicians…</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-outline-variant text-on-surface-variant font-semibold">
                  <th className="py-2.5 pr-4">Clinician ID / Email</th>
                  <th className="py-2.5 pr-4">Name</th>
                  <th className="py-2.5 pr-4">Unit</th>
                  <th className="py-2.5 pr-4">Created (UTC)</th>
                  <th className="py-2.5 pr-4">Status</th>
                  <th className="py-2.5 text-right">Action</th>
                </tr>
              </thead>
              <tbody>
                {clinicians.map((c) => (
                  <tr key={c.id} className="border-b border-outline-variant/60 last:border-0">
                    <td className="py-3 pr-4 font-mono font-semibold text-on-surface">{c.id}</td>
                    <td className="py-3 pr-4 font-medium">{c.name}</td>
                    <td className="py-3 pr-4 text-on-surface-variant">{c.unit}</td>
                    <td className="py-3 pr-4 font-mono text-outline">
                      {c.created_at ? String(c.created_at).replace("T", " ").slice(0, 19) : "—"}
                    </td>
                    <td className="py-3 pr-4">
                      <span className="px-2.5 py-0.5 rounded-full bg-[#DDF5EE] text-[#0E6254] text-[10px] font-bold">
                        Active
                      </span>
                    </td>
                    <td className="py-3 text-right">
                      {confirmId === c.id ? (
                        <div className="inline-flex items-center gap-1.5">
                          <button
                            onClick={() => handleRemove(c.id)}
                            className="px-2.5 py-1 rounded bg-rose-600 text-white text-[11px] font-bold hover:bg-rose-700"
                          >
                            Confirm Remove
                          </button>
                          <button
                            onClick={() => setConfirmId(null)}
                            className="px-2 py-1 rounded border border-outline-variant text-[11px] font-semibold"
                          >
                            Cancel
                          </button>
                        </div>
                      ) : (
                        <button
                          onClick={() => setConfirmId(c.id)}
                          className="inline-flex items-center gap-1 px-2.5 py-1 rounded border border-rose-200 text-rose-700 bg-rose-50 hover:bg-rose-100 text-[11px] font-semibold"
                        >
                          <Trash2 className="w-3.5 h-3.5" />
                          <span>Remove</span>
                        </button>
                      )}
                    </td>
                  </tr>
                ))}
                {clinicians.length === 0 && (
                  <tr>
                    <td colSpan={6} className="py-6 text-center text-outline">
                      No clinicians registered — add one above so clinicians can sign in.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
