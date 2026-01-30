"use client";

import Link from "next/link";
import { useState } from "react";
import { useAuth } from "../context/auth-context";
import { loginUser, signupUser } from "../lib/api";

const PLANS = [
  { id: "free", name: "Free", price: "₹0", credits: 2, description: "Try the platform" },
  { id: "pro", name: "Pro", price: "₹800", credits: 10, description: "For individual surveyors" },
  { id: "premium", name: "Premium", price: "₹2000", credits: 30, description: "For teams and agencies" }
];

export default function HomePage() {
  const { setUser, setToken } = useAuth();
  const [showLogin, setShowLogin] = useState(false);
  const [mode, setMode] = useState<"login" | "signup">("login");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const handleSubmit = async () => {
    setError(null);
    setBusy(true);
    try {
      const res = mode === "login"
        ? await loginUser({ email, password })
        : await signupUser({ email, password });

      setUser({ id: res.user.id, email: res.user.email, creditsRemaining: res.user.creditsRemaining });
      setToken(res.token);
      window.location.href = "/dashboard";
    } catch (err: any) {
      setError(err.message || "Authentication failed");
    } finally {
      setBusy(false);
    }
  };

  return (
    <main className="px-6 pb-10 page-fit">
      <div className="max-w-6xl mx-auto">
        <div className="flex items-center justify-between py-2">
          <div className="text-sm text-[color:var(--rs-blue)]">Smart survey reports in minutes</div>
          <button
            className="rounded-full bg-[color:var(--rs-navy)] px-4 py-2 text-sm font-semibold text-white hover:bg-[color:var(--rs-blue)]"
            onClick={() => setShowLogin(true)}
          >
            Login
          </button>
        </div>

        <section className="mt-6 grid lg:grid-cols-[1.1fr_0.9fr] gap-8 items-start">
          <div className="relative overflow-hidden rounded-3xl border border-slate-200 bg-white p-7 shadow-xl">
            <div className="absolute -top-24 -right-24 h-56 w-56 rounded-full bg-[color:var(--rs-sky)]/25 blur-3xl floaty" />
            <div className="absolute -bottom-24 -left-24 h-56 w-56 rounded-full bg-[color:var(--rs-gold)]/20 blur-3xl floaty" />
            <div className="absolute right-8 top-8 h-16 w-16 rounded-2xl border border-[color:var(--rs-gold)]/40 bg-white/70 spin-slow" />

            <h1 className="text-3xl md:text-4xl font-semibold tracking-tight text-[color:var(--rs-navy)]">
              ReportSaarthi – Your one‑click FSR generator
            </h1>
            <p className="text-[color:var(--rs-blue)] mt-2">
              Upload claim documents, run OCR + AI extraction, and generate Excel + PDF survey reports in minutes.
            </p>

            <div className="mt-4 grid gap-3">
              <div className="rounded-2xl border border-slate-200 p-4 bg-slate-50">
                <div className="text-sm font-semibold text-[color:var(--rs-navy)]">Step 1: Upload</div>
                <p className="text-sm text-slate-600 mt-1">Policy, RC, DL, claim form, invoices, images.</p>
              </div>
              <div className="rounded-2xl border border-slate-200 p-4 bg-slate-50">
                <div className="text-sm font-semibold text-[color:var(--rs-navy)]">Step 2: Extract</div>
                <p className="text-sm text-slate-600 mt-1">OCR + AI extract structured data automatically.</p>
              </div>
              <div className="rounded-2xl border border-slate-200 p-4 bg-slate-50">
                <div className="text-sm font-semibold text-[color:var(--rs-navy)]">Step 3: Generate</div>
                <p className="text-sm text-slate-600 mt-1">Get Excel + PDF report and a ZIP bundle.</p>
              </div>
            </div>

            <div className="mt-4 flex items-center gap-3">
              <Link
                href="#pricing"
                className="inline-flex items-center gap-2 rounded-full bg-[color:var(--rs-blue)] px-5 py-2 text-sm font-semibold text-white hover:bg-[color:var(--rs-navy)]"
              >
                View Pricing
              </Link>
              <Link
                href="/upload"
                className="inline-flex items-center gap-2 rounded-full border border-slate-200 px-5 py-2 text-sm font-semibold text-[color:var(--rs-navy)] hover:border-[color:var(--rs-navy)]"
              >
                Start New FSR
              </Link>
            </div>
          </div>

          <div className="rounded-3xl border border-slate-200 bg-white p-7 shadow-xl">
            <h2 className="text-xl font-semibold text-[color:var(--rs-navy)]">Why ReportSaarthi?</h2>
            <ul className="mt-4 space-y-2 text-sm text-[color:var(--rs-blue)]">
              <li>• Reduce manual data entry by 80%.</li>
              <li>• Consistent, standardized Excel output.</li>
              <li>• Fast approvals with clean PDF bundle.</li>
              <li>• Secure storage with audit trail.</li>
            </ul>
            <div className="mt-4 rounded-2xl border border-slate-200 p-4 bg-slate-50">
              <div className="text-sm font-semibold text-[color:var(--rs-navy)]">Get reports in clicks</div>
              <p className="text-sm text-slate-600 mt-1">Upload → Process → Generate. That’s it.</p>
            </div>
          </div>
        </section>

        <section id="pricing" className="mt-8 rounded-3xl border border-slate-200 bg-white p-7 shadow-xl">
          <div className="flex items-center justify-between">
            <h2 className="text-xl font-semibold text-[color:var(--rs-navy)]">Pricing</h2>
            <Link className="text-sm text-[color:var(--rs-blue)] hover:text-[color:var(--rs-navy)]" href="/pricing">
              Full pricing
            </Link>
          </div>

          <div className="mt-5 grid md:grid-cols-3 gap-4">
            {PLANS.map((plan) => (
              <div key={plan.id} className="rounded-2xl border border-slate-200 p-4 bg-slate-50">
                <div className="text-xs uppercase tracking-widest text-slate-500">{plan.name}</div>
                <div className="text-2xl font-semibold mt-1 text-[color:var(--rs-navy)]">{plan.price}</div>
                <p className="text-sm text-[color:var(--rs-blue)] mt-1">{plan.description}</p>
                <div className="mt-3 text-sm text-slate-600">{plan.credits} reports</div>
              </div>
            ))}
          </div>
        </section>
      </div>

      {showLogin && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40">
          <div className="w-full max-w-md rounded-2xl bg-white p-6 shadow-2xl">
            <div className="flex items-center justify-between">
              <h3 className="text-lg font-semibold text-[color:var(--rs-navy)]">{mode === "login" ? "Login" : "Create Account"}</h3>
              <button className="text-slate-500" onClick={() => setShowLogin(false)}>✕</button>
            </div>

            <div className="mt-4 flex gap-2">
              <button
                className={`px-3 py-2 text-sm rounded-md ${mode === "login" ? "bg-[color:var(--rs-navy)] text-white" : "bg-white border border-slate-200"}`}
                onClick={() => setMode("login")}
              >
                Login
              </button>
              <button
                className={`px-3 py-2 text-sm rounded-md ${mode === "signup" ? "bg-[color:var(--rs-navy)] text-white" : "bg-white border border-slate-200"}`}
                onClick={() => setMode("signup")}
              >
                Sign Up
              </button>
            </div>

            {error && <div className="text-sm text-red-600 mt-3">{error}</div>}

            <label className="block text-sm font-medium text-slate-700 mt-4">Email</label>
            <input
              className="mt-1 w-full rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="you@example.com"
            />

            <label className="block text-sm font-medium text-slate-700 mt-4">Password</label>
            <input
              type="password"
              className="mt-1 w-full rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="••••••••"
            />

            <button
              className="mt-5 w-full rounded-md bg-[color:var(--rs-blue)] text-white py-2 text-sm font-semibold disabled:opacity-50"
              onClick={handleSubmit}
              disabled={busy || !email || !password}
            >
              {mode === "login" ? "Login" : "Create Account"}
            </button>
          </div>
        </div>
      )}
    </main>
  );
}