"use client";

import { FormEvent, useEffect, useMemo, useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import {
  generateMonthlyReport,
  getLocations,
  getReportMonths,
  getServices,
  MonthlyReport,
  reportDownloadUrl,
} from "@/lib/api";

const number = (value: number | null | undefined, digits = 1) =>
  value == null ? "—" : value.toFixed(digits);

export default function ReportsPage() {
  const [months, setMonths] = useState<string[]>([]);
  const [locations, setLocations] = useState<string[]>([]);
  const [services, setServices] = useState<string[]>([]);
  const [month, setMonth] = useState("");
  const [location, setLocation] = useState("");
  const [service, setService] = useState("");
  const [mode, setMode] = useState<"local" | "llm">("local");
  const [report, setReport] = useState<MonthlyReport | null>(null);
  const [loadingOptions, setLoadingOptions] = useState(true);
  const [optionsError, setOptionsError] = useState("");
  const [optionsAttempt, setOptionsAttempt] = useState(0);
  const [generating, setGenerating] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  useEffect(() => {
    let live = true;
    setLoadingOptions(true);
    setOptionsError("");
    setError("");
    void Promise.all([getReportMonths(), getLocations(), getServices()])
      .then(([monthResult, locationResult, serviceResult]) => {
        if (!live) return;
        setMonths(monthResult.items);
        setLocations(locationResult.items);
        setServices(serviceResult.items);
        setMonth(monthResult.items[0] ?? "");
      })
      .catch((reason: unknown) => {
        if (live) {
          const message =
            reason instanceof Error
              ? reason.message
              : "Report options could not be loaded.";
          setOptionsError(message);
        }
      })
      .finally(() => {
        if (live) setLoadingOptions(false);
      });
    return () => {
      live = false;
    };
  }, [optionsAttempt]);

  const filterQuery = useMemo(() => {
    const query = new URLSearchParams();
    if (location) query.set("location", location);
    if (service) query.set("service_type", service);
    return query.toString();
  }, [location, service]);

  async function generate(event: FormEvent) {
    event.preventDefault();
    if (!month) {
      setError("Select a reporting month.");
      return;
    }
    setGenerating(true);
    setError("");
    setSuccess("");
    setReport(null);
    try {
      const created = await generateMonthlyReport({
        report_month: month,
        ...(location ? { location } : {}),
        ...(service ? { service_type: service } : {}),
        generation_mode: mode,
        include_evidence: true,
        evidence_limit: 40,
      });
      setReport(created);
      setSuccess(
        `Report ${created.report_id} generated and saved as JSON and HTML.`,
      );
    } catch (reason) {
      setError(
        reason instanceof Error
          ? reason.message
          : "Monthly report generation failed.",
      );
    } finally {
      setGenerating(false);
    }
  }

  const downloadQuery = filterQuery;
  const sentimentData = (report?.chart_data.sentiment ?? []) as Array<{
    period: string;
    positive: number | null;
    neutral: number | null;
    negative: number | null;
  }>;
  const volumeData = (report?.chart_data.review_volume ?? []) as Array<{
    period: string;
    reviews: number;
  }>;
  const aspectData = [
    ...(report?.top_positive_themes ?? []).map((theme) => ({
      aspect: theme.aspect,
      Positive: theme.review_count,
      Negative: 0,
    })),
    ...(report?.top_negative_themes ?? []).map((theme) => ({
      aspect: theme.aspect,
      Positive: 0,
      Negative: theme.review_count,
    })),
  ];

  return (
    <>
      <header className="mb-7">
        <p className="eyebrow">Operational review intelligence</p>
        <h1 className="text-3xl font-bold">Monthly Reports</h1>
        <p className="muted mt-2 max-w-3xl">
          Generate an evidence-backed management report from synthetic reviews,
          monthly metrics, and anomaly alerts. Findings are observations for
          human review, not confirmed causes.
        </p>
      </header>

      <form onSubmit={(event) => void generate(event)} className="card mb-6">
        <h2 className="font-semibold mb-4">Report controls</h2>
        {optionsError ? (
          <div
            role="alert"
            className="rounded-lg bg-red-50 p-3 text-sm text-red-800"
          >
            <p>{optionsError}</p>
            <button
              type="button"
              className="button-secondary mt-3"
              onClick={() => setOptionsAttempt((attempt) => attempt + 1)}
            >
              Retry loading report options
            </button>
          </div>
        ) : loadingOptions ? (
          <p role="status" className="muted text-sm">
            Loading available months and filters…
          </p>
        ) : months.length === 0 ? (
          <p className="muted text-sm">
            No reportable months yet. Add synthetic reviews to create a monthly
            report.
          </p>
        ) : (
          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-5 items-end">
            <label className="text-sm">
              Reporting month
              <select
                value={month}
                onChange={(event) => setMonth(event.target.value)}
                className="mt-1 w-full rounded-lg border p-2"
              >
                {months.map((value) => (
                  <option key={value}>{value}</option>
                ))}
              </select>
            </label>
            <label className="text-sm">
              Location
              <select
                value={location}
                onChange={(event) => setLocation(event.target.value)}
                className="mt-1 w-full rounded-lg border p-2"
              >
                <option value="">All locations</option>
                {locations.map((value) => (
                  <option key={value}>{value}</option>
                ))}
              </select>
            </label>
            <label className="text-sm">
              Service
              <select
                value={service}
                onChange={(event) => setService(event.target.value)}
                className="mt-1 w-full rounded-lg border p-2"
              >
                <option value="">All services</option>
                {services.map((value) => (
                  <option key={value}>{value}</option>
                ))}
              </select>
            </label>
            <label className="text-sm">
              Summary generation
              <select
                value={mode}
                onChange={(event) =>
                  setMode(event.target.value as "local" | "llm")
                }
                className="mt-1 w-full rounded-lg border p-2"
              >
                <option value="local">Local and deterministic</option>
                <option value="llm">Optional configured LLM</option>
              </select>
            </label>
            <button
              disabled={generating || !month}
              className="rounded-lg bg-leaf px-4 py-2.5 text-sm font-semibold text-white disabled:opacity-50"
            >
              {generating ? "Generating report…" : "Generate report"}
            </button>
          </div>
        )}
        {generating && (
          <p role="status" className="mt-3 text-sm muted">
            Aggregating monthly metrics and preparing cited evidence…
          </p>
        )}
        {error && (
          <p
            role="alert"
            className="mt-4 rounded-lg bg-red-50 p-3 text-sm text-red-800"
          >
            {error}
          </p>
        )}
        {success && (
          <p
            role="status"
            className="mt-4 rounded-lg bg-green-50 p-3 text-sm text-green-800"
          >
            {success}
          </p>
        )}
      </form>

      {!report && !generating && !error && (
        <section className="card py-10 text-center">
          <h2 className="font-semibold">
            Choose a month to generate a management report
          </h2>
          <p className="muted mt-2 text-sm">
            Reports include comparisons, operational themes, anomaly alerts, and
            source review IDs.
          </p>
        </section>
      )}

      {report && (
        <div className="space-y-6">
          <section className="card flex flex-wrap items-center justify-between gap-4">
            <div>
              <div className="flex flex-wrap gap-2 items-center">
                <h2 className="text-xl font-bold">
                  {report.report_month} Management Report
                </h2>
                <span className="rounded-full bg-mint px-3 py-1 text-xs font-semibold text-[#315c42]">
                  SYNTHETIC DATA
                </span>
                <span
                  className={`rounded-full px-3 py-1 text-xs font-semibold ${report.report_status === "Generated" ? "bg-green-100 text-green-800" : "bg-yellow-100 text-yellow-900"}`}
                >
                  {report.report_status}
                </span>
              </div>
              <p className="muted mt-2 text-sm">
                Compared with {report.comparison_month} ·{" "}
                {report.generation_mode.replaceAll("_", " ")} ·{" "}
                {report.evidence_count} evidence items · generated{" "}
                {new Date(report.generated_at).toLocaleString()}
              </p>
            </div>
            <div className="flex flex-wrap gap-2">
              <a
                className="rounded-lg border px-4 py-2 text-sm hover:bg-cream"
                href={reportDownloadUrl(
                  report.report_month,
                  "json",
                  downloadQuery,
                )}
                download
              >
                Download JSON
              </a>
              <a
                className="rounded-lg border px-4 py-2 text-sm hover:bg-cream"
                href={reportDownloadUrl(
                  report.report_month,
                  "html",
                  downloadQuery,
                )}
                target="_blank"
                rel="noreferrer"
              >
                Download HTML
              </a>
            </div>
          </section>

          {report.report_status === "Insufficient data" && (
            <section
              role="status"
              className="card border border-yellow-200 bg-yellow-50"
            >
              <h2 className="font-semibold">
                Insufficient data for stable conclusions
              </h2>
              <p className="text-sm mt-1">
                The report is available, but its sample is below the configured
                minimum. Treat percentages and rankings as incomplete.
              </p>
            </section>
          )}
          {report.report_status === "Incomplete" && (
            <section
              role="status"
              className="card border border-yellow-200 bg-yellow-50"
            >
              <h2 className="font-semibold">Comparison is incomplete</h2>
              <p className="text-sm mt-1">
                Current month data is available, but the previous comparison
                period is too small.
              </p>
            </section>
          )}

          <section className="grid gap-3 sm:grid-cols-2 xl:grid-cols-6">
            {[
              ["Total reviews", report.kpis.total_reviews],
              [
                "Average rating",
                report.kpis.average_rating == null
                  ? "—"
                  : `${number(report.kpis.average_rating, 2)}/5`,
              ],
              [
                "Positive sentiment",
                report.kpis.positive_sentiment_percentage == null
                  ? "—"
                  : `${number(report.kpis.positive_sentiment_percentage)}%`,
              ],
              [
                "Negative sentiment",
                report.kpis.negative_sentiment_percentage == null
                  ? "—"
                  : `${number(report.kpis.negative_sentiment_percentage)}%`,
              ],
              ["Open anomalies", report.kpis.open_anomalies],
              [
                "Review-volume change",
                `${report.kpis.review_volume_change >= 0 ? "+" : ""}${report.kpis.review_volume_change}`,
              ],
            ].map(([label, value]) => (
              <article key={String(label)} className="card">
                <p className="muted text-xs">{label}</p>
                <b className="mt-2 block text-2xl">{value}</b>
              </article>
            ))}
          </section>

          <section className="card">
            <p className="eyebrow">Executive summary</p>
            <p className="mt-2 leading-7">{report.executive_summary}</p>
            <p className="mt-3 text-xs muted">
              Observations are separated from operational follow-up suggestions.
              Similarity or correlation does not establish cause.
            </p>
            {report.data_quality_warnings.length > 0 && (
              <div className="mt-4 rounded-lg bg-yellow-50 p-3">
                <h3 className="font-semibold text-sm">Data-quality warnings</h3>
                <ul className="list-disc pl-5 text-sm mt-1">
                  {report.data_quality_warnings.map((warning) => (
                    <li key={warning}>{warning}</li>
                  ))}
                </ul>
              </div>
            )}
          </section>

          <section className="grid gap-5 xl:grid-cols-2">
            <ChartPanel title="Sentiment comparison">
              <ResponsiveContainer>
                <BarChart data={sentimentData}>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="period" />
                  <YAxis unit="%" />
                  <Tooltip />
                  <Legend />
                  <Bar dataKey="positive" name="Positive %" fill="#458762" />
                  <Bar dataKey="neutral" name="Neutral %" fill="#e4b85e" />
                  <Bar dataKey="negative" name="Negative %" fill="#d77267" />
                </BarChart>
              </ResponsiveContainer>
            </ChartPanel>
            <ChartPanel title="Review-volume trend">
              <ResponsiveContainer>
                <LineChart data={volumeData}>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="period" />
                  <YAxis />
                  <Tooltip />
                  <Line
                    type="monotone"
                    dataKey="reviews"
                    name="Reviews"
                    stroke="#458762"
                    strokeWidth={3}
                  />
                </LineChart>
              </ResponsiveContainer>
            </ChartPanel>
            <ChartPanel title="Location comparison">
              <ResponsiveContainer>
                <BarChart data={report.locations}>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="location" />
                  <YAxis />
                  <Tooltip />
                  <Legend />
                  <Bar
                    dataKey="average_rating"
                    name="Average rating"
                    fill="#458762"
                  />
                  <Bar
                    dataKey="negative_sentiment_percentage"
                    name="Negative %"
                    fill="#d77267"
                  />
                </BarChart>
              </ResponsiveContainer>
            </ChartPanel>
            <ChartPanel title="Aspect themes">
              <ResponsiveContainer>
                <BarChart data={aspectData}>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="aspect" />
                  <YAxis />
                  <Tooltip />
                  <Legend />
                  <Bar dataKey="Positive" fill="#458762" />
                  <Bar dataKey="Negative" fill="#d77267" />
                </BarChart>
              </ResponsiveContainer>
            </ChartPanel>
            <ChartPanel title="Service comparison">
              <ResponsiveContainer>
                <BarChart data={report.services}>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="service_type" />
                  <YAxis />
                  <Tooltip />
                  <Legend />
                  <Bar
                    dataKey="average_rating"
                    name="Average rating"
                    fill="#5b8def"
                  />
                  <Bar
                    dataKey="negative_sentiment_percentage"
                    name="Negative %"
                    fill="#d77267"
                  />
                </BarChart>
              </ResponsiveContainer>
            </ChartPanel>
          </section>

          <section className="card overflow-x-auto">
            <h2 className="font-semibold mb-3">Location performance</h2>
            <table className="w-full min-w-[820px] text-sm">
              <thead>
                <tr className="text-left muted">
                  <th className="p-2">Location</th>
                  <th>Reviews</th>
                  <th>Rating</th>
                  <th>Positive</th>
                  <th>Negative</th>
                  <th>Main complaint</th>
                  <th>Rating Δ</th>
                  <th>Volume Δ</th>
                  <th>Alerts</th>
                </tr>
              </thead>
              <tbody>
                {report.locations.map((item) => (
                  <tr key={item.location} className="border-t">
                    <td className="p-2">{item.location}</td>
                    <td>{item.review_count}</td>
                    <td>{number(item.average_rating, 2)}</td>
                    <td>{number(item.positive_sentiment_percentage)}%</td>
                    <td>{number(item.negative_sentiment_percentage)}%</td>
                    <td>{item.top_negative_aspect ?? "—"}</td>
                    <td>
                      {item.rating_change == null
                        ? "—"
                        : `${item.rating_change > 0 ? "+" : ""}${number(item.rating_change, 2)}`}
                    </td>
                    <td>
                      {item.review_volume_change > 0 ? "+" : ""}
                      {item.review_volume_change}
                    </td>
                    <td>{item.alert_count}</td>
                  </tr>
                ))}
              </tbody>
            </table>
            {report.locations.length === 0 && (
              <p className="muted text-sm">No matching location data.</p>
            )}
          </section>

          <section className="card overflow-x-auto">
            <h2 className="font-semibold mb-3">Service performance</h2>
            <table className="w-full min-w-[900px] text-sm">
              <thead>
                <tr className="text-left muted">
                  <th className="p-2">Service</th>
                  <th>Reviews</th>
                  <th>Rating</th>
                  <th>Positive</th>
                  <th>Neutral</th>
                  <th>Negative</th>
                  <th>Common aspects</th>
                  <th>Rating Δ</th>
                  <th>Volume Δ</th>
                </tr>
              </thead>
              <tbody>
                {report.services.map((item) => (
                  <tr key={item.service_type} className="border-t">
                    <td className="p-2">{item.service_type}</td>
                    <td>{item.review_count}</td>
                    <td>{number(item.average_rating, 2)}</td>
                    <td>{number(item.positive_sentiment_percentage)}%</td>
                    <td>{number(item.neutral_sentiment_percentage)}%</td>
                    <td>{number(item.negative_sentiment_percentage)}%</td>
                    <td>{item.most_frequent_aspects.join(", ") || "—"}</td>
                    <td>
                      {item.rating_change == null
                        ? "—"
                        : `${item.rating_change > 0 ? "+" : ""}${number(item.rating_change, 2)}`}
                    </td>
                    <td>
                      {item.review_volume_change > 0 ? "+" : ""}
                      {item.review_volume_change}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
            {report.services.length === 0 && (
              <p className="muted text-sm">No matching service data.</p>
            )}
          </section>

          <section className="grid gap-5 xl:grid-cols-2">
            <section className="card">
              <h2 className="font-semibold">Patient-experience themes</h2>
              <div className="grid gap-4 sm:grid-cols-2 mt-3">
                <div>
                  <h3 className="text-sm font-medium text-green-800">
                    Positive themes
                  </h3>
                  <ThemeList items={report.top_positive_themes} />
                </div>
                <div>
                  <h3 className="text-sm font-medium text-red-800">
                    Negative themes
                  </h3>
                  <ThemeList items={report.top_negative_themes} />
                </div>
              </div>
            </section>
            <section className="card">
              <h2 className="font-semibold">Operational follow-up</h2>
              <p className="muted text-xs mt-1">
                Suggestions for human review; not confirmed causes.
              </p>
              <ul className="list-disc pl-5 mt-3 space-y-2 text-sm">
                {report.recommended_follow_up_actions.map((action) => (
                  <li key={action}>{action}</li>
                ))}
              </ul>
            </section>
          </section>

          <section className="card">
            <div className="flex items-center justify-between gap-3">
              <h2 className="font-semibold">Anomaly alerts</h2>
              <a href="/anomalies" className="text-sm underline text-leaf">
                Open Anomaly Alerts
              </a>
            </div>
            {report.anomalies.length ? (
              <div className="mt-3 space-y-3">
                {report.anomalies.map((item) => (
                  <article
                    key={item.alert_id}
                    className="rounded-xl border p-4"
                  >
                    <div className="flex flex-wrap items-center gap-2">
                      <b>{item.location}</b>
                      <span
                        className={`rounded-full px-2 py-1 text-xs ${item.severity === "High" ? "bg-red-100 text-red-800" : item.severity === "Medium" ? "bg-yellow-100 text-yellow-900" : "bg-green-100 text-green-800"}`}
                      >
                        {item.severity}
                      </span>
                      <span className="text-xs muted">{item.status}</span>
                    </div>
                    <p className="text-sm mt-2">
                      {item.metric_name.replaceAll("_", " ")}{" "}
                      {item.aspect ? `· ${item.aspect}` : ""} ·{" "}
                      {number(item.current_value, 2)} current vs{" "}
                      {number(item.baseline_value, 2)} baseline (
                      {item.absolute_change >= 0 ? "+" : ""}
                      {number(item.absolute_change, 2)})
                    </p>
                    <p className="text-xs muted mt-1">
                      Method: {item.detection_method.replaceAll("_", " ")} ·
                      Alert ID: {item.alert_id}
                    </p>
                    <p className="text-xs mt-2">
                      Supporting evidence:{" "}
                      {item.supporting_reviews
                        .map((source) => source.review_id)
                        .join(", ") || "none recorded"}
                    </p>
                  </article>
                ))}
              </div>
            ) : (
              <p className="muted mt-3 text-sm">
                No anomaly alerts were recorded for this report month.
              </p>
            )}
          </section>

          <section className="card">
            <h2 className="font-semibold">
              Supporting evidence ({report.evidence_count})
            </h2>
            {report.evidence.length ? (
              <ul className="mt-3 space-y-3">
                {report.evidence.map((item, index) => (
                  <li
                    key={`${item.source_type}-${item.review_id}-${item.alert_id}-${index}`}
                    className="rounded-xl border p-4"
                  >
                    <div className="flex flex-wrap gap-x-4 gap-y-1 text-xs muted">
                      <b className="text-ink">
                        {item.review_id ?? item.alert_id ?? "Evidence"}
                      </b>
                      <span>{item.location}</span>
                      <span>{item.review_date ?? "Date unavailable"}</span>
                      <span>{item.aspect ?? "Aspect unclassified"}</span>
                      <span>{item.sentiment ?? "Sentiment unavailable"}</span>
                      <span>
                        {item.rating == null ? "No rating" : `${item.rating}/5`}
                      </span>
                      {item.alert_id && (
                        <a href="/anomalies" className="underline text-leaf">
                          Alert {item.alert_id}
                        </a>
                      )}
                      {item.review_id && (
                        <a
                          href={`/reviews?review_id=${encodeURIComponent(item.review_id)}`}
                          className="underline text-leaf"
                        >
                          Review details
                        </a>
                      )}
                    </div>
                    <p className="mt-2 text-sm leading-6">{item.excerpt}</p>
                  </li>
                ))}
              </ul>
            ) : (
              <p className="muted mt-2 text-sm">
                No evidence excerpts were included in this report.
              </p>
            )}
          </section>

          <section className="card">
            <h2 className="font-semibold">Limitations and responsible use</h2>
            <ul className="list-disc pl-5 mt-2 space-y-1 text-sm muted">
              {report.limitations.map((item) => (
                <li key={item}>{item}</li>
              ))}
            </ul>
          </section>
        </div>
      )}
      <p className="mt-6 text-xs muted">
        Monthly reports are decision-support tools. Synthetic results do not
        represent actual Clove Dental performance. The system does not diagnose
        patients or recommend treatment.
      </p>
    </>
  );
}

function ChartPanel({
  title,
  children,
}: {
  title: string;
  children: React.ReactNode;
}) {
  return (
    <section className="card">
      <h2 className="font-semibold mb-3">{title}</h2>
      <div className="h-64 w-full">{children}</div>
    </section>
  );
}

function ThemeList({ items }: { items: MonthlyReport["top_negative_themes"] }) {
  if (!items.length)
    return <p className="muted mt-2 text-sm">No themes available.</p>;
  return (
    <ul className="mt-2 space-y-2">
      {items.map((item) => (
        <li key={item.aspect} className="rounded-lg bg-cream p-3 text-sm">
          <b>{item.aspect}</b> · {item.review_count} reviews
          <p className="text-xs muted mt-1">
            Source IDs:{" "}
            {item.supporting_review_ids.join(", ") || "not available"}
          </p>
        </li>
      ))}
    </ul>
  );
}
