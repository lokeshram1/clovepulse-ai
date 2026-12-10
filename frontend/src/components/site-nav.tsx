"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

const groups = [
  {
    label: "Workspace",
    items: [{ label: "Overview", href: "/", icon: "overview" }],
  },
  {
    label: "Review operations",
    items: [
      { label: "Review analysis", href: "/reviews", icon: "reviews" },
      { label: "Data upload", href: "/upload", icon: "upload" },
      { label: "Human review", href: "/review-queue", icon: "human" },
    ],
  },
  {
    label: "Intelligence",
    items: [
      { label: "Location insights", href: "/locations", icon: "location" },
      { label: "Model insights", href: "/model", icon: "model" },
      { label: "Anomaly alerts", href: "/anomalies", icon: "alerts" },
      { label: "AI Assistant", href: "/assistant", icon: "assistant" },
    ],
  },
  {
    label: "Reporting",
    items: [
      { label: "Monthly Reports", href: "/reports", icon: "reports" },
      { label: "Evaluation", href: "/evaluation", icon: "evaluation" },
    ],
  },
] as const;

function NavIcon({ name }: { name: string }) {
  const shared = {
    className: "nav-icon",
    viewBox: "0 0 24 24",
    fill: "none",
    stroke: "currentColor",
    strokeWidth: 1.7,
    strokeLinecap: "round" as const,
    strokeLinejoin: "round" as const,
    "aria-hidden": true as const,
  };

  switch (name) {
    case "overview":
      return (
        <svg {...shared}>
          <rect x="3.5" y="3.5" width="7" height="7" rx="1.5" />
          <rect x="13.5" y="3.5" width="7" height="4" rx="1.5" />
          <rect x="13.5" y="10.5" width="7" height="10" rx="1.5" />
          <rect x="3.5" y="13.5" width="7" height="7" rx="1.5" />
        </svg>
      );
    case "reviews":
      return (
        <svg {...shared}>
          <path d="M5 5.5h14M5 10h14M5 14.5h8" />
          <path d="M4 3.5h16a1 1 0 0 1 1 1v14a1 1 0 0 1-1 1H8l-4 2v-3a1 1 0 0 1-1-1v-13a1 1 0 0 1 1-1Z" />
        </svg>
      );
    case "upload":
      return (
        <svg {...shared}>
          <path d="M12 15V4m0 0L8 8m4-4 4 4" />
          <path d="M5 14v4a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2v-4" />
        </svg>
      );
    case "human":
      return (
        <svg {...shared}>
          <circle cx="12" cy="8" r="3.2" />
          <path d="M5.2 20a6.8 6.8 0 0 1 13.6 0" />
          <path d="m16.5 13.8 1.7 1.7 3-3.2" />
        </svg>
      );
    case "location":
      return (
        <svg {...shared}>
          <path d="M19 10.2c0 5-7 10.3-7 10.3S5 15.2 5 10.2a7 7 0 1 1 14 0Z" />
          <circle cx="12" cy="10" r="2.2" />
        </svg>
      );
    case "model":
      return (
        <svg {...shared}>
          <path d="M4 18.5h16M5.5 15l4-4 3 2.5 5.8-7" />
          <path d="M15 6.5h3.5V10" />
        </svg>
      );
    case "alerts":
      return (
        <svg {...shared}>
          <path d="M12 3 21 20H3L12 3Z" />
          <path d="M12 9v4m0 3.2v.1" />
        </svg>
      );
    case "assistant":
      return (
        <svg {...shared}>
          <path d="M12 3.5v4m0 9v4M3.5 12h4m9 0h4M6 6l2.8 2.8m6.4 6.4L18 18m0-12-2.8 2.8m-6.4 6.4L6 18" />
          <circle cx="12" cy="12" r="2.2" />
        </svg>
      );
    case "reports":
      return (
        <svg {...shared}>
          <path d="M7 3.5h7l4 4v13H7a2 2 0 0 1-2-2v-13a2 2 0 0 1 2-2Z" />
          <path d="M14 3.5v5h5M8.5 13h7m-7 3.5h7" />
        </svg>
      );
    default:
      return (
        <svg {...shared}>
          <path d="M5 19V5m0 14h15" />
          <path d="m8 15 3-3 2.5 2 4.5-6" />
          <circle cx="8" cy="15" r=".7" fill="currentColor" />
        </svg>
      );
  }
}

export function SiteNav() {
  const path = usePathname();
  return (
    <nav
      aria-label="Primary navigation"
      className="sidebar-nav min-w-0 overflow-x-auto md:overflow-y-auto"
    >
      {groups.map((group) => (
        <section className="nav-group" key={group.label}>
          <h2 className="nav-group-label">{group.label}</h2>
          <ul className="nav-list">
            {group.items.map(({ label, href, icon }) => (
              <li key={href}>
                <Link
                  href={href}
                  aria-current={path === href ? "page" : undefined}
                  className="navlink whitespace-nowrap"
                >
                  <NavIcon name={icon} />
                  <span>{label}</span>
                </Link>
              </li>
            ))}
          </ul>
        </section>
      ))}
    </nav>
  );
}
