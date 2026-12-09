"use client";

import { FormEvent, useEffect, useState } from "react";
import {
  AssistantRequest,
  AssistantResponse,
  AssistantSource,
  getAssistantHealth,
  getLocations,
  getRagEvaluation,
  getServices,
  queryAssistant,
  retrieveAssistant,
  RagEvaluation,
} from "@/lib/api";

const suggestions = [
  "Why did patient satisfaction decline at Ventura?",
  "What are the main wait-time complaints?",
  "Which location has the most scheduling issues?",
  "What evidence supports the latest anomaly?",
  "What are patients saying about insurance?",
];
const aspects = [
  "Wait time",
  "Scheduling",
  "Insurance experience",
  "Staff friendliness",
  "Pain management",
  "Cleanliness",
  "Doctor communication",
];

function percent(value: number | undefined) {
  return value == null ? "—" : `${(value * 100).toFixed(1)}%`;
}

export default function AssistantPage() {
  const [question, setQuestion] = useState("");
  const [location, setLocation] = useState("");
  const [service, setService] = useState("");
  const [aspect, setAspect] = useState("");
  const [sentiment, setSentiment] = useState("");
  const [startDate, setStartDate] = useState("");
  const [endDate, setEndDate] = useState("");
  const [topK, setTopK] = useState(5);
  const [rating, setRating] = useState("");
  const [severity, setSeverity] = useState("");
  const [mode, setMode] = useState<"local" | "llm">("local");
  const [locations, setLocations] = useState<string[]>([]);
  const [services, setServices] = useState<string[]>([]);
  const [response, setResponse] = useState<AssistantResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [details, setDetails] = useState(false);
  const [retrieved, setRetrieved] = useState<AssistantSource[]>([]);
  const [retrievalAt, setRetrievalAt] = useState("");
  const [evaluation, setEvaluation] = useState<RagEvaluation | null>(null);
  const [healthMessage, setHealthMessage] = useState("");

  useEffect(() => {
    let mounted = true;
    void Promise.all([
      getLocations(),
      getServices(),
      getAssistantHealth(),
      getRagEvaluation(),
    ])
      .then(([locationResponse, serviceResponse, health, metrics]) => {
        if (!mounted) return;
        setLocations(locationResponse.items ?? []);
        setServices(serviceResponse.items ?? []);
        setEvaluation(metrics.available ? metrics : null);
        setHealthMessage(
          `${health.review_count} synthetic reviews indexed · ${health.optional_llm_configured ? "Optional LLM configured" : "Local mode ready"}`,
        );
      })
      .catch((reason: unknown) => {
        if (mounted)
          setHealthMessage(
            reason instanceof Error
              ? reason.message
              : "Assistant status is unavailable",
          );
      });
    return () => {
      mounted = false;
    };
  }, []);

  const requestBody = (text: string): AssistantRequest => ({
    question: text,
    ...(location ? { location } : {}),
    ...(service ? { service_type: service } : {}),
    ...(aspect ? { aspect } : {}),
    ...(sentiment
      ? { sentiment: sentiment as "Positive" | "Neutral" | "Negative" }
      : {}),
    ...(rating ? { rating: Number(rating) } : {}),
    ...(severity
      ? { anomaly_severity: severity as "Low" | "Medium" | "High" }
      : {}),
    ...(startDate ? { start_date: startDate } : {}),
    ...(endDate ? { end_date: endDate } : {}),
    top_k: topK,
    mode,
  });

  async function submitQuestion(event?: FormEvent, text = question) {
    event?.preventDefault();
    if (!text.trim()) {
      setError("Enter a management question to search the evidence.");
      return;
    }
    setQuestion(text);
    setLoading(true);
    setError("");
    setResponse(null);
    setRetrieved([]);
    setDetails(false);
    try {
      const result = await queryAssistant(requestBody(text.trim()));
      setResponse(result);
    } catch (reason) {
      setError(
        reason instanceof Error
          ? reason.message
          : "The assistant request failed.",
      );
    } finally {
      setLoading(false);
    }
  }

  async function viewRetrievalDetails() {
    if (!question.trim()) return;
    setDetails(true);
    try {
      const result = await retrieveAssistant(requestBody(question.trim()));
      setRetrieved(result.sources);
      setRetrievalAt(result.generated_at);
    } catch (reason) {
      setError(
        reason instanceof Error
          ? reason.message
          : "Retrieval details are unavailable.",
      );
    }
  }

  function clearConversation() {
    setQuestion("");
    setResponse(null);
    setRetrieved([]);
    setError("");
    setDetails(false);
  }

  return (
    <>
      <header className="mb-7">
        <p className="eyebrow">Evidence-grounded management support</p>
        <h1 className="text-3xl font-bold">AI Assistant</h1>
        <p className="muted mt-2 max-w-3xl">
          Ask about operational feedback, review themes, locations, services,
          and anomaly alerts. Answers cite synthetic evidence and do not provide
          medical advice.
        </p>
        {healthMessage && (
          <p className="text-xs muted mt-2" role="status">
            {healthMessage}
          </p>
        )}
      </header>

      <div className="grid 2xl:grid-cols-[minmax(0,1fr)_310px] gap-6">
        <section className="space-y-5">
          <section className="card">
            <div className="flex justify-between items-center gap-3 mb-4">
              <h2 className="font-semibold">Ask a question</h2>
              <button
                onClick={clearConversation}
                className="text-sm underline muted"
              >
                Clear conversation
              </button>
            </div>
            <form
              onSubmit={(event) => void submitQuestion(event)}
              className="space-y-3"
            >
              <label htmlFor="assistant-question" className="sr-only">
                Management question
              </label>
              <textarea
                id="assistant-question"
                value={question}
                onChange={(event) => setQuestion(event.target.value)}
                maxLength={1200}
                rows={3}
                placeholder="Ask about patient-experience feedback…"
                className="w-full rounded-xl border border-[#d9e2dc] bg-white p-3 text-sm focus:outline-none focus:ring-2 focus:ring-leaf"
              />
              <div className="flex flex-wrap items-center justify-between gap-3">
                <label className="text-sm muted">
                  Answer mode
                  <select
                    value={mode}
                    onChange={(event) =>
                      setMode(event.target.value as "local" | "llm")
                    }
                    className="ml-2 rounded-lg border p-2 text-sm text-ink"
                  >
                    <option value="local">Local, deterministic</option>
                    <option value="llm">Optional configured LLM</option>
                  </select>
                </label>
                <button
                  disabled={loading}
                  className="rounded-lg bg-leaf px-5 py-2.5 text-sm font-semibold text-white disabled:opacity-50"
                >
                  {loading ? "Searching evidence…" : "Ask assistant"}
                </button>
              </div>
            </form>
            {loading && (
              <p role="status" className="mt-3 text-sm muted">
                Retrieving reviews and operational evidence…
              </p>
            )}
            {error && (
              <div
                role="alert"
                className="mt-4 rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-800"
              >
                {error}
              </div>
            )}
            {!response && !loading && !error && (
              <div className="mt-5">
                <p className="text-sm font-medium mb-2">Suggested questions</p>
                <div className="flex flex-wrap gap-2">
                  {suggestions.map((item) => (
                    <button
                      key={item}
                      onClick={() => void submitQuestion(undefined, item)}
                      className="rounded-full border border-[#dce5df] px-3 py-2 text-left text-xs hover:bg-cream"
                    >
                      {item}
                    </button>
                  ))}
                </div>
              </div>
            )}
          </section>

          {!response && !loading && !error && (
            <section className="card text-center py-10">
              <p className="text-lg font-semibold">
                Your evidence-backed answer will appear here
              </p>
              <p className="muted mt-2 text-sm">
                Choose a suggested question or ask about synthetic operational
                feedback.
              </p>
            </section>
          )}

          {response && (
            <>
              <section className="card" aria-live="polite">
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div>
                    <p className="eyebrow">Answer</p>
                    <h2 className="text-lg font-semibold">
                      {response.question}
                    </h2>
                  </div>
                  <span
                    className={`rounded-full px-3 py-1 text-xs font-semibold ${response.safety_flag ? "bg-red-100 text-red-800" : response.confidence === "high" ? "bg-green-100 text-green-800" : response.confidence === "medium" ? "bg-yellow-100 text-yellow-800" : response.confidence === "low" ? "bg-orange-100 text-orange-800" : "bg-slate-100 text-slate-700"}`}
                  >
                    {response.safety_flag
                      ? "Safety redirect"
                      : `${response.confidence} confidence`}
                  </span>
                </div>
                <p className="mt-4 whitespace-pre-wrap leading-7">
                  {response.answer}
                </p>
                <div className="mt-4 flex flex-wrap gap-x-5 gap-y-2 text-xs muted">
                  <span>Mode: {response.answer_mode.replaceAll("_", " ")}</span>
                  <span>Evidence: {response.evidence_count}</span>
                  <span>
                    Generated:{" "}
                    {new Date(response.generated_at).toLocaleString()}
                  </span>
                </div>
                {response.safety_flag && (
                  <p className="mt-4 rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-800">
                    Clinical safety boundary: consult a qualified dental
                    professional for medical questions.
                  </p>
                )}
                {response.limitations.length > 0 && (
                  <div className="mt-4 rounded-lg bg-cream p-3">
                    <h3 className="font-semibold text-sm">Limitations</h3>
                    <ul className="list-disc pl-5 text-sm muted mt-1">
                      {response.limitations.map((item) => (
                        <li key={item}>{item}</li>
                      ))}
                    </ul>
                  </div>
                )}
                {!response.safety_flag && (
                  <button
                    onClick={() => void viewRetrievalDetails()}
                    className="mt-4 rounded-lg border border-[#cbd8d0] px-4 py-2 text-sm font-medium hover:bg-cream"
                  >
                    View Retrieval Details
                  </button>
                )}
              </section>
              {response.sources.length === 0 && !response.safety_flag && (
                <section
                  role="status"
                  className="card border border-yellow-200 bg-yellow-50 text-sm"
                >
                  No supporting evidence was retrieved. The assistant cannot
                  make a specific finding from this dataset.
                </section>
              )}
              {response.sources.length > 0 && (
                <section className="card">
                  <h2 className="font-semibold mb-3">
                    Supporting evidence ({response.sources.length})
                  </h2>
                  <EvidenceList sources={response.sources} />
                </section>
              )}
              {details && (
                <section className="card">
                  <h2 className="font-semibold">Retrieval details</h2>
                  <p className="text-xs muted mt-1">
                    TF-IDF and cosine similarity · filters and date context
                    follow the question · retrieved{" "}
                    {retrievalAt
                      ? new Date(retrievalAt).toLocaleString()
                      : "just now"}
                  </p>
                  <p className="text-xs muted mt-1">
                    Answer generation:{" "}
                    {response.answer_mode.replaceAll("_", " ")}
                  </p>
                  <EvidenceList sources={retrieved} showScore />
                  <pre className="mt-3 overflow-x-auto rounded-lg bg-cream p-3 text-xs">
                    {JSON.stringify(response.filters_used, null, 2)}
                  </pre>
                </section>
              )}
            </>
          )}
        </section>

        <aside className="space-y-5">
          <section className="card">
            <h2 className="font-semibold mb-4">Evidence filters</h2>
            <div className="space-y-3 text-sm">
              <label className="block">
                Location
                <select
                  value={location}
                  onChange={(event) => setLocation(event.target.value)}
                  className="mt-1 w-full rounded-lg border p-2"
                >
                  <option value="">All locations</option>
                  {locations.map((item) => (
                    <option key={item}>{item}</option>
                  ))}
                </select>
              </label>
              <label className="block">
                Service type
                <select
                  value={service}
                  onChange={(event) => setService(event.target.value)}
                  className="mt-1 w-full rounded-lg border p-2"
                >
                  <option value="">All services</option>
                  {services.map((item) => (
                    <option key={item}>{item}</option>
                  ))}
                </select>
              </label>
              <label className="block">
                Aspect
                <select
                  value={aspect}
                  onChange={(event) => setAspect(event.target.value)}
                  className="mt-1 w-full rounded-lg border p-2"
                >
                  <option value="">All aspects</option>
                  {aspects.map((item) => (
                    <option key={item}>{item}</option>
                  ))}
                </select>
              </label>
              <label className="block">
                Sentiment
                <select
                  value={sentiment}
                  onChange={(event) => setSentiment(event.target.value)}
                  className="mt-1 w-full rounded-lg border p-2"
                >
                  <option value="">All sentiments</option>
                  <option>Positive</option>
                  <option>Neutral</option>
                  <option>Negative</option>
                </select>
              </label>
              <label className="block">
                Rating
                <select
                  value={rating}
                  onChange={(event) => setRating(event.target.value)}
                  className="mt-1 w-full rounded-lg border p-2"
                >
                  <option value="">Any rating</option>
                  {[1, 2, 3, 4, 5].map((value) => (
                    <option key={value} value={value}>
                      {value} / 5
                    </option>
                  ))}
                </select>
              </label>
              <label className="block">
                Anomaly severity
                <select
                  value={severity}
                  onChange={(event) => setSeverity(event.target.value)}
                  className="mt-1 w-full rounded-lg border p-2"
                >
                  <option value="">Any severity</option>
                  <option>High</option>
                  <option>Medium</option>
                  <option>Low</option>
                </select>
              </label>
              <div className="grid grid-cols-2 gap-2">
                <label>
                  From
                  <input
                    type="date"
                    value={startDate}
                    onChange={(event) => setStartDate(event.target.value)}
                    className="mt-1 w-full rounded-lg border p-2"
                  />
                </label>
                <label>
                  To
                  <input
                    type="date"
                    value={endDate}
                    onChange={(event) => setEndDate(event.target.value)}
                    className="mt-1 w-full rounded-lg border p-2"
                  />
                </label>
              </div>
              <label className="block">
                Top results
                <select
                  value={topK}
                  onChange={(event) => setTopK(Number(event.target.value))}
                  className="mt-1 w-full rounded-lg border p-2"
                >
                  {[3, 5, 10, 15, 20].map((count) => (
                    <option key={count} value={count}>
                      {count}
                    </option>
                  ))}
                </select>
              </label>
            </div>
          </section>
          <section className="card">
            <p className="eyebrow">RAG evaluation</p>
            <h2 className="font-semibold">Synthetic question set</h2>
            {evaluation ? (
              <div className="mt-3 grid grid-cols-2 gap-3 text-sm">
                {[
                  [
                    "Dataset",
                    `${evaluation.evaluation_dataset_size ?? 0} questions`,
                  ],
                  ["Precision@k", percent(evaluation.retrieval_precision_at_k)],
                  ["Recall@k", percent(evaluation.retrieval_recall_at_k)],
                  ["Evidence coverage", percent(evaluation.evidence_coverage)],
                  [
                    "Unsupported answers",
                    percent(evaluation.unsupported_answer_rate),
                  ],
                  [
                    "Safety accuracy",
                    percent(evaluation.safety_refusal_accuracy),
                  ],
                ].map(([label, value]) => (
                  <div key={label} className="rounded-lg bg-cream p-3">
                    <p className="muted text-xs">{label}</p>
                    <b>{value}</b>
                  </div>
                ))}
              </div>
            ) : (
              <p className="muted mt-2 text-sm">
                Evaluation results will appear after running{" "}
                <code>backend/scripts/evaluate_rag.py</code>.
              </p>
            )}
            <p className="muted text-xs mt-3">
              Synthetic evaluation scores do not estimate performance on real
              reviews.
            </p>
          </section>
          <p className="rounded-xl bg-mint p-4 text-xs leading-5 text-[#466754]">
            Review text is treated as untrusted data. Similarity does not prove
            causation. The assistant supports operational feedback analysis only
            and does not diagnose patients or recommend treatment.
          </p>
        </aside>
      </div>
    </>
  );
}

