import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import test from "node:test";

const page = await readFile(
  new URL("../src/app/anomalies/page.tsx", import.meta.url),
  "utf8",
);
const api = await readFile(
  new URL("../src/lib/api.ts", import.meta.url),
  "utf8",
);

test("anomaly page includes loading, empty, insufficient, error, and success states", () => {
  assert.match(page, /Loading monthly metrics and alerts/);
  assert.match(page, /No anomaly alerts match these filters/);
  assert.match(page, /Insufficient data for anomaly detection/);
  assert.match(page, /role="alert"/);
  assert.match(page, /role="status"/);
  assert.match(page, /Alert \$\{next\.toLowerCase\(\)\}/);
});

test("anomaly filters include location, service, aspect, severity, status, and date range", () => {
  for (const key of [
    "location",
    "service_type",
    "aspect",
    "severity",
    "status",
    "start_date",
    "end_date",
  ]) {
    assert.match(page, new RegExp(`${key}`));
  }
  assert.match(api, /\/api\/v1\/anomalies\/summary/);
  assert.match(api, /\/api\/v1\/anomalies\/trends/);
});

test("alert rows expose detail, evidence, chart, and lifecycle controls", () => {
  assert.match(page, /View details/);
  assert.match(page, /supporting_review_count/);
  assert.match(page, /supporting_reviews/);
  assert.match(page, /BarChart/);
  assert.match(page, /LineChart/);
  assert.match(page, /Acknowledged/);
  assert.match(page, /Resolved/);
  assert.match(page, /Dismissed/);
  assert.match(api, /updateAnomalyStatus/);
});
