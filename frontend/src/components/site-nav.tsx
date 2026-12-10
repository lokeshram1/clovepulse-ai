"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

const items = [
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
] as const;

export function SiteNav() {
  const path = usePathname();
  return (
    <nav
      aria-label="Primary navigation"
      className="min-w-0 flex-1 flex md:flex-col gap-1 overflow-x-auto"
    >
      {items.map(([label, href, icon]) => (
        <Link
          key={href}
          href={href}
          aria-current={path === href ? "page" : undefined}
          className="navlink whitespace-nowrap"
        >
          <span aria-hidden="true">{icon}</span>
          <span>{label}</span>
        </Link>
      ))}
    </nav>
  );
}
