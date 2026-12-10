import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import test from "node:test";

const page = await readFile(
  new URL("../src/app/reports/page.tsx", import.meta.url),
  "utf8",
);
const api = await readFile(
  new URL("../src/lib/api.ts", import.meta.url),
  "utf8",
);
const navigation = await readFile(
  new URL("../src/components/site-nav.tsx", import.meta.url),
  "utf8",
);

test("monthly reporting page is navigable and contains generate, loading, empty, and error states", () => {
  assert.match(navigation, /Monthly Reports/);
  assert.match(navigation, /\/reports/);
  assert.match(page, /Reporting month/);
  assert.match(page, /Generate report/);
  assert.match(page, /Generating report/);
  assert.match(page, /No reportable months yet/);
  assert.match(page, /role="alert"/);
});

test("monthly report displays KPIs, anomalies, evidence, and insufficient-data states", () => {
  for (const value of [
    "Total reviews",
    "Average rating",
    "Positive sentiment",
    "Negative sentiment",
    "Open anomalies",
    "Location performance",
    "Anomaly alerts",
    "Supporting evidence",
    "Insufficient data",
  ]) {
    assert.ok(page.includes(value), `missing report element: ${value}`);
  }
});

test("monthly report export actions and typed APIs exist", () => {
  assert.match(page, /Download JSON/);
  assert.match(page, /Download HTML/);
  for (const endpoint of [
    "/api/v1/reports/monthly",
    "/download/${format}",
    "/api/v1/reports/months",
  ]) {
    assert.ok(api.includes(endpoint), `missing API endpoint ${endpoint}`);
  }
});
