"use client";
import { useEffect, useState } from "react";
import { Dashboard, getDashboard } from "@/lib/api";
export default function Locations() {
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
          : "Could not load location insights",
      );
    } finally {
      setLoading(false);
    }
  }
  useEffect(() => {
    void load();
  }, []);
  return (
    <>
      <h1 className="text-3xl font-bold">Location insights</h1>
      <p className="muted mt-2 mb-7">
        Compare synthetic review sentiment across fictional branches.
      </p>
      {error && (
        <div role="alert" className="card text-red-800 mb-5">
          <p>{error}</p>
          <button className="button-secondary mt-3" onClick={() => void load()}>
            Retry
          </button>
        </div>
      )}
      {loading ? (
        <div
          role="status"
          className="grid md:grid-cols-2 gap-4"
          aria-label="Loading locations"
        >
          {[0, 1, 2, 3].map((item) => (
            <div key={item} className="card animate-pulse h-36" />
          ))}
        </div>
      ) : (
        <div className="grid md:grid-cols-2 gap-4">
          {data?.sentiment_by_location?.length ? (
            data.sentiment_by_location.map((loc) => (
              <section className="card" key={loc.name}>
                <div className="font-semibold">{loc.name}</div>
                <div className="grid grid-cols-3 gap-3 mt-5">
                  {["Positive", "Neutral", "Negative"].map((s, i) => (
                    <div key={s} className="bg-cream p-3 rounded-lg">
                      <div className="text-xs muted">{s}</div>
                      <div className="text-2xl font-bold mt-1">
                        {loc[s as keyof typeof loc] ?? 0}
                      </div>
                    </div>
                  ))}
                </div>
              </section>
            ))
          ) : (
            <div className="card muted">
              No location data yet. Upload synthetic review data to see
              insights.
            </div>
          )}
        </div>
      )}
    </>
  );
}
