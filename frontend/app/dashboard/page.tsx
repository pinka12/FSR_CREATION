"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useAuth } from "../../context/auth-context";
import { FsrHistoryItem, getFsrHistory } from "../../lib/api";

export default function DashboardPage() {
  const { user, token, loading, refreshCredits } = useAuth();
  const [rows, setRows] = useState<FsrHistoryItem[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!user?.id || !token) return;
    getFsrHistory(user.id, token)
      .then(setRows)
      .catch((err) => setError(err.message));
    refreshCredits();
  }, [user?.id, token, refreshCredits]);

  if (loading) {
    return (
      <div className="min-h-screen bg-slate-50 text-slate-900 flex items-center justify-center">
        <div className="text-sm">Loading dashboard...</div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900">
      <div className="max-w-6xl mx-auto px-6 py-10">
        <div className="flex items-start justify-between gap-6">
          <div>
            <h1 className="text-3xl font-semibold tracking-tight">Dashboard</h1>
            <p className="text-slate-600 mt-2">Welcome back{user?.name ? `, ${user.name}` : ""}.</p>
          </div>
          <div className="flex items-center gap-3">
            <Link
              href="/upload"
              className="inline-flex items-center gap-2 rounded-full bg-[color:var(--rs-blue)] px-4 py-2 text-sm font-semibold text-white hover:bg-[color:var(--rs-navy)]"
            >
              New FSR
            </Link>
            <div className="rounded-2xl border border-slate-200 bg-white px-5 py-4 shadow-sm">
              <div className="text-xs uppercase tracking-widest text-slate-500">Remaining Credits</div>
              <div className="text-2xl font-semibold mt-1">{user?.creditsRemaining ?? 0}</div>
            </div>
          </div>
        </div>

        <div className="mt-10 rounded-2xl border border-slate-200 bg-white shadow-sm">
          <div className="px-6 py-4 border-b border-slate-200 flex items-center justify-between">
            <div>
              <h2 className="text-lg font-semibold">FSR History</h2>
              <p className="text-sm text-slate-500">Recent reports generated from your uploads.</p>
            </div>
          </div>

          {error && (
            <div className="px-6 py-4 text-sm text-red-600">{error}</div>
          )}

          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead className="bg-slate-100 text-slate-600">
                <tr>
                  <th className="text-left font-medium px-6 py-3">FSR ID</th>
                  <th className="text-left font-medium px-6 py-3">Policy No</th>
                  <th className="text-left font-medium px-6 py-3">Claim No</th>
                  <th className="text-left font-medium px-6 py-3">Vehicle No</th>
                  <th className="text-left font-medium px-6 py-3">Status</th>
                  <th className="text-right font-medium px-6 py-3">Actions</th>
                </tr>
              </thead>
              <tbody>
                {rows.length === 0 ? (
                  <tr>
                    <td className="px-6 py-6 text-slate-500" colSpan={6}>
                      No reports yet. Upload documents to generate your first FSR.
                    </td>
                  </tr>
                ) : (
                  rows.map((row) => (
                    <tr key={row.fsr_id} className="border-t border-slate-100">
                      <td className="px-6 py-4 font-medium text-slate-900">{row.fsr_id}</td>
                      <td className="px-6 py-4 text-slate-700">{row.policy_no || "-"}</td>
                      <td className="px-6 py-4 text-slate-700">{row.claim_no || "-"}</td>
                      <td className="px-6 py-4 text-slate-700">{row.vehicle_no || "-"}</td>
                      <td className="px-6 py-4 text-slate-700">{row.status || "Pending"}</td>
                      <td className="px-6 py-4">
                        <div className="flex items-center justify-end gap-3">
                          <button className="px-3 py-1.5 text-xs font-semibold rounded-md border border-slate-200 hover:bg-slate-50">
                            View
                          </button>
                          {row.excel_blob_url ? (
                            <a
                              className="px-3 py-1.5 text-xs font-semibold rounded-md bg-slate-900 text-white hover:bg-slate-800"
                              href={row.excel_blob_url}
                              target="_blank"
                              rel="noreferrer"
                            >
                              Download
                            </a>
                          ) : (
                            <button className="px-3 py-1.5 text-xs font-semibold rounded-md bg-slate-200 text-slate-500" disabled>
                              Download
                            </button>
                          )}
                        </div>
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>
  );
}