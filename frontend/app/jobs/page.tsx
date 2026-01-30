"use client";

import { useEffect, useState } from "react";
import { useAuth } from "../../context/auth-context";
import { apiFetch } from "../../lib/api";

export default function JobsPage() {
  const { user, token } = useAuth();
  const [jobs, setJobs] = useState<any[]>([]);

  useEffect(() => {
    if (!user?.id || !token) return;
    apiFetch<any[]>(`/jobs?user_id=${user.id}`, { token }).then(setJobs).catch(() => setJobs([]));
  }, [user?.id, token]);

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900">
      <div className="max-w-6xl mx-auto px-6 py-10">
        <h1 className="text-3xl font-semibold tracking-tight">Job Monitor</h1>
        <p className="text-slate-600 mt-2">Track background extraction and bundle jobs.</p>

        <div className="mt-8 rounded-2xl border border-slate-200 bg-white shadow-sm overflow-x-auto">
          <table className="w-full text-sm">
            <thead className="bg-slate-100 text-slate-600">
              <tr>
                <th className="text-left font-medium px-6 py-3">Job ID</th>
                <th className="text-left font-medium px-6 py-3">Type</th>
                <th className="text-left font-medium px-6 py-3">Status</th>
                <th className="text-left font-medium px-6 py-3">Created</th>
              </tr>
            </thead>
            <tbody>
              {jobs.length === 0 ? (
                <tr>
                  <td className="px-6 py-6 text-slate-500" colSpan={4}>
                    No jobs yet.
                  </td>
                </tr>
              ) : (
                jobs.map((job) => (
                  <tr key={job.id} className="border-t border-slate-100">
                    <td className="px-6 py-4 font-medium text-slate-900">{job.id}</td>
                    <td className="px-6 py-4 text-slate-700">{job.job_type}</td>
                    <td className="px-6 py-4 text-slate-700">{job.status}</td>
                    <td className="px-6 py-4 text-slate-700">{job.created_at}</td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}