import React, { useState } from "react";
import { ArrowLeft, Lock, ShieldCheck, AlertCircle } from "lucide-react";
import { api, setParentToken } from "../../services/api";

interface ParentLoginScreenProps {
  onSuccess: () => void;
  onBack: () => void;
}

export const ParentLoginScreen: React.FC<ParentLoginScreenProps> = ({ onSuccess, onBack }) => {
  const [mode, setMode] = useState<"login" | "register">("login");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [fullName, setFullName] = useState("");
  const [pin, setPin] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setBusy(true);
    try {
      const res =
        mode === "login"
          ? await api.parentLogin(email, password)
          : await api.parentRegister(email, fullName, password, pin);
      setParentToken(res.access_token);
      onSuccess();
    } catch (err: any) {
      setError(err?.message || "Authentication failed. Please check your credentials.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="min-h-screen bg-slate-900 flex flex-col items-center justify-center p-4">
      <div className="w-full max-w-md space-y-4">
        <button
          type="button"
          onClick={onBack}
          className="inline-flex items-center gap-2 text-slate-300 hover:text-white font-bold text-sm"
        >
          <ArrowLeft className="w-4 h-4" /> Back to Kids Welcome Screen
        </button>

        <div className="bg-white rounded-3xl p-6 sm:p-8 shadow-2xl space-y-6">
          <div className="flex items-center gap-3">
            <div className="w-12 h-12 rounded-2xl bg-slate-900 text-amber-400 flex items-center justify-center">
              <Lock className="w-6 h-6" />
            </div>
            <div>
              <h1 className="font-display font-bold text-2xl text-slate-900">
                Parent Command Centre
              </h1>
              <p className="text-xs font-bold text-slate-500">
                Protected area for parents only • ZAK &amp; AK AI Buddy
              </p>
            </div>
          </div>

          <div className="grid grid-cols-2 gap-2 p-1 rounded-2xl bg-slate-100">
            <button
              type="button"
              onClick={() => setMode("login")}
              className={`py-2 rounded-xl font-bold text-sm ${
                mode === "login" ? "bg-white text-slate-900 shadow-sm" : "text-slate-600"
              }`}
            >
              Sign In
            </button>
            <button
              type="button"
              onClick={() => {
                setMode("register");
                setEmail("");
                setPassword("");
              }}
              className={`py-2 rounded-xl font-bold text-sm ${
                mode === "register" ? "bg-white text-slate-900 shadow-sm" : "text-slate-600"
              }`}
            >
              Create Account
            </button>
          </div>

          {error && (
            <div className="p-3 rounded-2xl bg-rose-50 border border-rose-200 text-rose-800 text-sm font-bold flex items-center gap-2">
              <AlertCircle className="w-4 h-4 shrink-0" /> {error}
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-4">
            {mode === "register" && (
              <div>
                <label className="block text-xs font-extrabold uppercase text-slate-500 mb-1">
                  Parent Name
                </label>
                <input
                  type="text"
                  required
                  value={fullName}
                  onChange={(e) => setFullName(e.target.value)}
                  placeholder="Your full name"
                  className="w-full px-4 py-3 rounded-2xl border-2 border-slate-200 font-semibold"
                />
              </div>
            )}

            <div>
              <label className="block text-xs font-extrabold uppercase text-slate-500 mb-1">
                Email Address
              </label>
              <input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className="w-full px-4 py-3 rounded-2xl border-2 border-slate-200 font-semibold"
              />
            </div>

            <div>
              <label className="block text-xs font-extrabold uppercase text-slate-500 mb-1">
                Password
              </label>
              <input
                type="password"
                required
                minLength={8}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="w-full px-4 py-3 rounded-2xl border-2 border-slate-200 font-semibold"
              />
            </div>

            {mode === "register" && (
              <div>
                <label className="block text-xs font-extrabold uppercase text-slate-500 mb-1">
                  4-Digit Quick Parent PIN
                </label>
                <input
                  type="text"
                  required
                  minLength={4}
                  maxLength={8}
                  value={pin}
                  onChange={(e) => setPin(e.target.value)}
                  className="w-full px-4 py-3 rounded-2xl border-2 border-slate-200 font-semibold"
                />
              </div>
            )}

            <button
              type="submit"
              disabled={busy}
              className="w-full py-3.5 rounded-2xl bg-slate-900 hover:bg-slate-800 text-white font-display font-bold text-lg shadow-lg disabled:opacity-50"
            >
              {busy ? "Signing In..." : mode === "login" ? "Unlock Parent Dashboard" : "Create Parent Account"}
            </button>
          </form>

          {mode === "login" && (
            <div className="p-3.5 rounded-2xl bg-sky-50 border border-sky-200 text-sky-900 text-xs font-semibold space-y-1">
              <div className="font-extrabold flex items-center gap-1.5">
                <ShieldCheck className="w-4 h-4 text-sky-600" /> First-Time Setup
              </div>
              <div>
                Sign in with the parent account configured in your local <code>.env</code>, or switch to{" "}
                <strong>Create Account</strong> to register a new parent login.
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
