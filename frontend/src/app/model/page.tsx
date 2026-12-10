"use client";

import { useEffect, useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import {
  getMetrics,
  getModelInfo,
  ModelInfo,
  ModelMetrics,
  retrainModel,
} from "@/lib/api";

const palette = ["#dc766b", "#eab65f", "#3c8c68"];
const metricNames = ["accuracy", "precision", "recall", "f1"] as const;

export default function Model() {
  const [metrics, setMetrics] = useState<ModelMetrics | null>(null);
  const [info, setInfo] = useState<ModelInfo | null>(null);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);

  async function load() {
    setLoading(true);
    setError("");
    try {
      const [newMetrics, newInfo] = await Promise.all([
        getMetrics(),
        getModelInfo(),
      ]);
      setMetrics(newMetrics);
      setInfo(newInfo);
    } catch (e) {
      setError(
        e instanceof Error ? e.message : "Could not load model insights",
      );
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    void load();
  }, []);

  async function retrain() {
    setBusy(true);
    setError("");
    setSuccess("");
    try {
      const result = await retrainModel();
      setMetrics(result);
      setInfo(await getModelInfo());
      setSuccess("Model retrained and its version was recorded.");
    } catch (e) {
      setError(e instanceof Error ? e.message : "Training failed");
    } finally {
      setBusy(false);
    }
  }

  const bands = metrics?.confidence_distribution?.bands;
  const confidenceData = bands
    ? [
        { name: "Low", count: bands.low_confidence_band },
        { name: "Medium", count: bands.medium_confidence_band },
        { name: "High", count: bands.high_confidence_band },
      ]
    : [];

  return (
    <>
      <header className="flex flex-wrap justify-between items-end gap-4 mb-7">
        <div>
          <p className="text-sm text-leaf font-semibold mb-2">
            MODEL PERFORMANCE
          </p>
          <h1 className="text-3xl font-bold">Model insights</h1>
          <p className="muted mt-2">
            Compare the rule baseline with the TF-IDF classifier on held-out
            synthetic reviews.
          </p>
        </div>
        <button
          onClick={retrain}
          disabled={busy}
          className="bg-leaf text-white px-4 py-3 rounded-lg disabled:opacity-50"
        >
          {busy ? "Retraining…" : "Retrain model"}
        </button>
      </header>
      {error && (
        <div role="alert" className="card mb-5 text-red-700">
          <p>{error}</p>
          <button className="button-secondary mt-3" onClick={() => void load()}>
            Retry loading metrics
          </button>
        </div>
      )}
      {success && (
        <div role="status" className="card mb-5 text-leaf bg-mint">
          {success}
        </div>
      )}
      {loading ? (
        <div
          role="status"
          aria-label="Loading model insights"
          className="card animate-pulse h-28"
        >
          Loading model metadata and metrics…
        </div>
      ) : metrics?.available === false || metrics?.accuracy === undefined ? (
        <div className="card muted">
          No model metrics are available yet. Upload reviews, then retrain the
          model.
        </div>
      ) : (
        <>
          <section className="card mb-5">
            <div className="flex flex-wrap justify-between gap-4">
              <div>
                <div className="text-xs uppercase tracking-wide muted">
                  Active model
                </div>
                <h2 className="font-bold text-xl mt-1">
                  {info?.model_name ?? metrics.model_name}
                </h2>
                <p className="text-sm muted mt-1">
                  Version {info?.model_version ?? metrics.model_version}
                </p>
              </div>
              <div className="text-sm">
                <div>
                  <b>Trained:</b>{" "}
                  {info?.training_timestamp
                    ? new Date(info.training_timestamp).toLocaleString()
                    : (metrics.training_timestamp ?? "—")}
                </div>
                <div className="mt-2">
                  <b>Training rows:</b>{" "}
                  {info?.training_dataset_size ??
                    metrics.training_dataset_size ??
                    "—"}
                </div>
              </div>
              <span className="h-fit text-xs bg-mint text-leaf rounded-full px-3 py-2">
                ACTIVE
              </span>
            </div>
          </section>
          <div className="grid sm:grid-cols-2 xl:grid-cols-4 gap-4 mb-5">
            {metricNames.map((key) => (
              <div className="card" key={key}>
                <div className="text-sm muted capitalize">{key}</div>
                <div className="text-2xl font-bold mt-2">
                  {Number(metrics[key]).toFixed(3)}
                </div>
              </div>
            ))}
            <div className="card">
              <div className="text-sm muted">Low-confidence predictions</div>
              <div className="text-2xl font-bold mt-2">
                {metrics.low_confidence_percentage ??
                  metrics.confidence_distribution?.low_confidence_percentage ??
                  0}
                %
              </div>
              <div className="text-xs muted">
                Threshold{" "}
                {Math.round(
                  (metrics.confidence_distribution?.threshold ?? 0.7) * 100,
                )}
                %
              </div>
            </div>
          </div>
          <div className="grid lg:grid-cols-2 gap-5 mb-5">
            <section className="card">
              <h2 className="font-semibold mb-4">Confusion matrix</h2>
              <p className="muted text-xs mb-3">
                Rows: actual · Columns: predicted · Labels:{" "}
                {(metrics.labels ?? []).join(", ")}
              </p>
              <div className="table-wrap">
                <table className="w-full text-sm text-center border-collapse">
                  <thead>
                    <tr>
                      <th className="p-2" />
                      {(metrics.labels ?? []).map((label) => (
                        <th key={label} className="p-2">
                          {label}
                        </th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {(metrics.confusion_matrix ?? []).map((row, i) => (
                      <tr key={metrics.labels?.[i]} className="border-t">
                        <th className="p-2 text-left">{metrics.labels?.[i]}</th>
                        {row.map((value, j) => (
                          <td
                            key={j}
                            className={`p-3 font-semibold ${i === j ? "bg-mint text-leaf" : "bg-red-50 text-red-700"}`}
                          >
                            {value}
                          </td>
                        ))}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </section>
            <section className="card">
              <h2 className="font-semibold mb-4">Confidence distribution</h2>
              {confidenceData.length ? (
                <div className="h-60">
                  <ResponsiveContainer>
                    <BarChart data={confidenceData}>
                      <CartesianGrid strokeDasharray="3 3" vertical={false} />
                      <XAxis dataKey="name" />
                      <YAxis allowDecimals={false} />
                      <Tooltip />
                      <Bar
                        dataKey="count"
                        name="Predictions"
                        radius={[5, 5, 0, 0]}
                      >
                        {confidenceData.map((item, i) => (
                          <Cell key={item.name} fill={palette[i]} />
                        ))}
                      </Bar>
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              ) : (
                <p className="muted">
                  Confidence results will appear after training.
                </p>
              )}
            </section>
          </div>
          <section className="card">
            <h2 className="font-semibold mb-2">Model comparison</h2>
            <p className="text-sm muted mb-4">
              The higher F1 score identifies the better synthetic evaluation
              result. Active model is shown separately.
            </p>
            <p className="text-sm mb-4">
              <b>Better on synthetic evaluation:</b>{" "}
              {metrics.better_model ?? "—"}
              <span className="mx-3 muted">·</span>
              <b>Currently active:</b>{" "}
              {metrics.active_model ?? info?.model_name ?? "—"}
            </p>
            <div className="table-wrap">
              <table className="w-full text-sm text-left">
                <thead>
                  <tr className="text-xs uppercase muted border-b">
                    {[
                      "Model",
                      "Accuracy",
                      "Precision",
                      "Recall",
                      "F1",
                      "Selection",
                    ].map((label) => (
                      <th className="px-3 py-3" key={label}>
                        {label}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {(metrics.model_comparison ?? []).map((model) => (
                    <tr className="border-b" key={String(model.model_name)}>
                      <td className="px-3 py-3 font-medium">
                        {model.model_name}
                      </td>
                      {["accuracy", "precision", "recall", "f1"].map((key) => (
                        <td className="px-3 py-3" key={key}>
                          {Number(model[key] ?? 0).toFixed(3)}
                        </td>
                      ))}
                      <td className="px-3 py-3">
                        {model.model_name === metrics.active_model ? (
                          <span className="text-leaf font-semibold">
                            Active
                          </span>
                        ) : model.model_name === metrics.better_model ? (
                          <span className="text-amber-700 font-semibold">
                            Better F1
                          </span>
                        ) : (
                          "Baseline"
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <p className="text-xs muted mt-4">
              Synthetic-data metrics measure agreement with rating-derived
              labels, not real-world performance.
            </p>
          </section>
        </>
      )}
    </>
  );
}
