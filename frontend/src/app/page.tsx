"use client";
import { useEffect, useState } from "react";
import {
  Area,
  AreaChart,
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
  useEffect(() => {
    getDashboard()
      .then(setData)
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  }, []);
  return (
    <>
      <header className="flex flex-wrap justify-between items-end gap-4 mb-8">
        <div>
          <p className="text-sm text-leaf font-semibold mb-2">
            MONITOR · UNDERSTAND · IMPROVE
          </p>
          <h1 className="text-3xl font-bold tracking-tight">Review overview</h1>
          <p className="muted mt-2">
            A clear view of experience signals across locations.
          </p>
        </div>
        <span className="text-xs bg-mint px-3 py-2 rounded-full text-leaf">
          ● Synthetic dataset
        </span>
      </header>
      {error && (
        <div className="card mb-5 text-amber-800">
          Could not load live data: {error}. Start the backend, then refresh.
        </div>
      )}
      {loading ? (
        <div className="card animate-pulse h-32">Loading dashboard…</div>
      ) : (
        <>
          <div className="grid sm:grid-cols-2 xl:grid-cols-4 gap-4 mb-5">
            {[
              ["Total reviews", data?.total_reviews ?? 0],
              ["Average rating", data?.average_rating ?? "—"],
              ["Positive sentiment", `${data?.positive_percent ?? 0}%`],
              [
                "Top complaint",
                data?.top_complaint_category ?? "None identified",
              ],
            ].map(([k, v]) => (
              <div className="card" key={k}>
                <div className="muted text-sm">{k}</div>
                <div className="text-2xl font-bold mt-3">{v}</div>
              </div>
            ))}
          </div>
          <div className="grid lg:grid-cols-2 gap-5 mb-5">
            <Panel title="Sentiment distribution">
              <div className="h-64">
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
                    No reviews yet. Upload a CSV to begin.
                  </div>
                )}
              </div>
            </Panel>
            <Panel title="Sentiment by location">
              <div className="h-64">
                {data?.sentiment_by_location?.length ? (
                  <ResponsiveContainer>
                    <BarChart data={data.sentiment_by_location}>
                      <CartesianGrid strokeDasharray="3 3" vertical={false} />
                      <XAxis dataKey="name" hide />
                      <YAxis />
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
              <div className="h-64">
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
                      <XAxis type="number" />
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
                    Aspect insights appear when reviews have predictions.
                  </div>
                )}
              </div>
            </Panel>
            <Panel title="Recent reviews">
              <div className="space-y-4">
                {data?.recent_reviews?.length ? (
                  data.recent_reviews.slice(0, 5).map((r) => (
                    <div key={r.review_id} className="border-b pb-3">
                      <div className="flex justify-between gap-4 text-sm">
                        <b>{r.location}</b>
                        <span className="text-amber-600">
                          {"★".repeat(r.rating)}
                        </span>
                      </div>
                      <p className="text-sm mt-2">{r.review_text}</p>
                      <div className="text-xs muted mt-1">
                        {r.service_type} · {r.review_date} ·{" "}
                        {r.sentiment ?? "Unscored"}
                      </div>
                    </div>
                  ))
                ) : (
                  <p className="muted">
                    Reviews will appear here after data is uploaded.
                  </p>
                )}
              </div>
            </Panel>
          </div>
        </>
      )}
    </>
  );
}
