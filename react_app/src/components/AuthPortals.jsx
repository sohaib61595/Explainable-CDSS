import React, { useState } from "react";
import { Check, Eye, EyeOff, Lock, AlertTriangle } from "lucide-react";
import { CarePathLogo, CarePathShieldLogo, NetworkMeshBg } from "./CarePathBrand";
import { login } from "../services/api";

export function ClinicianLogin({ onSignIn, onSwitchToAdmin }) {
  const [identifier, setIdentifier] = useState("");
  const [password, setPassword] = useState("");
  const [showPw, setShowPw] = useState(false);
  const [remember, setRemember] = useState(true);
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");
    setSubmitting(true);
    try {
      const user = await login(identifier.trim(), password);
      if (user.role !== "clinician") throw new Error("This account is not a clinician account. Use the Admin login.");
      onSignIn({
        mode: "clinician",
        id: user.id,
        name: user.name,
        email: user.id,
        unit: user.unit,
        remember,
      });
    } catch (err) {
      setError(err.message || "Invalid clinician ID or password.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="min-h-screen w-full grid grid-cols-1 lg:grid-cols-2 bg-white">
      {/* Left Brand Panel (Emerald-Teal) */}
      <div className="cp-teal-gradient relative overflow-hidden flex flex-col items-center justify-center px-10 py-14 text-white">
        <NetworkMeshBg className="absolute inset-0 w-full h-full opacity-95" />
        <div className="relative z-10 max-w-md flex flex-col items-center text-center">
          <CarePathLogo className="w-24 h-20 text-white mb-5 drop-shadow-sm" />
          <h1 className="text-4xl font-bold tracking-tight">CarePath CDSS</h1>
          <p className="mt-2.5 text-base text-white/85 font-medium">
            Primary Healthcare Clinical Decision Support
          </p>

          <ul className="mt-10 space-y-4 text-left self-center">
            {[
              "Evidence-based triage risk estimates",
              "Explainable TreeSHAP & surrogate rules",
              "Multi-disease panel stratification",
            ].map((item) => (
              <li key={item} className="flex items-center gap-3 text-sm font-medium text-white/95">
                <span className="w-5 h-5 rounded-full bg-white text-primary flex items-center justify-center shrink-0">
                  <Check className="w-3.5 h-3.5 stroke-[3]" />
                </span>
                <span>{item}</span>
              </li>
            ))}
          </ul>
        </div>
      </div>

      {/* Right Form Panel */}
      <div className="flex flex-col items-center justify-center px-6 py-12 bg-[#FAFCFD]">
        <div className="w-full max-w-md">
          <div className="flex justify-center mb-4">
            <span className="px-4 py-1.5 rounded-full bg-primary-fixed text-primary text-xs font-semibold">
              Clinician Portal
            </span>
          </div>
          <h2 className="text-3xl font-bold text-center text-on-surface tracking-tight">
            Clinician Sign In
          </h2>
          <p className="mt-2 text-center text-sm text-on-surface-variant">
            Enter your session ID to access the clinical workspace
          </p>

          <form onSubmit={handleSubmit} className="mt-8 space-y-5">
            <div>
              <label className="block text-xs font-semibold text-on-surface mb-1.5">
                Work Email or Medical ID
              </label>
              <input
                type="text"
                value={identifier}
                onChange={(e) => setIdentifier(e.target.value)}
                placeholder="clinician ID / email"
                className="cdss-input h-11"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-on-surface mb-1.5">
                Session Passcode
              </label>
              <div className="relative">
                <input
                  type={showPw ? "text" : "password"}
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  className="cdss-input h-11 pr-10"
                />
                <button
                  type="button"
                  onClick={() => setShowPw((v) => !v)}
                  aria-label="Toggle password visibility"
                  className="absolute right-3 top-1/2 -translate-y-1/2 text-outline hover:text-on-surface"
                >
                  {showPw ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                </button>
              </div>
            </div>

            <div className="flex items-center justify-between text-xs">
              <label className="inline-flex items-center gap-2 cursor-pointer text-on-surface-variant font-medium">
                <input
                  type="checkbox"
                  checked={remember}
                  onChange={(e) => setRemember(e.target.checked)}
                  className="w-4 h-4 rounded border-outline-variant accent-primary"
                />
                <span>Remember this workstation</span>
              </label>
              <span className="text-outline font-medium">Offline Prototype Mode</span>
            </div>

            {error && (
              <div className="p-3 rounded-lg bg-rose-50 border border-rose-200 text-xs text-rose-800 font-medium">
                {error}
              </div>
            )}

            <button
              type="submit"
              disabled={submitting}
              className="w-full h-11 rounded-lg bg-primary hover:bg-primary-container disabled:opacity-60 text-white text-sm font-semibold transition-colors shadow-sm"
            >
              {submitting ? "Verifying…" : "Sign In to Clinical Workspace"}
            </button>
          </form>

          <p className="mt-4 text-center text-[11px] text-outline">
            Accounts are created by the system administrator. There is no default password.
          </p>

          <p className="mt-6 text-center text-xs text-on-surface-variant">
            System administrator?{" "}
            <button
              type="button"
              onClick={onSwitchToAdmin}
              className="text-primary font-semibold hover:underline"
            >
              Go to Admin Login
            </button>
          </p>

          <div className="mt-8 p-3.5 rounded-lg bg-tertiary-fixed/60 border border-amber-300/70 text-[11px] text-on-tertiary-fixed flex items-start gap-2 leading-relaxed">
            <AlertTriangle className="w-4 h-4 text-tertiary shrink-0 mt-0.5" />
            <span>
              <strong>Research prototype (not a medical device, §9):</strong> Local session selector only — no external authentication server or production IAM.
            </span>
          </div>
        </div>
      </div>
    </div>
  );
}

export function AdminLogin({ onSignIn, onSwitchToClinician }) {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [showPw, setShowPw] = useState(false);
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");
    setSubmitting(true);
    try {
      const user = await login(email.trim(), password);
      if (user.role !== "admin") throw new Error("This account does not have the admin role.");
      onSignIn({
        mode: "admin",
        id: user.id,
        name: user.name,
        email: user.id,
        unit: user.unit,
        remember: false,
      });
    } catch (err) {
      setError(err.message || "Invalid admin ID or password.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="min-h-screen w-full grid grid-cols-1 lg:grid-cols-2 bg-surface">
      {/* Left Brand Panel (Navy-Slate) */}
      <div className="cp-navy-gradient relative overflow-hidden flex flex-col items-center justify-center px-10 py-14 text-white">
        <NetworkMeshBg className="absolute inset-0 w-full h-full opacity-90" />
        <div className="relative z-10 max-w-md flex flex-col items-center text-center">
          <CarePathShieldLogo className="w-20 h-22 text-white mb-5 drop-shadow-sm" />
          <h1 className="text-4xl font-bold tracking-tight">CarePath CDSS</h1>
          <p className="mt-2.5 text-base text-white/80 font-medium">
            System Administration &amp; Governance Console
          </p>

          <ul className="mt-10 space-y-4 text-left self-center">
            {[
              "Role-based explanation views (§6 P9)",
              "Model evaluation & audit checklists",
              "System health & SHA-256 audit logs",
            ].map((item) => (
              <li key={item} className="flex items-center gap-3 text-sm font-medium text-white/95">
                <span className="w-5 h-5 rounded-full bg-white text-navy flex items-center justify-center shrink-0">
                  <Check className="w-3.5 h-3.5 stroke-[3]" />
                </span>
                <span>{item}</span>
              </li>
            ))}
          </ul>
        </div>
      </div>

      {/* Right Floating Card */}
      <div className="flex flex-col items-center justify-center px-6 py-12 bg-surface">
        <div className="w-full max-w-md bg-white rounded-2xl border border-outline-variant shadow-card p-8 sm:p-10">
          <div className="flex justify-center mb-4">
            <span className="px-4 py-1.5 rounded-full bg-navy text-white text-xs font-semibold">
              Administrator Access
            </span>
          </div>
          <h2 className="text-3xl font-bold text-center text-on-surface tracking-tight">
            Admin Sign In
          </h2>
          <p className="mt-2 text-center text-sm text-on-surface-variant">
            Governance console for offline prototype monitoring
          </p>

          <form onSubmit={handleSubmit} className="mt-7 space-y-4">
            <div>
              <label className="block text-xs font-semibold text-on-surface mb-1.5">
                Administrator Email
              </label>
              <input
                type="text"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="admin ID / email"
                className="cdss-input h-11"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-on-surface mb-1.5">
                Session Passcode
              </label>
              <div className="relative">
                <input
                  type={showPw ? "text" : "password"}
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  className="cdss-input h-11 pr-10"
                />
                <button
                  type="button"
                  onClick={() => setShowPw((v) => !v)}
                  aria-label="Toggle password visibility"
                  className="absolute right-3 top-1/2 -translate-y-1/2 text-outline hover:text-on-surface"
                >
                  {showPw ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                </button>
              </div>
            </div>

            {error && (
              <div className="p-3 rounded-lg bg-rose-50 border border-rose-200 text-xs text-rose-800 font-medium">
                {error}
              </div>
            )}

            <button
              type="submit"
              disabled={submitting}
              className="w-full h-11 mt-2 rounded-lg bg-navy hover:bg-navy-light disabled:opacity-60 text-white text-sm font-semibold transition-colors shadow-sm"
            >
              {submitting ? "Verifying…" : "Authenticate & Enter Console"}
            </button>
          </form>

          <div className="mt-5 flex items-center justify-center gap-1.5 text-[11px] text-on-surface-variant">
            <Lock className="w-3.5 h-3.5 text-outline shrink-0" />
            <span>Model evaluations are logged to the SHA-256 audit chain</span>
          </div>

          <p className="mt-4 text-center text-xs text-on-surface-variant">
            Clinician user?{" "}
            <button
              type="button"
              onClick={onSwitchToClinician}
              className="text-navy font-semibold hover:underline"
            >
              Switch to Clinician Login
            </button>
          </p>
        </div>
      </div>
    </div>
  );
}
