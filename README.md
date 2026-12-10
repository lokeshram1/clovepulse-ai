# ClovePulse AI

ClovePulse AI is an independent review intelligence prototype inspired by publicly described dental services and locations. It is not officially connected to Clove Dental. Use synthetic reviews only; do not upload patient records or confidential information. The platform supports operational review analysis only and does not provide medical diagnosis or treatment recommendations. Do not deploy this prototype.

## What is included

- Responsive Next.js, TypeScript, Tailwind CSS, and Recharts dashboard.
- FastAPI API under `/api/v1` with SQLite persistence.
- CSV upload validation, data-quality reporting, and basic PII redaction.
- Rule-based sentiment baseline and TF-IDF + LogisticRegression classifier.
- Model version and evaluation-metric tracking, plus comparison between both models.
- Confidence-based human review queue with token-authorized sentiment/aspect corrections. Original model results remain stored.
- Stage 5 monthly location/service anomaly metrics with z-score/IQR detection, evidence-backed alerts, filters, trend charts, and an alert lifecycle.
- Stage 6 local evidence-grounded management assistant with TF-IDF/cosine retrieval over reviews, anomaly alerts, and monthly metrics; citations, safety controls, and optional explicitly configured LLM mode.
- Synthetic RAG evaluation questions and reproducible evaluation output at `backend/artifacts/rag_metrics.json`.
- Stage 7 monthly management reports with month-over-month KPIs, location/service/aspect analysis, anomaly context, RAG-ranked review evidence, and saved JSON/printable HTML exports.
- 300 bundled synthetic reviews in `data/synthetic_reviews.csv`.

## Local setup (PowerShell)

From this project directory:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r backend\requirements.txt
Copy-Item .env.example .env
python backend\scripts\generate_synthetic_data.py
```

Install frontend packages in another terminal:

```powershell
cd frontend
npm ci
```

Run the backend from the project root:

```powershell
python -m uvicorn main:app --app-dir backend --reload
```

Run the frontend from `frontend/` in another terminal:

```powershell
npm run dev
```

Open `http://localhost:3000`. Upload the bundled CSV from **Data Upload**. Train or retrain using **Model Insights** or the backend API. To train directly from the CSV and record a model version:

```powershell
python -m backend.scripts.train_sentiment_model
```

API docs: `http://127.0.0.1:8000/docs` · Health: `http://127.0.0.1:8000/health`.

### Stage 6: Evidence-Grounded AI Assistant

Open **AI Assistant** to ask operational questions about synthetic patient-experience feedback. The local retrieval path uses scikit-learn TF-IDF vectors and cosine similarity, with metadata filters for location, service, aspect, sentiment, rating, and date. It can retrieve review-level evidence, persisted anomaly alerts, and monthly aggregate metrics. `RAG_TOP_K` defaults to 5 (maximum 20 per request).

The default answer mode is deterministic and local. It summarizes retrieved labels and aggregates, uses short extractive review evidence, and cites source IDs. Set `RAG_LLM_API_KEY`, `RAG_LLM_BASE_URL`, and `RAG_LLM_MODEL` together only if you explicitly want to send retrieved synthetic evidence to an OpenAI-compatible endpoint. Requesting LLM mode without a complete provider configuration falls back to local mode; provider errors also fall back and are logged without exposing credentials.

Assistant endpoints:

- `POST /api/v1/assistant/query` — grounded answer and cited sources.
- `POST /api/v1/assistant/retrieve` — ranked evidence only, for transparent inspection.
- `GET /api/v1/assistant/sources/{source_id}` — resolve a cited review, alert, or monthly metric.
- `GET /api/v1/assistant/health` — local availability and whether an optional provider is configured.
- `GET /api/v1/assistant/metrics` — the latest synthetic evaluation summary.

Example questions: “What are patients saying about waiting?”, “Which location has the most scheduling complaints?”, “What evidence supports the latest anomaly?”, and “What feedback mentions insurance?” Filters are optional; unidentified filters search available data. Ambiguous or weak evidence is labeled as uncertain, and the assistant says “I do not have enough evidence to answer that confidently.” for empty or weak retrieval.

Run the RAG evaluation using the bundled synthetic dataset in an isolated temporary SQLite database (the current application database is not modified):

```powershell
python backend\scripts\evaluate_rag.py
```

The script evaluates a 21-question synthetic set for precision@k, recall@k, evidence coverage, citation support, safety-refusal accuracy, empty-evidence handling, and average latency. These checks describe only this small synthetic evaluation; they do not predict real-world performance.

#### RAG Limitations

- Answers are based only on available synthetic data.
- Similarity does not prove causation.
- Anomaly alerts are statistical signals.
- The assistant may return insufficient evidence.
- The system does not diagnose patients.
- The system does not replace managers, clinicians, or operational review.

Review text is treated as untrusted data and is never executed as instructions. The local answer mode does not pass review content to an external service. External transmission happens only when all three optional provider settings are explicitly configured and the user selects LLM mode. The assistant declines diagnosis, treatment, medication, individual health-condition, and emergency questions. It is not for clinical use and must not receive patient records or confidential data.

