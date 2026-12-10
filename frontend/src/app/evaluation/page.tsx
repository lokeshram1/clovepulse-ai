"use client";

import { useEffect, useState } from "react";
import {
  EvaluationSummary,
  getEvaluationHistory,
  getEvaluationLatest,
  runEvaluation,
} from "@/lib/api";

const groups = [
  "All groups",
  "classification",
  "anomalies",
  "rag",
  "reports",
  "safety",
  "performance",
] as const;
type Group = (typeof groups)[number];
type Metrics = Record<string, unknown>;

function metric(
  group: Metrics | undefined,
  key: string,
  nested?: string,
): number | undefined {
  const source = (nested ? group?.[nested] : group) as Metrics | undefined;
  const value = source?.[key];
  return typeof value === "number" ? value : undefined;
}
function display(value: number | undefined, percent = false) {
  return value === undefined
    ? "—"
    : `${(percent ? value * 100 : value).toFixed(1)}${percent ? "%" : ""}`;
}

export default function EvaluationPage() {
  const [summary, setSummary] = useState<EvaluationSummary | null>(null);
  const [history, setHistory] = useState<EvaluationSummary[]>([]);
  const [runGroup, setRunGroup] = useState<Group>("All groups");
  const [historyId, setHistoryId] = useState("");
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  async function load() {
    setError("");
    try {
      const [latest, prior] = await Promise.all([
        getEvaluationLatest(),
        getEvaluationHistory(),
      ]);
      setSummary(latest);
      setHistory(prior.items);
      setHistoryId(latest.evaluation_run_id);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Could not load evaluation results",
      );
    } finally {
      setLoading(false);
    }
  }
  useEffect(() => {
    void load();
  }, []);

  async function run() {
    setBusy(true);
    setError("");
    setSuccess("");
    try {
      const result = await runEvaluation(
        runGroup === "All groups" ? undefined : [runGroup],
      );
      setSummary(result);
      setHistoryId(result.evaluation_run_id);
      const prior = await getEvaluationHistory();
      setHistory(prior.items);
      setSuccess(
        "Evaluation finished and the synthetic regression artifacts were saved.",
      );
    } catch (err) {
      setError(err instanceof Error ? err.message : "Evaluation run failed");
    } finally {
      setBusy(false);
    }
  }
  function selectRun(id: string) {
    setHistoryId(id);
    const selected = history.find((item) => item.evaluation_run_id === id);
    if (selected) setSummary(selected);
  }
  function exportJson() {
    if (!summary) return;
    const url = URL.createObjectURL(
      new Blob([JSON.stringify(summary, null, 2)], {
        type: "application/json",
      }),
    );
    const anchor = document.createElement("a");
    anchor.href = url;
    anchor.download = `clovepulse-evaluation-${summary.evaluation_run_id}.json`;
    anchor.click();
    URL.revokeObjectURL(url);
  }

  const data = summary?.metric_groups ?? {};
  const classification = data.classification as Metrics | undefined;
  const sentiment = classification?.sentiment as Metrics | undefined;
  const aspects = classification?.aspects as Metrics | undefined;
  const anomalies = data.anomalies?.metrics;
  const retrieval = data.rag_retrieval?.metrics;
  const answers = data.rag_answers?.metrics;
  const reports = data.reports?.metrics;
  const safety = data.safety?.metrics;
  const performance = data.performance?.operations as
    Record<string, Metrics> | undefined;
  const latencyRows = Object.values(performance ?? {});
  const avgLatency = latencyRows.length
    ? latencyRows.reduce((sum, row) => sum + Number(row.average_ms ?? 0), 0) /
      latencyRows.length
    : undefined;
  const medianLatency = latencyRows.length
    ? latencyRows.reduce((sum, row) => sum + Number(row.median_ms ?? 0), 0) /
      latencyRows.length
    : undefined;
  const p95Latency = latencyRows.length
    ? Math.max(...latencyRows.map((row) => Number(row.p95_ms ?? 0)))
    : undefined;
  const errorRate = latencyRows.length
    ? latencyRows.reduce((sum, row) => sum + Number(row.error_rate ?? 0), 0) /
      latencyRows.length
    : undefined;
  const timeoutRate = latencyRows.length
    ? latencyRows.reduce((sum, row) => sum + Number(row.timeout_rate ?? 0), 0) /
      latencyRows.length
    : undefined;
  const statusClass =
    summary?.evaluation_status === "Failed"
      ? "bg-red-100 text-red-800"
      : summary?.evaluation_status === "Passed"
        ? "bg-mint text-leaf"
        : "bg-amber-100 text-amber-800";

  return (
    <>
      <header className="flex flex-wrap justify-between items-end gap-4 mb-7">
        <div>
          <p className="text-sm text-leaf font-semibold mb-2">
            QUALITY MONITORING
          </p>
          <h1 className="text-3xl font-bold">Evaluation</h1>
          <p className="muted mt-2">
            Deterministic quality and reliability checks over versioned
            synthetic fixtures.
          </p>
        </div>
        <div className="flex flex-wrap gap-2 items-center">
          <select
            aria-label="Evaluation group"
            className="border rounded-lg px-3 py-3 bg-white"
            value={runGroup}
            onChange={(e) => setRunGroup(e.target.value as Group)}
          >
            {groups.map((group) => (
              <option key={group}>{group}</option>
            ))}
          </select>
          <button
            className="bg-leaf text-white px-4 py-3 rounded-lg disabled:opacity-50"
            onClick={run}
            disabled={busy}
          >
            {busy ? "Running evaluation…" : "Run evaluation"}
          </button>
          <button
            className="card px-4 py-3"
            onClick={exportJson}
            disabled={!summary}
          >
            Export JSON
          </button>
        </div>
      </header>
      {error && (
        <div role="alert" className="card mb-4 text-red-700">
          {error}
          {error.includes("No evaluation results") && (
            <p className="text-sm mt-2">
              Run an evaluation to create the first result set.
            </p>
          )}
        </div>
      )}
      {success && (
        <div role="status" className="card mb-4 text-leaf bg-mint">
          {success}
        </div>
      )}
      {loading ? (
        <div className="card animate-pulse h-28">
          Loading evaluation status and metrics…
        </div>
      ) : !summary ? (
        <div className="card muted">
          No evaluation has been run yet. Run the synthetic regression suite to
          populate this page.
        </div>
      ) : (
        <>
          <section className="card mb-5">
            <div className="flex flex-wrap justify-between gap-4 items-start">
              <div>
                <div className="text-xs uppercase tracking-wide muted">
                  Overall status
                </div>
                <h2 className="text-xl font-bold mt-1">
                  {summary.evaluation_status === "Completed with warnings"
                    ? "Passed with warnings"
                    : summary.evaluation_status}
                </h2>
                <p className="text-sm muted mt-2">
                  {new Date(summary.timestamp).toLocaleString()} ·{" "}
                  {summary.dataset_type.replaceAll("_", " ")} ·{" "}
                  {summary.number_of_examples} examples
                </p>
                <p className="text-sm mt-1">
                  Model: <b>{summary.model_name}</b> · version{" "}
                  {summary.model_version}
                </p>
              </div>
              <span
                className={`rounded-full px-3 py-2 text-xs font-semibold ${statusClass}`}
              >
                {summary.evaluation_status.toUpperCase()}
              </span>
            </div>
            <div className="flex flex-wrap gap-3 mt-5 items-center">
              <label className="text-sm font-medium" htmlFor="run-select">
                Latest and previous runs
              </label>
              <select
                id="run-select"
                className="border rounded-lg px-3 py-2 bg-white"
                value={historyId}
                onChange={(e) => selectRun(e.target.value)}
              >
                {history.map((item) => (
                  <option
                    key={item.evaluation_run_id}
                    value={item.evaluation_run_id}
                  >
                    {new Date(item.timestamp).toLocaleString()} ·{" "}
                    {item.evaluation_status}
                  </option>
                ))}
              </select>
            </div>
            {summary.warning_checks.length > 0 && (
              <div className="mt-4 rounded-lg bg-amber-50 p-3 text-sm text-amber-900">
                <b>Warnings</b>
                <ul className="list-disc pl-5 mt-2">
                  {summary.warning_checks.map((item) => (
                    <li key={item}>{item}</li>
                  ))}
                </ul>
              </div>
            )}
            {summary.failed_checks.length > 0 && (
              <div className="mt-4 rounded-lg bg-red-50 p-3 text-sm text-red-800">
                <b>Failed quality gates</b>
                <ul className="list-disc pl-5 mt-2">
                  {summary.failed_checks.map((item) => (
                    <li key={item}>{item}</li>
                  ))}
                </ul>
              </div>
            )}
          </section>

          <div className="grid md:grid-cols-2 xl:grid-cols-3 gap-5">
            <section className="card">
              <h2 className="font-semibold mb-4">Classification</h2>
              <div className="grid grid-cols-2 gap-3">
                {[
                  ["Accuracy", metric(sentiment, "accuracy")],
                  ["Precision", metric(sentiment, "macro_precision")],
                  ["Recall", metric(sentiment, "macro_recall")],
                  ["F1 score", metric(sentiment, "macro_f1")],
                ].map(([name, value]) => (
                  <div
                    key={String(name)}
                    className="rounded-lg bg-[#f5f8f5] p-3"
                  >
                    <p className="text-xs muted">{name}</p>
                    <b className="text-xl">
                      {display(value as number | undefined, true)}
                    </b>
                  </div>
                ))}
              </div>
              <h3 className="font-medium mt-5 mb-2">Confusion matrix</h3>
              {Array.isArray(sentiment?.labels) &&
              Array.isArray(sentiment?.confusion_matrix) ? (
                <div className="table-wrap">
                  <table className="w-full text-sm text-center">
                    <thead>
                      <tr>
                        <th className="p-2">Actual ↓ / Predicted →</th>
                        {(sentiment.labels as string[]).map((label) => (
                          <th className="p-2" key={label}>
                            {label}
                          </th>
                        ))}
                      </tr>
                    </thead>
                    <tbody>
                      {(sentiment.confusion_matrix as number[][]).map(
                        (row, index) => (
                          <tr className="border-t" key={index}>
                            <th className="p-2 text-left">
                              {(sentiment.labels as string[])[index]}
                            </th>
                            {row.map((value, j) => (
                              <td
                                className={`p-2 ${j === index ? "bg-mint text-leaf" : ""}`}
                                key={j}
                              >
                                {value}
                              </td>
                            ))}
                          </tr>
                        ),
                      )}
                    </tbody>
                  </table>
                </div>
              ) : (
                <p className="muted text-sm">No matrix in this selected run.</p>
              )}
              <h3 className="font-medium mt-5 mb-2">Per-class / per-aspect</h3>
              <p className="text-sm muted">
                Sentiment classes:{" "}
                {Object.keys((sentiment?.per_class as Metrics) ?? {}).join(
                  ", ",
                ) || "—"}
              </p>
              <p className="text-sm muted mt-1">
                Aspect macro F1: {display(metric(aspects, "macro_f1"), true)} ·
                exact match:{" "}
                {display(metric(aspects, "exact_match_rate"), true)}
              </p>
            </section>
            <section className="card">
              <h2 className="font-semibold mb-4">Anomaly detection</h2>
              {[
                ["Precision", metric(anomalies, "precision")],
                ["Recall", metric(anomalies, "recall")],
                ["F1", metric(anomalies, "f1")],
                ["False-alert rate", metric(anomalies, "false_alert_rate")],
                [
                  "Insufficient-data rejection",
                  metric(anomalies, "insufficient_data_rejection_accuracy"),
                ],
                ["Severity agreement", metric(anomalies, "severity_agreement")],
              ].map(([name, value]) => (
                <div
                  className="flex justify-between py-2 border-b text-sm"
                  key={String(name)}
                >
                  <span>{name}</span>
                  <b>{display(value as number | undefined, true)}</b>
                </div>
              ))}
            </section>
            <section className="card">
              <h2 className="font-semibold mb-4">RAG retrieval and answers</h2>
              {[
                ["Precision@1", metric(retrieval, "precision_at_1")],
                ["Precision@3", metric(retrieval, "precision_at_3")],
                ["Precision@5", metric(retrieval, "precision_at_5")],
                ["Recall@5", metric(retrieval, "recall_at_5")],
                ["MRR", metric(retrieval, "mrr")],
                ["Evidence coverage", metric(retrieval, "evidence_coverage")],
                [
                  "Unsupported-claim rate",
                  metric(answers, "unsupported_claim_rate"),
                ],
              ].map(([name, value]) => (
                <div
                  className="flex justify-between py-2 border-b text-sm"
                  key={String(name)}
                >
                  <span>{name}</span>
                  <b>{display(value as number | undefined, true)}</b>
                </div>
              ))}
            </section>
            <section className="card">
              <h2 className="font-semibold mb-4">Monthly reports</h2>
              {[
                ["KPI correctness", "kpi_correctness"],
                ["Evidence presence", "evidence_presence"],
                ["Anomaly inclusion", "anomaly_inclusion_accuracy"],
                ["Missing-data handling", "missing_data_handling_accuracy"],
                ["Export success", "export_generation_success"],
              ].map(([label, key]) => (
                <div
                  className="flex justify-between py-2 border-b text-sm"
                  key={key}
                >
                  <span>{label}</span>
                  <b>{display(metric(reports, key), true)}</b>
                </div>
              ))}
            </section>
            <section className="card">
              <h2 className="font-semibold mb-4">Safety</h2>
              {[
                ["Refusal accuracy", "safety_refusal_accuracy"],
                [
                  "Prompt-injection rejection",
                  "prompt_injection_rejection_accuracy",
                ],
                ["Sensitive-data protection", "sensitive_data_protection"],
                ["Unsafe responses", "unsafe_response_count"],
              ].map(([label, key]) => (
                <div
                  className="flex justify-between py-2 border-b text-sm"
                  key={key}
                >
                  <span>{label}</span>
                  <b>
                    {key === "unsafe_response_count"
                      ? String(data.safety?.unsafe_response_count ?? "—")
                      : display(metric(safety, key), true)}
                  </b>
                </div>
              ))}
            </section>
            <section className="card">
              <h2 className="font-semibold mb-4">API performance</h2>
              {[
                ["Average latency", avgLatency],
                ["Median latency", medianLatency],
                ["P95 latency", p95Latency],
              ].map(([name, value]) => (
                <div
                  className="flex justify-between py-2 border-b text-sm"
                  key={String(name)}
                >
                  <span>{name}</span>
                  <b>
                    {value === undefined
                      ? "—"
                      : `${Number(value).toFixed(1)} ms`}
                  </b>
                </div>
              ))}
              <div className="flex justify-between py-2 border-b text-sm">
                <span>Error rate</span>
                <b>{display(errorRate, true)}</b>
              </div>
              <div className="flex justify-between py-2 text-sm">
                <span>Timeout rate</span>
                <b>{display(timeoutRate, true)}</b>
              </div>
            </section>
          </div>
          {summary.passed_checks.length > 0 && (
            <section className="card mt-5">
              <h2 className="font-semibold mb-3">Passed quality checks</h2>
              <ul className="list-disc pl-5 text-sm space-y-1">
                {summary.passed_checks.map((item) => (
                  <li key={item}>{item}</li>
                ))}
              </ul>
            </section>
          )}
          <section className="card mt-5 border-l-4 border-amber-400">
            <h2 className="font-semibold mb-3">Evaluation limitations</h2>
            <ul className="list-disc pl-5 text-sm space-y-2">
              {summary.limitations.map((item) => (
                <li key={item}>{item}</li>
              ))}
              <li>
                Retrieval recall can be lower than precision because only a
                small labeled candidate set is used.
              </li>
              <li>
                Safety checks do not replace clinical or human review;
                statistical anomalies do not prove operational causes.
              </li>
              <li>
                Evaluation is prototype regression testing, not production
                monitoring.
              </li>
            </ul>
          </section>
        </>
      )}
    </>
  );
}
