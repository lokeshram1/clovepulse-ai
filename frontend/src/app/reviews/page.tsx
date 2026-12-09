"use client";
import { useEffect, useState } from "react";
import { getReviews, Review } from "@/lib/api";
export default function Reviews() {
  const [data, setData] = useState<Review[]>([]);
  const [error, setError] = useState("");
  const [sentiment, setSentiment] = useState("");
  const [location, setLocation] = useState("");
  const [service, setService] = useState("");
  const [start, setStart] = useState("");
  const [end, setEnd] = useState("");
  const [busy, setBusy] = useState(true);
  useEffect(() => {
    setBusy(true);
    const q = new URLSearchParams();
    if (sentiment) q.set("sentiment", sentiment);
    if (location) q.set("location", location);
    if (service) q.set("service", service);
    if (start) q.set("start_date", start);
    if (end) q.set("end_date", end);
    getReviews(q.toString())
      .then((r) => setData(r.items))
      .catch((e) => setError(e.message))
      .finally(() => setBusy(false));
  }, [sentiment, location, service, start, end]);
  const lowConfidence = data.filter(
    (r) => r.sentiment_confidence !== null && r.sentiment_confidence < 0.55,
  );
  return (
    <>
      <h1 className="text-3xl font-bold">Review analysis</h1>
      <p className="muted mt-2 mb-7">
        Filter and inspect review level experience signals.
      </p>
      <div className="card mb-5">
        <h2 className="font-semibold">Low confidence review queue</h2>
        <p className="text-sm muted mt-1 mb-4">
          Predictions below 55% confidence should be reviewed with care.
        </p>
        {busy ? (
          <p className="muted">Loading review predictions…</p>
        ) : lowConfidence.length ? (
          <div className="space-y-3">
            {lowConfidence.map((r) => (
              <div className="border-b pb-3" key={r.review_id}>
                <div className="flex gap-3 text-sm">
                  <b>{r.review_id}</b>
                  <span className="text-amber-700">
                    {r.sentiment} ·{" "}
                    {Math.round((r.sentiment_confidence ?? 0) * 100)}%
                  </span>
                </div>
                <p className="text-sm mt-1">{r.review_text}</p>
              </div>
            ))}
          </div>
        ) : (
          <p className="muted text-sm">
            No low confidence predictions in this result set.
          </p>
        )}
      </div>
      <div className="card">
        <div className="flex flex-wrap gap-3 items-center mb-5">
          <h2 className="font-semibold mr-auto">Reviews</h2>
          <select
            aria-label="Filter by sentiment"
            className="border rounded-lg p-2"
            value={sentiment}
            onChange={(e) => setSentiment(e.target.value)}
          >
            <option value="">All sentiment</option>
            {["Positive", "Neutral", "Negative"].map((s) => (
              <option key={s}>{s}</option>
            ))}
          </select>
          <input
            aria-label="Filter by location"
            placeholder="Location"
            className="border rounded-lg p-2"
            value={location}
            onChange={(e) => setLocation(e.target.value)}
          />
          <input
            aria-label="Filter by service"
            placeholder="Service"
            className="border rounded-lg p-2"
            value={service}
            onChange={(e) => setService(e.target.value)}
          />
          <input
            aria-label="Start date"
            type="date"
            className="border rounded-lg p-2"
            value={start}
            onChange={(e) => setStart(e.target.value)}
          />
          <input
            aria-label="End date"
            type="date"
            className="border rounded-lg p-2"
            value={end}
            onChange={(e) => setEnd(e.target.value)}
          />
        </div>
        {error ? (
          <p role="alert" className="text-red-700">
            {error}
          </p>
        ) : busy ? (
          <p className="muted">Loading reviews…</p>
        ) : !data.length ? (
          <p className="muted">
            No reviews found. Upload a CSV to populate this table.
          </p>
        ) : (
          <div className="table-wrap">
            <table className="w-full text-sm text-left">
              <thead>
                <tr className="text-xs uppercase muted border-b">
                  {[
                    "Date",
                    "Location",
                    "Service",
                    "Rating",
                    "Sentiment",
                    "Review",
                  ].map((x) => (
                    <th key={x} className="py-3 px-2">
                      {x}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {data.map((r) => (
                  <tr key={r.review_id} className="border-b align-top">
                    <td className="py-3 px-2 whitespace-nowrap">
                      {r.review_date}
                    </td>
                    <td className="py-3 px-2">{r.location}</td>
                    <td className="py-3 px-2">{r.service_type}</td>
                    <td className="py-3 px-2">{r.rating} ★</td>
                    <td className="py-3 px-2">{r.sentiment ?? "—"}</td>
                    <td className="py-3 px-2 min-w-64">{r.review_text}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </>
  );
}