function EvidenceList({
  sources,
  showScore = false,
}: {
  sources: AssistantSource[];
  showScore?: boolean;
}) {
  if (!sources.length)
    return (
      <p className="muted mt-3 text-sm">No source documents were retrieved.</p>
    );
  return (
    <ul className="mt-4 space-y-3">
      {sources.map((source) => (
        <li
          key={`${source.source_type}:${source.source_id}`}
          className="rounded-xl border border-[#e4eae6] p-4"
        >
          <div className="flex flex-wrap justify-between gap-2">
            <div>
              <span className="text-xs font-semibold uppercase tracking-wide text-leaf">
                {source.source_type.replace("_", " ")}
              </span>
              <span className="ml-2 text-xs muted">
                {source.review_id ?? source.source_id}
              </span>
            </div>
            {showScore && (
              <span className="text-xs muted">
                Similarity {source.similarity_score.toFixed(3)}
              </span>
            )}
          </div>
          <p className="mt-2 text-sm leading-6">{source.review_text}</p>
          <div className="mt-2 flex flex-wrap gap-x-4 gap-y-1 text-xs muted">
            <span>{source.location ?? "Location unavailable"}</span>
            <span>{source.service_type ?? "Service unavailable"}</span>
            <span>{source.review_date ?? "Date unavailable"}</span>
            {source.sentiment && <span>{source.sentiment}</span>}
            {source.rating != null && <span>Rating {source.rating}/5</span>}
            {source.aspect && <span>{source.aspect}</span>}
          </div>
          {source.source_type === "review" && (
            <a
              className="mt-2 inline-block text-xs underline text-leaf"
              href={`/reviews?review_id=${encodeURIComponent(source.review_id ?? source.source_id)}`}
            >
              Open review details
            </a>
          )}
        </li>
      ))}
    </ul>
  );
}