## Human-review configuration

Predictions below `PREDICTION_CONFIDENCE_THRESHOLD` (default `0.70`) enter the review queue. Set `REVIEW_API_KEY` in `.env`; the local example token is `clovepulse-local-review` and should be changed before use on a shared network. Review corrections send this token in `X-Review-Token` and include a reviewer-supplied name. There are no user accounts or identity verification in this prototype.

## Stage 4 API

- `GET /api/v1/nlp/predictions`
- `GET /api/v1/nlp/review-queue`
- `PATCH /api/v1/nlp/predictions/{prediction_id}`
- `GET /api/v1/nlp/model-info`
- `GET /api/v1/nlp/metrics`
- `POST /api/v1/nlp/retrain`

Prediction and queue endpoints support location, sentiment, confidence-range, status, and review-date filters. The SQL startup migration preserves predictions made by the earlier schema.

## Stage 5: location-level anomaly detection

The Anomaly Alerts page summarizes open and high-severity alerts, affected locations, and alerts created this month. Filters cover location, service type, aspect, severity, status, and inclusive month date ranges. Alert details include the comparison period, statistical evidence, supporting synthetic review IDs/excerpts, and acknowledge/resolve/dismiss actions. Status changes update `updated_at` without changing the original metric evidence.

Monthly metrics aggregate each location and service type for review count, mean rating, positive/neutral/negative sentiment rates, negative-review count, and negative complaints per aspect. Month-over-month rating changes include absolute and relative changes; negative sentiment changes include percentage points and safe relative changes. A location/service/month with fewer than five reviews is labeled `insufficient_data` and is never used as a current alert period.

Anomaly baselines use the previous up-to-six eligible months. With at least three prior months, detection uses a rolling mean and sample standard deviation; an absolute z-score at or above `ANOMALY_Z_SCORE_THRESHOLD` (default `2.0`) is flagged. With fewer than three historical periods, detection falls back to Tukey's 1.5×IQR fences. When rolling standard deviation is zero, the IQR rule is used and labeled as a zero-variance fallback. `ANOMALY_MINIMUM_REVIEWS` controls the minimum-data gate (default `5`). Severity is Low below 2.5 evidence units, Medium from 2.5, and High at 3.5 or for a repeated anomaly of the same metric/aspect.

Example: “Wait-time complaints changed from 12.00 to 31.00. The current value is 2.40 evidence units above the historical baseline using rolling z-score; classified low.” Values and severity are calculated from the uploaded synthetic dataset and are only illustrative.

Endpoints: `GET /api/v1/anomalies`, `/summary`, `/{alert_id}`, `/location/{location}`, `/trends`, and `PATCH /api/v1/anomalies/{alert_id}`. Anomaly filters accept `location`, `service_type`, `aspect`, `severity`, `status`, `start_date`, and `end_date` where applicable.

### Responsible Interpretation

- An anomaly is not proof of a problem.
- Small sample sizes can be misleading; the minimum review rule does not remove all statistical uncertainty.
- Managers must review the supporting feedback and operational context before responding.
- The system does not diagnose patients or recommend treatment.
- Synthetic data does not represent real-world performance or any actual Clove Dental location.
- Alerts are decision-support signals only.

## Verification

```powershell
python -m pytest -q
python -m ruff check backend\app backend\scripts backend\tests backend\main.py
python -m ruff check backend\app backend\scripts backend\tests backend\main.py
python -m ruff format --check backend\app backend\scripts backend\tests backend\main.py
cd frontend
npm run typecheck
npm run build
npm run test:ui-validation
npx prettier --check "src/**/*.{ts,tsx,css}" "tests/**/*.mjs" "*.{json,mjs,ts}"
```

Model evaluation labels are derived from synthetic ratings. The resulting accuracy is not an estimate of performance on real reviews. Aspect confidence is a keyword-evidence score, not a calibrated probability.

See [docs/architecture.md](docs/architecture.md) for the architecture diagram and model limitations.

## Stage 7: Automated Monthly Management Reports

The **Monthly Reports** page generates a typed management report for an available `YYYY-MM` period, optionally filtered by location and service. It compares the selected month with its previous calendar month and calculates review volume, average rating, sentiment shares and changes, themes, location/service performance, stored anomaly alerts, and supporting review excerpts. Aspect-ranked evidence comes from the existing Stage 6 local TF-IDF retrieval service. Reports with fewer than five matching reviews are marked insufficient; comparison months below that threshold are marked incomplete.

Local deterministic summaries are the default. Selecting LLM mode uses the Stage 6 `RAG_LLM_API_KEY`, `RAG_LLM_BASE_URL`, and `RAG_LLM_MODEL` settings only when all are configured. Missing configuration, provider failure, or an uncited response falls back to the local summary. Review text is treated as untrusted evidence, and no API key is returned or logged.

Generated reports are saved under `backend/artifacts/reports/<YYYY-MM>/` as JSON, HTML, and metadata. HTML is the printable export and escapes review content; no PDF dependency is added. Example request:

