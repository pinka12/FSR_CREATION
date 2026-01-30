"use client";

import { useMemo, useState } from "react";
import { useAuth } from "../../context/auth-context";
import { generateBundle, getJob, getUploadSignature, ingestDocuments } from "../../lib/api";

const CATEGORIES = [
  "Policy Form",
  "DL",
  "RC",
  "Claim Form",
  "Estimate Bill",
  "Invoice",
  "Damage Images",
  "Repair Images",
  "FIR",
  "Medical Report",
  "Satisfaction Voucher",
  "Cancelled Cheque",
  "Consent Form",
  "Others"
];

const CATEGORY_MAP: Record<string, string> = {
  "Policy Form": "POLICY",
  "DL": "DRIVING_LICENSE",
  "RC": "RC",
  "Claim Form": "CLAIM_FORM",
  "Estimate Bill": "ESTIMATE_BILL",
  "Invoice": "FINAL_INVOICE",
  "Damage Images": "DAMAGE_IMAGES",
  "Repair Images": "REPAIR_IMAGES",
  "FIR": "FIR",
  "Medical Report": "MEDICAL_REPORT",
  "Satisfaction Voucher": "SATISFACTION_VOUCHER",
  "Cancelled Cheque": "CANCELLED_CHEQUE",
  "Consent Form": "CONSENT_FORM",
  "Others": "OTHERS"
};

async function uploadToCloudinary(file: File, signature: { api_key: string; cloud_name: string; folder: string; timestamp: number; signature: string }) {
  const form = new FormData();
  form.append("file", file);
  form.append("api_key", signature.api_key);
  form.append("timestamp", String(signature.timestamp));
  form.append("signature", signature.signature);
  form.append("folder", signature.folder);

  const res = await fetch(`https://api.cloudinary.com/v1_1/${signature.cloud_name}/auto/upload`, {
    method: "POST",
    body: form
  });

  if (!res.ok) {
    throw new Error("Cloudinary upload failed");
  }
  return res.json();
}

