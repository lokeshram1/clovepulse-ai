import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import test from "node:test";

const page = await readFile(
  new URL("../src/app/assistant/page.tsx", import.meta.url),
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

test("assistant navigation, question submission, and loading/error/empty states exist", () => {
  assert.match(navigation, /AI Assistant/);
  assert.match(navigation, /\/assistant/);
  assert.match(page, /Ask assistant/);
  assert.match(page, /Searching evidence/);
  assert.match(page, /role="alert"/);
  assert.match(page, /Your evidence-backed answer will appear here/);
  assert.match(page, /No supporting evidence was retrieved/);
});

test("assistant page exposes filters, answer states, safety response, and evidence details", () => {
  for (const token of [
    "Location",
    "Service type",
    "Aspect",
    "Sentiment",
    "Rating",
    "Anomaly severity",
    "From",
    "To",
    "Top results",
  ]) {
    assert.ok(page.includes(token), `missing UI control ${token}`);
  }
  assert.match(page, /Safety redirect/);
  assert.match(page, /View Retrieval Details/);
  assert.match(page, /Similarity/);
  assert.match(page, /Open review details/);
  assert.match(page, /Clear conversation/);
});

test("typed APIs cover query, raw retrieval, source details, health, and evaluation", () => {
  for (const functionName of [
    "queryAssistant",
    "retrieveAssistant",
    "getAssistantSource",
    "getAssistantHealth",
    "getRagEvaluation",
  ]) {
    assert.ok(api.includes(functionName));
  }
  assert.match(api, /source_type: "review" \| "anomaly" \| "monthly_metric"/);
});