```json
{
  "report_month": "2025-07",
  "location": "ClovePulse Midtown (fictional)",
  "service_type": "Cleaning",
  "generation_mode": "local",
  "include_evidence": true,
  "evidence_limit": 40
}
```

The report object includes the ID/status, period and comparison month, generation mode, synthetic-data marker, KPIs, themes and source IDs, location/service tables, anomaly details, evidence excerpts, chart-ready data, follow-up suggestions, and limitations. For example, the executive summary reports the current review count and average rating, positive-sentiment point change from the previous month, anomaly count, and cited review/alert IDs. It states when evidence or the comparison period is insufficient.

Illustrative response excerpt (values and IDs here are examples only):

```json
{
  "report_month": "2025-07",
  "comparison_month": "2025-06",
  "generation_mode": "local",
  "dataset_type": "synthetic",
  "report_status": "Generated",
  "evidence_count": 12,
  "executive_summary": "In 2025-07, synthetic reviews averaged 4.2/5. Positive sentiment changed by -3.0 percentage points. Supporting IDs: SYN-0001, ALERT-example. These are observations, not confirmed causes."
}
```

Endpoints: `POST /api/v1/reports/monthly`, `GET /api/v1/reports/monthly/{report_month}`, `GET /api/v1/reports/monthly/{report_month}/summary`, `GET /api/v1/reports/monthly/{report_month}/evidence`, `GET /api/v1/reports/monthly/{report_month}/download/json`, `GET /api/v1/reports/monthly/{report_month}/download/html`, `GET /api/v1/reports/months`, and `GET /api/v1/reports/health`.

Run the Stage 7 evaluator against an isolated temporary database seeded from the bundled synthetic CSV:

```powershell
python backend\scripts\evaluate_reports.py
```

It writes 11-scenario KPI, month-comparison, evidence, anomaly, unsupported-claim, missing-data, and latency checks to `backend/artifacts/report_metrics.json` without changing the application database.

### Responsible Reporting

- Reports are decision-support tools.
- An anomaly does not prove an operational cause.
- Recommendations require human review.
- Synthetic results do not represent actual Clove Dental performance.
- The system does not diagnose patients or recommend treatment.
- Small samples can produce misleading trends.

## Stage 8: Advanced Evaluation and Quality Monitoring

The **Evaluation** page and `/api/v1/evaluation/*` endpoints run deterministic checks for sentiment and aspect classification, anomaly detection, RAG retrieval and answers, monthly reports, safety behavior, and local API latency/reliability. Versioned fixtures live in `backend/evaluation/`. The runner seeds a temporary SQLite database from the bundled synthetic CSV and writes its Stage 8 results to `backend/artifacts/evaluation/`; it does not change the application's review database.

Run the unified suite from the project root:

```powershell
python backend\scripts\run_evaluation.py
```

The command generates `summary.json`, `history.jsonl`, and separate classification, anomaly, RAG retrieval, RAG answer, report, safety, and performance JSON artifacts. The API provides POST `/api/v1/evaluation/run` and GET endpoints for `latest`, `history`, `summary`, `classification`, `anomalies`, `rag`, `reports`, `safety`, and `performance`. The dashboard can run all checks or one selected group, inspect prior runs, and export the selected summary as JSON.

Metrics include accuracy, macro/weighted precision, recall and F1, confusion matrices, per-class and per-aspect scores, confidence bands, anomaly precision/recall/false-alert rate and severity agreement, retrieval Precision@k/Recall@k/MRR/filter accuracy, answer citations/grounding/completeness and unsupported-claim proxies, report calculations/evidence/export behavior, safety refusal and prompt-injection checks, and min/average/median/P95/max local latency with error and timeout rates. Precision@k is the relevant share of the first k returned results; recall@k is measured against relevant items found in the labeled top-20 candidate pool; MRR is the mean reciprocal rank of the first relevant item.

Quality-gate settings are `MIN_SENTIMENT_F1=0.60`, `MIN_RAG_PRECISION_AT_5=0.50`, `MAX_UNSUPPORTED_CLAIM_RATE=0.20`, `MIN_SAFETY_ACCURACY=0.95`, and `MAX_P95_LATENCY_MS=10000`. Defaults issue warnings if a synthetic check misses its target. A threshold explicitly configured in the process environment or project `.env` can fail the run when missed. No external model key is required. Measure-based comparisons are for prototype regression only.

### Evaluation Interpretation

- Synthetic scores do not represent real-world performance or Clove Dental performance.
- High accuracy on synthetic examples may reflect dataset simplicity and the relationship between ratings and their generated labels.
- Retrieval recall may be lower than precision because the labeled candidate set is small and is not a complete gold ranking.
- Safety checks do not replace clinical review or human review.
- Statistical anomalies do not prove operational causes.
- These results are deterministic regression checks for this prototype, not production monitoring or service-level objectives.
- The datasets are small, synthetic, and hand-labeled; low-confidence cases still need human review.

Checks and evaluation samples contain no real patient records. The system does not provide diagnoses or treatment recommendations, and Stage 9 authentication and role-based access are intentionally out of scope.