export default function UploadPage() {
  const { user, token, refreshCredits } = useAuth();
  const [claimId, setClaimId] = useState("");
  const [filesByCategory, setFilesByCategory] = useState<Record<string, File[]>>({});
  const [status, setStatus] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [bundleUrl, setBundleUrl] = useState<string | null>(null);
  const [showUpgrade, setShowUpgrade] = useState(false);

  const canGenerate = useMemo(() => {
    return Object.values(filesByCategory).some((files) => files && files.length > 0);
  }, [filesByCategory]);

  const handleFiles = (category: string, files: FileList | null) => {
    if (!files) return;
    setFilesByCategory((prev) => ({ ...prev, [category]: Array.from(files) }));
  };

  const waitForJob = async (jobId: string) => {
    if (!token) return;
    for (let i = 0; i < 60; i++) {
      const job = await getJob(jobId, token);
      if (job.status === "succeeded") return job.result;
      if (job.status === "failed") throw new Error(job.error || "Job failed");
      await new Promise((r) => setTimeout(r, 2000));
    }
    throw new Error("Job timeout");
  };

  const handleUpload = async () => {
    if (!user?.id || !token) return;
    if (!claimId.trim()) {
      setStatus("Please enter a Claim ID before uploading.");
      return;
    }

    setBusy(true);
    setStatus("Uploading to Cloudinary and processing documents...");
    setBundleUrl(null);
    setShowUpgrade(false);

    try {
      const signature = await getUploadSignature(token);

      const uploadPromises = Object.entries(filesByCategory)
        .filter(([, files]) => files && files.length > 0)
        .map(async ([category, files]) => {
          const uploaded = await Promise.all(files.map((file) => uploadToCloudinary(file, signature)));
          const payloadFiles = uploaded.map((u) => ({
            url: u.secure_url,
            filename: u.original_filename + "." + u.format,
            cloudinary_id: u.public_id,
            file_type: u.resource_type === "image" ? u.format : u.resource_type
          }));

          const result = await ingestDocuments({
            userId: user.id,
            category: CATEGORY_MAP[category] || category,
            claimId,
            files: payloadFiles,
            token
          });

          return result.job_id;
        });

      const jobIds = await Promise.all(uploadPromises);
      for (const jobId of jobIds) {
        await waitForJob(jobId);
      }

      setStatus("Upload complete. You can now generate the FSR bundle.");
    } catch (err: any) {
      setStatus(err.message || "Upload failed.");
    } finally {
      setBusy(false);
    }
  };

  const handleGenerate = async () => {
    if (!user?.id || !token || !claimId.trim()) return;
    setBusy(true);
    setStatus("Generating Excel + PDF + ZIP...");
    setShowUpgrade(false);

    try {
      const result = await generateBundle({ userId: user.id, claimId, token, asyncMode: true });
      if ((result as any).job_id) {
        const jobResult = await waitForJob((result as any).job_id);
        setBundleUrl(jobResult?.zip_url || null);
      } else {
        setBundleUrl(result.zip_url || null);
      }
      await refreshCredits();
      setStatus("Bundle ready. Download below.");
    } catch (err: any) {
      if (String(err.message).includes("NO_CREDITS")) {
        setShowUpgrade(true);
        setStatus("You have no credits left.");
      } else {
        setStatus(err.message || "Generation failed.");
      }
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900">
      <div className="max-w-6xl mx-auto px-6 py-10">
        <div className="flex items-start justify-between gap-6">
          <div>
            <h1 className="text-3xl font-semibold tracking-tight">Upload & Generate</h1>
            <p className="text-slate-600 mt-2">Upload claim documents and generate your ReportSaarthi bundle.</p>
          </div>
        </div>

        <div className="mt-8 rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
          <label className="block text-sm font-medium text-slate-700">Claim ID</label>
          <input
            className="mt-2 w-full rounded-lg border border-slate-200 px-4 py-2 text-sm"
            placeholder="e.g. CLM-2026-001"
            value={claimId}
            onChange={(e) => setClaimId(e.target.value)}
          />

          <div className="mt-6 grid md:grid-cols-2 gap-4">
            {CATEGORIES.map((cat) => (
              <div key={cat} className="rounded-xl border border-slate-200 p-4">
                <div className="flex items-center justify-between">
                  <div>
                    <div className="text-sm font-semibold text-slate-800">{cat}</div>
                    <div className="text-xs text-slate-500 mt-1">
                      {filesByCategory[cat]?.length || 0} file(s) selected
                    </div>
                  </div>
                  <label className="cursor-pointer text-xs font-semibold rounded-md bg-slate-900 text-white px-3 py-2">
                    Upload
                    <input
                      type="file"
                      multiple
                      className="hidden"
                      onChange={(e) => handleFiles(cat, e.target.files)}
                    />
                  </label>
                </div>
              </div>
            ))}
          </div>

          <div className="mt-6 flex items-center gap-3">
            <button
              className="px-4 py-2 rounded-md bg-slate-900 text-white text-sm font-semibold disabled:opacity-50"
              onClick={handleUpload}
              disabled={busy || !canGenerate}
            >
              Upload & Process
            </button>
            <button
              className="px-4 py-2 rounded-md border border-slate-200 text-sm font-semibold disabled:opacity-50"
              onClick={handleGenerate}
              disabled={busy || !claimId.trim()}
            >
              Generate FSR Bundle
            </button>
          </div>

          {status && <div className="mt-4 text-sm text-slate-600">{status}</div>}

          {bundleUrl && (
            <div className="mt-4">
              <a
                className="text-sm font-semibold text-blue-600 underline"
                href={bundleUrl}
                target="_blank"
                rel="noreferrer"
              >
                Download ZIP Bundle
              </a>
            </div>
          )}

          {showUpgrade && (
            <div className="mt-6 rounded-xl border border-amber-200 bg-amber-50 p-4">
              <div className="text-sm font-semibold text-amber-900">Upgrade Plan</div>
              <p className="text-sm text-amber-800 mt-1">
                You’ve used all your credits. Upgrade to Pro or Premium to continue.
              </p>
              <a
                className="mt-3 inline-block px-4 py-2 rounded-md bg-amber-600 text-white text-sm font-semibold"
                href="/pricing"
              >
                View Plans
              </a>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}