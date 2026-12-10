"use client";
import { useState } from "react";
import { uploadReviews } from "@/lib/api";
export default function Upload() {
  const [file, setFile] = useState<File | null>(null);
  const [busy, setBusy] = useState(false);
  const [result, setResult] = useState<Record<string, string | number> | null>(
    null,
  );
  const [error, setError] = useState("");
  async function submit() {
    if (!file) return;
    setBusy(true);
    setError("");
    setResult(null);
    try {
      setResult(await uploadReviews(file));
    } catch (e) {
      setError(e instanceof Error ? e.message : "Upload failed");
    } finally {
      setBusy(false);
    }
  }
  return (
    <>
      <p className="text-sm text-leaf font-semibold mb-2">DATA INGESTION</p>
      <h1 className="text-3xl font-bold">Upload reviews</h1>
      <p className="muted mt-2 mb-7">
        Use synthetic review data only. Never upload real patient records,
        confidential, or identifiable information.
      </p>
      <section className="card max-w-3xl">
        <h2 className="font-semibold text-lg">CSV file</h2>
        <p className="muted text-sm mt-2 mb-5">
          Required columns: review_id, location, review_date, rating,
          service_type, review_text. Ratings must be 1–5. CSV files must be 10
          MB or smaller.
        </p>
        <label className="block border-2 border-dashed border-[#cbd8d0] rounded-xl p-8 text-center cursor-pointer hover:bg-cream">
          <span className="text-3xl text-leaf">↑</span>
          <span className="block mt-2 font-medium">Choose a CSV file</span>
          <span className="text-sm muted">{file?.name ?? "CSV format"}</span>
          <input
            type="file"
            accept=".csv,text/csv"
            className="sr-only"
            onChange={(e) => setFile(e.target.files?.[0] ?? null)}
          />
        </label>
        <button
          disabled={!file || busy}
          onClick={submit}
          className="mt-5 rounded-lg bg-leaf text-white px-5 py-3 disabled:opacity-50"
        >
          {busy ? "Uploading and validating…" : "Upload and validate"}
        </button>
        {busy && (
          <div className="mt-4 h-2 bg-mint rounded">
            <div className="h-full w-2/3 bg-leaf rounded animate-pulse" />
          </div>
        )}
        {error && (
          <div
            role="alert"
            className="mt-5 bg-red-50 text-red-800 rounded-lg p-4"
          >
            {error}
          </div>
        )}
        {result && (
          <div role="status" className="mt-5 bg-mint rounded-xl p-5">
            <h3 className="font-semibold text-leaf">Upload complete</h3>
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 mt-4 text-sm">
              {[
                ["Valid rows", result.valid_rows],
                ["Rejected rows", result.rejected_rows],
                ["Duplicates", result.duplicate_count],
                ["PII redactions", result.pii_redaction_count],
              ].map(([k, v]) => (
                <div key={String(k)}>
                  <div className="muted">{k}</div>
                  <b className="text-xl">{v}</b>
                </div>
              ))}
            </div>
          </div>
        )}
      </section>
    </>
  );
}
