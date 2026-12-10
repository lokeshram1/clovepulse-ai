import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import test from "node:test";

const page = await readFile(
  new URL("../src/app/evaluation/page.tsx", import.meta.url),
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

test("evaluation status, metric cards, and confusion matrix render", () => {
  assert.match(navigation, /Evaluation/);
  assert.match(page, /Overall status/);
  assert.match(page, /Passed with warnings/);
  assert.match(page, /Accuracy/);
  assert.match(page, /Confusion matrix/);
  assert.match(page, /Per-class \/ per-aspect/);
});

test("evaluation page exposes warnings, failures, run controls, and JSON export", () => {
  assert.match(page, /Warning/);
  assert.match(page, /Failed quality gates/);
  assert.match(page, /Run evaluation/);
  assert.match(page, /runEvaluation\(/);
  assert.match(page, /Export JSON/);
  assert.match(page, /URL\.createObjectURL/);
});

test("evaluation limitations are visible and typed API routes are available", () => {
  assert.match(page, /Evaluation limitations/);
  assert.match(page, /not\s+production\s+monitoring/);
  for (const route of [
    "/evaluation/latest",
    "/evaluation/history",
    "/evaluation/run",
  ]) {
    assert.ok(api.includes(route), `missing ${route}`);
  }
});
