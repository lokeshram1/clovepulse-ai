"use client";

import { useEffect, useMemo, useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import {
  AnomalyAlert,
  AnomalySummary,
  AnomalyTrends,
  getAnomalySummary,
  getAnomalyTrends,
  updateAnomalyStatus,
} from "@/lib/api";

const severityStyles: Record<string, string> = {
  High: "bg-red-100 text-red-800",
  Medium: "bg-amber-100 text-amber-800",
  Low: "bg-blue-100 text-blue-800",
};
const closedStatuses = new Set(["Resolved", "Dismissed"]);

function makeQuery(filters: Record<string, string>) {
  const query = new URLSearchParams();
  Object.entries(filters).forEach(
    ([key, value]) => value && query.set(key, value),
  );
  return query.toString();
}

export default function AnomaliesPage() {
  const [summary, setSummary] = useState<AnomalySummary | null>(null);
  const [trends, setTrends] = useState<AnomalyTrends | null>(null);
  const [selected, setSelected] = useState<AnomalyAlert | null>(null);
  const [location, setLocation] = useState("");
  const [service, setService] = useState("");
  const [aspect, setAspect] = useState("");
  const [severity, setSeverity] = useState("");
  const [status, setStatus] = useState("Open");
  const [startDate, setStartDate] = useState("");
  const [endDate, setEndDate] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [updating, setUpdating] = useState(false);

  const query = makeQuery({
    location,
    service_type: service,
    aspect,
    severity,
    status,
    start_date: startDate,
    end_date: endDate,
  });

  async function load() {
    setLoading(true);
    setError("");
    try {
      const [summaryData, trendData] = await Promise.all([
        getAnomalySummary(query),
        getAnomalyTrends(query),
      ]);
      setSummary(summaryData);
      setTrends(trendData);
      setSelected((current) =>
        current
          ? (summaryData.alerts.find((a) => a.alert_id === current.alert_id) ??
            null)
          : null,
      );
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not load anomaly data");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    void load();
  }, [location, service, aspect, severity, status, startDate, endDate]);

  async function changeStatus(
    alert: AnomalyAlert,
    next: "Acknowledged" | "Resolved" | "Dismissed",
  ) {
    setUpdating(true);
    setError("");
    setSuccess("");
    try {
      const updated = await updateAnomalyStatus(alert.alert_id, next);
      setSummary((current) =>
        current
          ? {
              ...current,
              alerts: current.alerts.map((item) =>
                item.alert_id === updated.alert_id ? updated : item,
              ),
            }
          : current,
      );
      setSelected(updated);
      setSuccess(
        `Alert ${next.toLowerCase()}. The original evidence was preserved.`,
      );
      await load();
    } catch (e) {
      setError(
        e instanceof Error ? e.message : "Could not update alert status",
      );
    } finally {
      setUpdating(false);
    }
  }

  const charts = useMemo(() => {
    const all =
      trends?.monthly_metrics.filter(
        (item) => item.service_type === "All services",
      ) ?? [];
    const months = Array.from(new Set(all.map((item) => item.month))).sort();
    const byMonth = months.map((month) => {
      const rows = all.filter((item) => item.month === month);
      const validRatings = rows.filter((item) => item.average_rating !== null);
      return {
        month,
        rating: validRatings.length
          ? Number(
              (
                validRatings.reduce(
                  (sum, item) => sum + (item.average_rating ?? 0),
                  0,
                ) / validRatings.length
              ).toFixed(2),
            )
          : null,
        negative: rows.length
          ? Number(
              (
                rows.reduce(
                  (sum, item) => sum + (item.negative_percentage ?? 0),
                  0,
                ) / rows.length
              ).toFixed(1),
            )
          : 0,
      };
    });
    const latestMonth = months.at(-1);
    const latestByLocation = all
      .filter((item) => item.month === latestMonth)
      .map((item) => ({
        name: item.location,
        rating: item.average_rating ?? 0,
        negative: item.negative_percentage ?? 0,
      }));
    const aspectTotals = (trends?.aspect_metrics ?? [])
      .filter((item) => item.service_type === "All services")
      .reduce<Record<string, number>>((result, item) => {
        result[item.aspect] = (result[item.aspect] ?? 0) + item.complaint_count;
        return result;
      }, {});
    const aspectBars = Object.entries(aspectTotals).map(([name, count]) => ({
      name,
      count,
    }));
    return { byMonth, latestByLocation, aspectBars };
  }, [trends]);

  const alerts = summary?.alerts ?? [];
  return (
    <>
      <header className="mb-7">
        <p className="text-sm text-leaf font-semibold mb-2">
          STATISTICAL EXPERIENCE MONITORING
        </p>
        <h1 className="text-3xl font-bold">Anomaly alerts</h1>
        <p className="muted mt-2">
          Explainable monthly signals across locations, services, and feedback
          categories.
        </p>
      </header>
      {error && (
        <div role="alert" className="card mb-5 text-red-800">
          <p>{error}</p>
          <button className="button-secondary mt-3" onClick={() => void load()}>
            Retry
          </button>
        </div>
      )}
      {success && (
        <div role="status" className="card mb-5 bg-mint text-leaf">
          {success}
        </div>
      )}
      {loading && !summary ? (
        <div
          role="status"
          aria-label="Loading anomaly data"
          className="card animate-pulse h-28"
        >
          Loading monthly metrics and alerts…
        </div>
      ) : (
        <>
          <div className="grid sm:grid-cols-2 xl:grid-cols-4 gap-4 mb-5">
            {[
              ["Open alerts", summary?.open_alerts ?? 0],
              ["High severity", summary?.high_severity_alerts ?? 0],
              ["Locations affected", summary?.affected_locations ?? 0],
              ["New this month", summary?.new_alerts_this_month ?? 0],
            ].map(([label, value]) => (
              <div className="card" key={label}>
                <div className="text-sm muted">{label}</div>
                <div className="text-2xl font-bold mt-2">{value}</div>
              </div>
            ))}
          </div>
          {summary?.data_status === "insufficient_data" && (
            <div
              role="status"
              className="card mb-5 border-amber-200 bg-amber-50 text-amber-900"
            >
              <b>Insufficient data for anomaly detection.</b> A location/month
              needs at least five reviews. Current-month slices below that
              threshold are shown as insufficient and cannot create alerts.
            </div>
          )}
          <section className="card mb-5">
            <h2 className="font-semibold mb-4">Filters</h2>
            <div className="flex flex-wrap gap-3">
              <input
                aria-label="Filter location"
                placeholder="Location"
                className="border rounded-lg p-2"
                value={location}
                onChange={(e) => setLocation(e.target.value)}
              />
              <input
                aria-label="Filter service"
                placeholder="Service type"
                className="border rounded-lg p-2"
                value={service}
                onChange={(e) => setService(e.target.value)}
              />
              <select
                aria-label="Filter aspect"
                className="border rounded-lg p-2"
                value={aspect}
                onChange={(e) => setAspect(e.target.value)}
              >
                <option value="">All aspects</option>
                {[
                  "Staff friendliness",
                  "Wait time",
                  "Pain management",
                  "Scheduling",
                  "Insurance experience",
                  "Cleanliness",
                  "Doctor communication",
                ].map((value) => (
                  <option key={value}>{value}</option>
                ))}
              </select>
              <select
                aria-label="Filter severity"
                className="border rounded-lg p-2"
                value={severity}
                onChange={(e) => setSeverity(e.target.value)}
              >
                <option value="">All severities</option>
                {["High", "Medium", "Low"].map((value) => (
                  <option key={value}>{value}</option>
                ))}
              </select>
              <select
                aria-label="Filter status"
                className="border rounded-lg p-2"
                value={status}
                onChange={(e) => setStatus(e.target.value)}
              >
                <option value="">All statuses</option>
                {["Open", "Acknowledged", "Resolved", "Dismissed"].map(
                  (value) => (
                    <option key={value}>{value}</option>
                  ),
                )}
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
          <section className="card mb-5">
            <div className="flex justify-between items-center mb-4">
              <h2 className="font-semibold">Alert list</h2>
              <span className="text-xs muted">
                {summary?.insufficient_location_months ?? 0} insufficient
                location-months
              </span>
            </div>
            {loading ? (
              <p className="muted py-6">Refreshing alerts…</p>
            ) : !alerts.length ? (
              <div className="py-8 text-center">
                <p className="font-medium">
                  No anomaly alerts match these filters.
                </p>
                <p className="muted text-sm mt-1">
                  {summary?.data_status === "insufficient_data"
                    ? "Upload more synthetic reviews to meet the minimum-data rule."
                    : "No unusual changes were detected in the selected data."}
                </p>
              </div>
            ) : (
              <div className="table-wrap">
                <table className="w-full text-sm text-left">
                  <thead>
                    <tr className="text-xs uppercase muted border-b">
                      {[
                        "Severity",
                        "Location",
                        "Metric",
                        "Aspect",
                        "Current",
                        "Baseline",
                        "Change",
                        "Method",
                        "Month",
                        "Status",
                        "",
                      ].map((heading, index) => (
                        <th
                          className="p-2 whitespace-nowrap"
                          key={`${heading}-${index}`}
                        >
                          {heading}
                        </th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {alerts.map((alert) => (
                      <tr className="border-b" key={alert.alert_id}>
                        <td className="p-2">
                          <span
                            className={`rounded-full px-2 py-1 text-xs ${closedStatuses.has(alert.status) ? "bg-gray-100 text-gray-700" : severityStyles[alert.severity]}`}
                          >
                            {alert.severity}
                          </span>
                        </td>
                        <td className="p-2">
                          {alert.location}
                          {alert.service_type ? (
                            <div className="text-xs muted">
                              {alert.service_type}
                            </div>
                          ) : null}
                        </td>
                        <td className="p-2 whitespace-nowrap">
                          {alert.metric_name.replaceAll("_", " ")}
                        </td>
                        <td className="p-2">{alert.aspect ?? "—"}</td>
                        <td className="p-2">
                          {alert.current_value.toFixed(2)}
                        </td>
                        <td className="p-2">
                          {alert.baseline_value.toFixed(2)}
                        </td>
                        <td className="p-2">
                          {alert.absolute_change > 0 ? "+" : ""}
                          {alert.absolute_change.toFixed(2)}
                          {alert.percentage_change === null
                            ? ""
                            : ` (${alert.percentage_change.toFixed(1)}%)`}
                        </td>
                        <td className="p-2 whitespace-nowrap">
                          {alert.detection_method.replaceAll("_", " ")}
                        </td>
                        <td className="p-2">{alert.current_month}</td>
                        <td className="p-2">{alert.status}</td>
                        <td className="p-2">
                          <button
                            className="text-leaf underline whitespace-nowrap"
                            onClick={() => setSelected(alert)}
                          >
                            View details
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </section>
          <section className="card mb-5">
            <h2 className="font-semibold mb-4">Monthly trends</h2>
            <div className="grid lg:grid-cols-2 gap-5 mt-5">
              <div className="card">
                <h3 className="font-semibold mb-3">Monthly rating trend</h3>
                <div className="h-56">
                  {charts.byMonth.length ? (
                    <ResponsiveContainer>
                      <LineChart data={charts.byMonth}>
                        <CartesianGrid strokeDasharray="3 3" />
                        <XAxis dataKey="month" />
                        <YAxis domain={[1, 5]} />
                        <Tooltip />
                        <Line
                          type="monotone"
                          dataKey="rating"
                          stroke="#3c8c68"
                          name="Average rating"
                        />
                      </LineChart>
                    </ResponsiveContainer>
                  ) : (
                    <p className="muted">No sufficient monthly rating data.</p>
                  )}
                </div>
              </div>
              <div className="card">
                <h3 className="font-semibold mb-3">
                  Negative sentiment trend (%)
                </h3>
                <div className="h-56">
                  {charts.byMonth.length ? (
                    <ResponsiveContainer>
                      <LineChart data={charts.byMonth}>
                        <CartesianGrid strokeDasharray="3 3" />
                        <XAxis dataKey="month" />
                        <YAxis domain={[0, 100]} />
                        <Tooltip />
                        <Line
                          type="monotone"
                          dataKey="negative"
                          stroke="#dc766b"
                          name="Negative sentiment %"
                        />
                      </LineChart>
                    </ResponsiveContainer>
                  ) : (
                    <p className="muted">No sufficient sentiment data.</p>
                  )}
                </div>
              </div>
              <div className="card">
                <h3 className="font-semibold mb-3">
                  Complaint category trend (count)
                </h3>
                <div className="h-56">
                  {charts.aspectBars.length ? (
                    <ResponsiveContainer>
                      <BarChart data={charts.aspectBars}>
                        <CartesianGrid strokeDasharray="3 3" />
                        <XAxis dataKey="name" hide />
                        <YAxis allowDecimals={false} />
                        <Tooltip />
                        <Bar
                          dataKey="count"
                          fill="#eab65f"
                          radius={[5, 5, 0, 0]}
                        />
                      </BarChart>
                    </ResponsiveContainer>
                  ) : (
                    <p className="muted">No complaint aspect data.</p>
                  )}
                </div>
              </div>
              <div className="card">
                <h3 className="font-semibold mb-3">
                  Location comparison (latest month)
                </h3>
                <div className="h-56">
                  {charts.latestByLocation.length ? (
                    <ResponsiveContainer>
                      <BarChart data={charts.latestByLocation}>
                        <CartesianGrid strokeDasharray="3 3" />
                        <XAxis dataKey="name" />
                        <YAxis domain={[1, 5]} />
                        <Tooltip />
                        <Bar
                          dataKey="rating"
                          name="Average rating"
                          fill="#3c8c68"
                        />
                      </BarChart>
                    </ResponsiveContainer>
                  ) : (
                    <p className="muted">No location comparison data.</p>
                  )}
                </div>
              </div>
            </div>
          </section>
          {selected && (
            <section className="card mb-5 border-leaf/30">
              <div className="flex flex-wrap justify-between gap-3">
                <div>
                  <p className="text-xs uppercase muted">Alert details</p>
                  <h2 className="font-bold text-xl mt-1">
                    {selected.aspect ??
                      selected.metric_name.replaceAll("_", " ")}{" "}
                    · {selected.location}
                  </h2>
                </div>
                <button
                  className="text-sm underline muted"
                  onClick={() => setSelected(null)}
                >
                  Close details
                </button>
              </div>
              <p className="mt-4 leading-6">{selected.explanation}</p>
              <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-3 mt-4 text-sm">
                <div className="bg-cream rounded-lg p-3">
                  <div className="muted">Current value</div>
                  <b>{selected.current_value.toFixed(2)}</b>
                </div>
                <div className="bg-cream rounded-lg p-3">
                  <div className="muted">Historical baseline</div>
                  <b>{selected.baseline_value.toFixed(2)}</b>
                </div>
                <div className="bg-cream rounded-lg p-3">
                  <div className="muted">Comparison period</div>
                  <b>{selected.comparison_period}</b>
                </div>
                <div className="bg-cream rounded-lg p-3">
                  <div className="muted">Supporting reviews</div>
                  <b>{selected.supporting_review_count}</b>
                </div>
              </div>
              <p className="text-xs muted mt-3">
                Baseline method:{" "}
                {selected.detection_method.replaceAll("_", " ")} · Evidence
                score: {selected.evidence_score.toFixed(2)} ·{" "}
                {selected.current_month}
              </p>
              <div
                className="mt-4 h-48"
                aria-label="Alert baseline compared with current value"
              >
                <ResponsiveContainer>
                  <BarChart
                    data={[
                      {
                        period: selected.comparison_period,
                        value: selected.baseline_value,
                      },
                      {
                        period: selected.current_month,
                        value: selected.current_value,
                      },
                    ]}
                  >
                    <CartesianGrid strokeDasharray="3 3" />
                    <XAxis dataKey="period" />
                    <YAxis />
                    <Tooltip />
                    <Bar
                      dataKey="value"
                      name={selected.metric_name.replaceAll("_", " ")}
                      radius={[5, 5, 0, 0]}
                    >
                      <Cell fill="#3c8c68" />
                      <Cell
                        fill={
                          selected.severity === "High"
                            ? "#dc766b"
                            : selected.severity === "Medium"
                              ? "#eab65f"
                              : "#5b8def"
                        }
                      />
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              </div>
              <div className="mt-5">
                <h3 className="font-semibold mb-2">
                  Supporting synthetic review excerpts
                </h3>
                {selected.supporting_reviews.length ? (
                  <ul className="space-y-2">
                    {selected.supporting_reviews.slice(0, 10).map((review) => (
                      <li
                        key={review.review_id}
                        className="bg-cream rounded-lg p-3 text-sm"
                      >
                        <span className="text-xs muted block mb-1">
                          {review.review_id}
                        </span>
                        {review.excerpt}
                      </li>
                    ))}
                  </ul>
                ) : (
                  <p className="muted text-sm">
                    No supporting review excerpts are available for this metric.
                  </p>
                )}
              </div>
              {selected.status !== "Resolved" &&
                selected.status !== "Dismissed" && (
                  <div className="flex flex-wrap gap-2 mt-5">
                    {(["Acknowledged", "Resolved", "Dismissed"] as const)
                      .filter((value) => value !== selected.status)
                      .map((value) => (
                        <button
                          key={value}
                          disabled={updating}
                          onClick={() => void changeStatus(selected, value)}
                          className="rounded-lg border border-[#cbd8d0] px-4 py-2 text-sm hover:bg-cream disabled:opacity-50"
                        >
                          {updating ? "Updating…" : value}
                        </button>
                      ))}
                  </div>
                )}
            </section>
          )}
          <p className="text-xs muted">
            Anomaly alerts are decision-support signals only. Review supporting
            feedback and context before taking action.
          </p>
        </>
      )}
    </>
  );
}
