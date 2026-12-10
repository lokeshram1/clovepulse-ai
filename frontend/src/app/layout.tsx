import "./globals.css";
import Link from "next/link";
export const metadata = {
  title: "ClovePulse AI | Review intelligence",
  description: "Synthetic patient review intelligence prototype",
};
const nav = [
  ["Overview", "/", "◫"],
  ["Review Analysis", "/reviews", "◉"],
  ["Location Insights", "/locations", "⌖"],
  ["Data Upload", "/upload", "↑"],
  ["Model Insights", "/model", "✳"],
  ["Human Review Queue", "/review-queue", "✓"],
  ["Anomaly Alerts", "/anomalies", "⚠"],
  ["AI Assistant", "/assistant", "✧"],
  ["Monthly Reports", "/reports", "▤"],
  ["Evaluation", "/evaluation", "◎"],
];
export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body>
        <div className="min-h-screen md:flex">
          <aside className="md:fixed md:inset-y-0 md:w-64 bg-white border-r border-[#e6ebe7] p-5 flex md:flex-col gap-4">
            <div className="flex items-center gap-3 px-2 py-3">
              <div className="w-10 h-10 rounded-xl bg-leaf text-white grid place-items-center text-xl">
                ✳
              </div>
              <div>
                <div className="font-bold text-lg tracking-tight">
                  ClovePulse
                </div>
                <div className="text-xs muted">AI · Review intelligence</div>
              </div>
            </div>
            <nav className="flex md:flex-col gap-1 overflow-x-auto">
              {nav.map(([label, href, icon], i) => (
                <Link key={href} href={href} className="navlink">
                  <span>{icon}</span>
                  {label}
                </Link>
              ))}
            </nav>
            <div className="hidden md:block mt-auto rounded-xl bg-mint p-4 text-xs leading-5 text-[#466754]">
              Independent prototype
              <br />
              All bundled review data is synthetic.
            </div>
          </aside>
          <main className="md:ml-64 min-h-screen p-5 md:p-9 max-w-[1600px]">
            {children}
            <footer className="mt-10 text-xs muted">
              ClovePulse AI is an independent prototype and is not affiliated
              with Clove Dental. Synthetic data only.
            </footer>
          </main>
        </div>
      </body>
    </html>
  );
}
