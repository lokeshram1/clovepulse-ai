"use client";

import { useEffect, useState } from "react";
import { getPredictions, Prediction, updatePrediction } from "@/lib/api";

const aspects = [
  "Staff friendliness",
  "Wait time",
  "Pain management",
  "Scheduling",
  "Insurance experience",
  "Cleanliness",
  "Doctor communication",
];
const sentiments = ["Positive", "Neutral", "Negative"] as const;

function confidenceClass(value: number | null) {
  if (value === null || value < 0.5) return "bg-red-100 text-red-800";
  if (value < 0.7) return "bg-amber-100 text-amber-800";
  return "bg-green-100 text-green-800";
}

function ReviewCard({
  item,
  token,
  reviewer,
  onSaved,
}: {
  item: Prediction;
  token: string;
  reviewer: string;
  onSaved: (item: Prediction) => void;
}) {
  const [sentiment, setSentiment] = useState<Prediction["sentiment"]>(
    item.sentiment,
  );
  const [selectedAspects, setSelectedAspects] = useState<string[]>(
    item.detected_aspects,
  );
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const editable = item.prediction_status !== "reviewed";

  async function save() {
    setBusy(true);
    setError("");
    setSuccess("");
    try {
      const updated = await updatePrediction(
        item.prediction_id,
        token,
        reviewer,
        sentiment,
        selectedAspects,
      );
      onSaved({ ...item, ...updated });
      setSuccess("Review saved. Original model prediction retained.");
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not save review");
    } finally {
      setBusy(false);
    }
  }

  return (
    <article className="card">
      <div className="flex flex-wrap justify-between gap-3">
        <div>
          <h2 className="font-semibold">{item.location}</h2>
          <p className="text-xs muted mt-1">
            {item.review_date} · {item.rating} ★ · Review {item.review_id}
          </p>
        </div>
        <div className="flex flex-wrap gap-2 items-start">
          <span
            className={`text-xs rounded-full px-3 py-1.5 ${confidenceClass(item.sentiment_confidence)}`}
          >
            {item.sentiment_confidence === null
              ? "Confidence unavailable"
              : `${Math.round(item.sentiment_confidence * 100)}% confidence`}
          </span>
          <span
            className={`text-xs rounded-full px-3 py-1.5 ${item.prediction_status === "reviewed" ? "bg-blue-100 text-blue-800" : item.prediction_status === "needs_review" ? "bg-red-100 text-red-800" : "bg-green-100 text-green-800"}`}
          >
            {item.prediction_status === "reviewed"
              ? `Human reviewed${item.reviewed_by ? ` · ${item.reviewed_by}` : ""}`
              : item.prediction_status.replace("_", " ")}
          </span>
        </div>
      </div>
      <blockquote className="mt-4 border-l-2 border-[#d9e8dd] pl-4 text-sm leading-6">
        {item.review_text}
      </blockquote>
      <div className="text-xs muted mt-3">
        Model: {item.model_name} · v{item.model_version}
      </div>
      {item.prediction_status === "reviewed" && (
        <p className="text-xs mt-2 text-blue-800">
          Original prediction: {item.original_sentiment} ·{" "}
          {(item.original_detected_aspects ?? []).join(", ") ||
            "No aspects detected"}
        </p>
      )}
      <div className="grid lg:grid-cols-[220px_1fr] gap-5 mt-5">
        <label className="text-sm font-medium">
          Sentiment
          <select
            disabled={!editable}
            className="block w-full border rounded-lg p-2 mt-2 disabled:bg-cream"
            value={sentiment}
            onChange={(e) =>
              setSentiment(e.target.value as Prediction["sentiment"])
            }
          >
            {sentiments.map((value) => (
              <option key={value}>{value}</option>
            ))}
          </select>
        </label>
        <fieldset disabled={!editable}>
          <legend className="text-sm font-medium mb-2">Detected aspects</legend>
          <div className="flex flex-wrap gap-x-4 gap-y-2">
            {aspects.map((aspect) => (
              <label className="text-xs flex gap-1.5 items-center" key={aspect}>
                <input
                  type="checkbox"
                  checked={selectedAspects.includes(aspect)}
                  onChange={(e) =>
                    setSelectedAspects(
                      e.target.checked
                        ? [...selectedAspects, aspect]
                        : selectedAspects.filter((a) => a !== aspect),
                    )
                  }
                />
                {aspect}
              </label>
            ))}
          </div>
        </fieldset>
      </div>
      {editable && (
        <button
          disabled={busy || !token || !reviewer.trim()}
          onClick={save}
          className="mt-5 rounded-lg bg-leaf text-white px-4 py-2 disabled:opacity-50"
        >
          {busy ? "Saving…" : "Approve / save correction"}
        </button>
      )}
      {error && (
        <p role="alert" className="text-sm text-red-700 mt-3">
          {error}
        </p>
      )}
      {success && (
        <p role="status" className="text-sm text-leaf mt-3">
          {success}
        </p>
      )}
      {!editable && (
        <p className="text-xs muted mt-4">
          Reviewed{" "}
          {item.reviewed_at ? new Date(item.reviewed_at).toLocaleString() : ""}
        </p>
      )}
    </article>
  );
}

