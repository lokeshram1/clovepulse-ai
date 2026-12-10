import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import test from "node:test";

const page = await readFile(
  new URL("../src/app/page.tsx", import.meta.url),
  "utf8",
);
const locations = await readFile(
  new URL("../src/app/locations/page.tsx", import.meta.url),
  "utf8",
);
const reviews = await readFile(
  new URL("../src/app/reviews/page.tsx", import.meta.url),
  "utf8",
);
const model = await readFile(
  new URL("../src/app/model/page.tsx", import.meta.url),
  "utf8",
);
const queue = await readFile(
  new URL("../src/app/review-queue/page.tsx", import.meta.url),
  "utf8",
);
const reports = await readFile(
  new URL("../src/app/reports/page.tsx", import.meta.url),
  "utf8",
);
const anomalies = await readFile(
  new URL("../src/app/anomalies/page.tsx", import.meta.url),
  "utf8",
);
const upload = await readFile(
  new URL("../src/app/upload/page.tsx", import.meta.url),
  "utf8",
);
const nav = await readFile(
  new URL("../src/components/site-nav.tsx", import.meta.url),
  "utf8",
);

test("overview shows backend-linked metrics with loading, empty, and retry states", () => {
  for (const label of [
    "Total reviews",
    "Average rating",
    "Positive sentiment",
    "Negative sentiment",
    "Open anomalies",
    "Latest report",
    "Model evaluation",
    "Recent upload activity",
  ])
    assert.ok(page.includes(label), `missing ${label}`);
  assert.match(page, /aria-label="Loading dashboard"/);
  assert.match(page, /No reviews are stored yet/);
  assert.match(page, /role="alert"/);
  assert.match(page, /Retry/);
  assert.match(page, /title=\{card.note\}/);
});

test("navigation exposes the active page and remains horizontally scrollable", () => {
  assert.match(nav, /aria-label="Primary navigation"/);
  assert.match(nav, /aria-current=\{path === href \? "page"/);
  assert.match(nav, /overflow-x-auto/);
});

test("upload page clearly limits use to synthetic data", () => {
  assert.match(upload, /Use synthetic review data only/i);
  assert.match(upload, /Never upload real patient records/i);
  assert.match(locations, /aria-label="Loading locations"/);
  assert.match(locations, /Retry/);
});

test("data pages provide retry actions and announce loading states", () => {
  for (const [name, source] of [
    ["reviews", reviews],
    ["model", model],
    ["queue", queue],
    ["reports", reports],
    ["anomalies", anomalies],
  ]) {
    assert.match(source, /Retry/, `${name} page should expose a retry action`);
    assert.match(
      source,
      /role="status"/,
      `${name} page should announce loading or success`,
    );
  }
});
