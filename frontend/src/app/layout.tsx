import "./globals.css";
import { SiteNav } from "@/components/site-nav";

export const metadata = {
  title: "ClovePulse AI | Review intelligence",
  description:
    "An independent synthetic-data prototype for review intelligence and operations insights.",
};

function BrandMark() {
  return (
    <svg aria-hidden="true" viewBox="0 0 32 32" fill="none" className="h-6 w-6">
      <path
        d="M16 4.5v7.2m0 8.6v7.2M4.5 16h7.2m8.6 0h7.2M7.9 7.9l5.1 5.1m6 6 5.1 5.1m0-16.2L19 13m-6 6-5.1 5.1"
        stroke="currentColor"
        strokeWidth="2.2"
        strokeLinecap="round"
      />
      <circle cx="16" cy="16" r="3.2" fill="currentColor" />
    </svg>
  );
}

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body>
        <a className="skip-link" href="#main-content">
          Skip to main content
        </a>
        <div className="app-shell">
          <aside className="sidebar" aria-label="Application sidebar">
            <div className="sidebar-brand">
              <div className="brand-mark">
                <BrandMark />
              </div>
              <div>
                <div className="brand-name">ClovePulse</div>
                <div className="brand-caption">Review intelligence</div>
              </div>
            </div>
            <SiteNav />
            <div className="sidebar-note">
              <div className="sidebar-note-title">
                <span className="sidebar-note-dot" aria-hidden="true" />
                Independent prototype
              </div>
              <p>
                Synthetic reviews only. Insights support operations and are not
                medical advice.
              </p>
            </div>
          </aside>

          <div className="app-main">
            <header className="app-topbar">
              <div className="topbar-context">
                <strong>ClovePulse AI</strong>
                <span className="topbar-separator" aria-hidden="true">
                  /
                </span>
                <span>Portfolio workspace</span>
              </div>
              <div className="topbar-status">
                <span className="topbar-dot" aria-hidden="true" />
                Synthetic demo environment
              </div>
            </header>

            <main id="main-content" className="main-content">
              {children}
            </main>
            <footer className="app-footer">
              ClovePulse AI is an independent prototype and is not affiliated
              with Clove Dental. All bundled reviews and locations are
              synthetic. No medical advice is provided.
            </footer>
          </div>
        </div>
      </body>
    </html>
  );
}
