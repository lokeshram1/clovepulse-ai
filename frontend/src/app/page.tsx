"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { Dashboard, getDashboard } from "@/lib/api";

const colors = ["#3c8c68", "#eab65f", "#dc766b"];
function Panel({
  title,
  children,
}: {
  title: string;
  children: React.ReactNode;
}) {
  return (
    <section className="card">
      <h2 className="font-semibold mb-5">{title}</h2>
      {children}
    </section>
  );
}

export default function Home() {
  const [data, setData] = useState<Dashboard | null>(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  async function load() {
    setLoading(true);
    setError("");
    try {
      setData(await getDashboard());
    } catch (cause) {
      setError(
        cause instanceof Error
          ? cause.message
          : "Could not load dashboard data",
      );
    } finally {
      setLoading(false);
    }
  }
  useEffect(() => {
    void load();
  }, []);

  const cards = [
    {
      label: "Total reviews",
      value: data?.total_reviews ?? 0,
      note: "Stored synthetic review rows.",
    },
    {
      label: "Average rating",
      value:
        data?.average_rating == null
          ? "—"
          : `${data.average_rating.toFixed(2)} / 5`,
      note: "Mean of stored 1–5 ratings.",
    },
    {
      label: "Positive sentiment",
      value: data?.positive_percent == null ? "—" : `${data.positive_percent}%`,
      note: "Share of currently Positive labels.",
    },
    {
      label: "Negative sentiment",
      value: data?.negative_percent == null ? "—" : `${data.negative_percent}%`,
      note: "Share of currently Negative labels.",
    },
    {
      label: "Open anomalies",
      value: data?.open_anomalies ?? 0,
      note: "Persisted alerts with Open status.",
    },
    {
      label: "Latest report",
      value: data?.latest_report?.report_status ?? "Not generated",
      note: data?.latest_report
        ? `Saved report for ${data.latest_report.report_month}.`
        : "No monthly report has been saved.",
    },
    {
      label: "Model evaluation",
      value: data?.latest_evaluation?.evaluation_status ?? "Not run",
      note: data?.latest_evaluation
        ? `Synthetic run ${new Date(data.latest_evaluation.timestamp).toLocaleDateString()}.`
        : "No evaluation summary is available.",
    },
    {
      label: "Top complaint aspect",
      value: data?.top_complaint_category ?? "None identified",
      note: "Most frequent keyword aspect in negative-labeled reviews.",
    },
  ];

  return (
    <>
      <header className="flex flex-wrap justify-between items-end gap-4 mb-8">
        <div>
          <p className="text-sm text-leaf font-semibold mb-2">
            MONITOR · UNDERSTAND · IMPROVE
          </p>
          <h1 className="text-3xl font-bold tracking-tight">Review overview</h1>
          <p className="muted mt-2">
            Operational signals calculated from the stored review dataset.
          </p>
        </div>
        <span
          title="This independent prototype contains synthetic data only."
          className="text-xs bg-mint px-3 py-2 rounded-full text-leaf"
        >
          ● Synthetic data only
        </span>
      </header>
      {error && (
        <div role="alert" className="card mb-5 text-red-800">
          <p>Dashboard data could not be loaded: {error}</p>
          <button className="button-secondary mt-3" onClick={() => void load()}>
            Retry
          </button>
        </div>
      )}
      {loading ? (
        <div
          role="status"
          aria-label="Loading dashboard"
          className="grid sm:grid-cols-2 xl:grid-cols-4 gap-4 mb-5"
        >
          {Array.from({ length: 8 }, (_, index) => (
            <div className="card animate-pulse h-28" key={index}>
              <div className="h-3 bg-slate-100 rounded w-2/3" />
              <div className="h-7 bg-slate-100 rounded w-1/2 mt-5" />
            </div>
          ))}
        </div>
      ) : (
        <>
          <div className="grid sm:grid-cols-2 xl:grid-cols-4 gap-4 mb-5">
            {cards.map((card) => (
              <div className="card" key={card.label} title={card.note}>
                <div className="muted text-sm">{card.label}</div>
                <div className="text-2xl font-bold mt-3 break-words">
                  {card.value}
                </div>
                <p className="text-xs muted mt-2">{card.note}</p>
              </div>
            ))}
          </div>
          {data?.total_reviews === 0 && (
            <div role="status" className="card mb-5 bg-cream">
              <p className="font-semibold">No reviews are stored yet.</p>
              <p className="text-sm muted mt-1">
                Start with the bundled synthetic CSV from the{" "}
                <Link href="/upload" className="text-leaf underline">
                  Data Upload page
                </Link>
                .
              </p>
            </div>
          )}
          <div className="grid lg:grid-cols-2 gap-5 mb-5">
            <Panel title="Sentiment distribution">
              <div
                className="h-64"
                role="img"
                aria-label="Sentiment distribution chart"
              >
                {data?.total_reviews ? (
                  <ResponsiveContainer>
                    <PieChart>
                      <Pie
                        data={Object.entries(data.sentiment_distribution).map(
                          ([name, value]) => ({ name, value }),
                        )}
                        dataKey="value"
                        nameKey="name"
                        innerRadius={62}
                        outerRadius={90}
                        paddingAngle={4}
                      >
                        {Object.keys(data.sentiment_distribution).map(
                          (_, i) => (
                            <Cell key={i} fill={colors[i % 3]} />
                          ),
                        )}
                      </Pie>
                      <Tooltip />
                      <Legend />
                    </PieChart>
                  </ResponsiveContainer>
                ) : (
                  <div className="h-full grid place-items-center muted">
                    No sentiment data available.
                  </div>
                )}
              </div>
            </Panel>
            <Panel title="Sentiment by location">
              <div
                className="h-64"
                role="img"
                aria-label="Review sentiment grouped by location"
              >
                {data?.sentiment_by_location?.length ? (
                  <ResponsiveContainer>
                    <BarChart data={data.sentiment_by_location}>
                      <CartesianGrid strokeDasharray="3 3" vertical={false} />
                      <XAxis dataKey="name" hide />
                      <YAxis allowDecimals={false} />
                      <Tooltip />
                      <Legend />
                      <Bar dataKey="Positive" stackId="a" fill={colors[0]} />
                      <Bar dataKey="Neutral" stackId="a" fill={colors[1]} />
                      <Bar dataKey="Negative" stackId="a" fill={colors[2]} />
                    </BarChart>
                  </ResponsiveContainer>
                ) : (
                  <div className="h-full grid place-items-center muted">
                    No location data available.
                  </div>
                )}
              </div>
            </Panel>
          </div>
          <div className="grid lg:grid-cols-2 gap-5">
            <Panel title="Aspect frequency">
              <div
                className="h-64"
                role="img"
                aria-label="Frequency of detected review aspects"
              >
                {data?.aspect_frequency &&
                Object.keys(data.aspect_frequency).length ? (
                  <ResponsiveContainer>
                    <BarChart
                      data={Object.entries(data.aspect_frequency).map(
                        ([name, count]) => ({ name, count }),
                      )}
                      layout="vertical"
                    >
                      <CartesianGrid strokeDasharray="3 3" horizontal={false} />
                      <XAxis type="number" allowDecimals={false} />
                      <YAxis
                        type="category"
                        dataKey="name"
                        width={145}
                        tick={{ fontSize: 11 }}
                      />
                      <Tooltip />
                      <Bar
                        dataKey="count"
                        fill={colors[0]}
                        radius={[0, 5, 5, 0]}
                      />
                    </BarChart>
                  </ResponsiveContainer>
                ) : (
                  <div className="h-full grid place-items-center muted">
                    No aspect insights available.
                  </div>
                )}
              </div>
            </Panel>
            <Panel title="Recent reviews">
              {data?.recent_reviews?.length ? (
                <div className="space-y-4">
                  {data.recent_reviews.slice(0, 5).map((review) => (
                    <article
                      key={review.review_id}
                      className="border-b pb-3 last:border-0"
                    >
                      <div className="flex justify-between gap-4 text-sm">
                        <b>{review.location}</b>
                        <span
                          className="text-amber-700"
                          aria-label={`${review.rating} out of 5 stars`}
                        >
                          {"★".repeat(review.rating)}
                        </span>
                      </div>
                      <p className="text-sm mt-2">{review.review_text}</p>
                      <div className="text-xs muted mt-1">
                        {review.service_type} · {review.review_date} ·{" "}
                        {review.sentiment ?? "Unscored"}
                      </div>
                    </article>
                  ))}
                </div>
              ) : (
                <p className="muted">No recent reviews to display.</p>
              )}
            </Panel>
            <Panel title="Recent upload activity">
              {data?.recent_activity?.length ? (
                <ol className="space-y-3">
                  {data.recent_activity.map((item) => (
                    <li key={item.id} className="border-b pb-3 last:border-0">
                      <div className="flex flex-wrap justify-between gap-3 text-sm">
                        <b>CSV processing run</b>
                        <time dateTime={item.created_at} className="muted">
                          {new Date(item.created_at).toLocaleString()}
                        </time>
                      </div>
                      <p className="text-sm muted mt-1">
                        {item.accepted_count} accepted · {item.rejected_count}{" "}
                        rejected · {item.duplicate_count} duplicates ·{" "}
                        {item.pii_redaction_count} redactions
                      </p>
                    </li>
                  ))}
                </ol>
              ) : (
                <p className="muted text-sm">
                  No upload activity has been recorded yet.{" "}
                  <Link href="/upload" className="text-leaf underline">
                    Upload synthetic reviews
                  </Link>
                  .
                </p>
              )}
            </Panel>
          </div>
          <p className="text-xs muted mt-5">
            Synthetic-data indicators describe only this prototype dataset; they
            are not real-world performance estimates or actual Clove Dental
            location results.
          </p>
        </>
      )}
    </>
  );
}