export default function ReviewQueue() {
  const [items, setItems] = useState<Prediction[]>([]);
  const [total, setTotal] = useState(0);
  const [location, setLocation] = useState("");
  const [sentiment, setSentiment] = useState("");
  const [minConfidence, setMinConfidence] = useState("");
  const [maxConfidence, setMaxConfidence] = useState("0.70");
  const [status, setStatus] = useState("needs_review");
  const [startDate, setStartDate] = useState("");
  const [endDate, setEndDate] = useState("");
  const [token, setToken] = useState("");
  const [reviewer, setReviewer] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [savedMessage, setSavedMessage] = useState("");

  async function load() {
    setLoading(true);
    setError("");
    const query = new URLSearchParams();
    if (location) query.set("location", location);
    if (sentiment) query.set("sentiment", sentiment);
    if (minConfidence) query.set("confidence_min", minConfidence);
    if (maxConfidence) query.set("confidence_max", maxConfidence);
    if (status) query.set("prediction_status", status);
    if (startDate) query.set("start_date", startDate);
    if (endDate) query.set("end_date", endDate);
    try {
      const result = await getPredictions(
        query.toString(),
        status === "needs_review",
      );
      setItems(result.items);
      setTotal(result.total);
    } catch (e) {
      setError(
        e instanceof Error
          ? e.message
          : "Could not load the human review queue",
      );
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    void load();
  }, [
    location,
    sentiment,
    minConfidence,
    maxConfidence,
    status,
    startDate,
    endDate,
  ]);
  function updateItem(updated: Prediction) {
    if (status === "needs_review" && updated.prediction_status === "reviewed") {
      setItems((current) =>
        current.filter((item) => item.prediction_id !== updated.prediction_id),
      );
      setTotal((current) => Math.max(0, current - 1));
      setSavedMessage(
        "Review saved. The prediction left the unresolved queue; its original model output remains stored.",
      );
      return;
    }
    setItems((current) =>
      current.map((item) =>
        item.prediction_id === updated.prediction_id ? updated : item,
      ),
    );
    setTotal((current) =>
      Math.max(0, current - (status === "needs_review" ? 1 : 0)),
    );
  }

  return (
    <>
      <header className="mb-7">
        <p className="text-sm text-leaf font-semibold mb-2">
          HUMAN IN THE LOOP
        </p>
        <h1 className="text-3xl font-bold">Review queue</h1>
        <p className="muted mt-2">
          Resolve uncertain predictions and keep the original model output for
          audit.
        </p>
      </header>
      <section className="card mb-5">
        <h2 className="font-semibold">Reviewer access</h2>
        <p className="text-xs muted mt-1 mb-4">
          Enter the local review token configured as REVIEW_API_KEY and the
          reviewer name to enable corrections.
        </p>
        <div className="grid sm:grid-cols-2 gap-3">
          <input
            aria-label="Review access token"
            type="password"
            autoComplete="off"
            placeholder="Review token"
            className="border rounded-lg p-2"
            value={token}
            onChange={(e) => setToken(e.target.value)}
          />
          <input
            aria-label="Reviewer name"
            placeholder="Reviewer name"
            className="border rounded-lg p-2"
            value={reviewer}
            onChange={(e) => setReviewer(e.target.value)}
          />
        </div>
      </section>
      <section className="card mb-5">
        <div className="flex flex-wrap items-center gap-3">
          <input
            aria-label="Filter by location"
            placeholder="Location"
            className="border rounded-lg p-2"
            value={location}
            onChange={(e) => setLocation(e.target.value)}
          />
          <select
            aria-label="Filter by sentiment"
            className="border rounded-lg p-2"
            value={sentiment}
            onChange={(e) => setSentiment(e.target.value)}
          >
            <option value="">All sentiments</option>
            {sentiments.map((value) => (
              <option key={value}>{value}</option>
            ))}
          </select>
          <input
            aria-label="Minimum confidence"
            type="number"
            min="0"
            max="1"
            step="0.05"
            placeholder="Min confidence"
            className="border rounded-lg p-2 w-36"
            value={minConfidence}
            onChange={(e) => setMinConfidence(e.target.value)}
          />
          <input
            aria-label="Maximum confidence"
            type="number"
            min="0"
            max="1"
            step="0.05"
            placeholder="Max confidence"
            className="border rounded-lg p-2 w-36"
            value={maxConfidence}
            onChange={(e) => setMaxConfidence(e.target.value)}
          />
          <select
            aria-label="Filter by prediction status"
            className="border rounded-lg p-2"
            value={status}
            onChange={(e) => setStatus(e.target.value)}
          >
            <option value="needs_review">Needs review</option>
            <option value="accepted">Accepted</option>
            <option value="reviewed">Reviewed</option>
            <option value="">Any status</option>
          </select>
          <input
            aria-label="Start date"
            type="date"
            className="border rounded-lg p-2"
            value={startDate}
            onChange={(e) => setStartDate(e.target.value)}
          />
          <input
            aria-label="End date"
            type="date"
            className="border rounded-lg p-2"
            value={endDate}
            onChange={(e) => setEndDate(e.target.value)}
          />
        </div>
      </section>
      {error && (
        <div role="alert" className="card mb-5 text-red-700">
          <p>{error}</p>
          <button className="button-secondary mt-3" onClick={() => void load()}>
            Retry
          </button>
        </div>
      )}
      {savedMessage && (
        <div role="status" className="card mb-5 bg-mint text-leaf">
          {savedMessage}
        </div>
      )}
      {loading ? (
        <div
          role="status"
          aria-label="Loading predictions"
          className="card animate-pulse"
        >
          Loading predictions…
        </div>
      ) : !items.length ? (
        <div className="card muted">
          {status === "needs_review"
            ? "The review queue is clear for these filters."
            : "No predictions match these filters."}
        </div>
      ) : (
        <>
          <p className="text-sm muted mb-3">
            {total} prediction{total === 1 ? "" : "s"} found
          </p>
          <div className="space-y-4">
            {items.map((item) => (
              <ReviewCard
                key={item.prediction_id}
                item={item}
                token={token}
                reviewer={reviewer}
                onSaved={updateItem}
              />
            ))}
          </div>
        </>
      )}
    </>
  );
}
