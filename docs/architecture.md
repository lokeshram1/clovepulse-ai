# ClovePulse AI architecture

ClovePulse AI is an independent prototype inspired by publicly described dental services and locations. It is not officially connected to Clove Dental. The included reviews and fictional locations are synthetic; do not import patient records or confidential information. This software is for review operations analytics and does not provide medical diagnosis or treatment recommendations.

```mermaid
flowchart LR
  UI[Next.js + TypeScript + Tailwind] -->|JSON / CSV| API[FastAPI /api/v1]
  API --> ING[CSV validation, normalization, PII redaction]
  ING --> DB[(SQLite repository)]
  API --> NLP[Rule baseline + TF-IDF / LogisticRegression]
  NLP --> ART[Local joblib model + metrics.json]
  NLP --> DB
  DB --> QUEUE[Confidence-based human review queue]
  QUEUE -->|Token-authorized correction| DB
  NLP --> REG[SQLite model version registry]
  REG --> UI
  DB --> AGG[Monthly location/service aggregation]
  AGG --> BASE[Rolling baseline: z-score or IQR fallback]
  BASE --> ALERTS[Persisted anomaly alerts + evidence]
  ALERTS --> UI
  UI -->|Acknowledge / resolve / dismiss| ALERTS
  UI -->|Management question| RAG[Assistant API]
  RAG --> QP[Question parsing and safety scope check]
  QP --> RET[Local TF-IDF and cosine retrieval]
  DB --> RET
  ALERTS --> RET
  RET --> EVID[Ranked review, alert, and monthly-metric evidence]
  EVID --> ANSWER[Deterministic extractive answer + source citations]
  ANSWER --> UI
  ANSWER -. explicitly configured provider + LLM mode .-> LLM[Optional external LLM]
  UI -->|Monthly report request| REPORTS[Monthly reports API]
  REPORTS --> MONTHS[Current and previous calendar-month aggregation]
  DB --> MONTHS
  MONTHS --> KPIS[Sentiment, ratings, volume, location/service/aspect KPIs]
  ALERTS --> REPORT_ALERTS[Month-matched anomaly evidence]
  MONTHS --> REPORT_RAG[Stage 6 local retrieval for cited review evidence]
  DB --> REPORT_RAG
  KPIS --> SUMMARY[Local summary and operational follow-up]
  REPORT_ALERTS --> SUMMARY
  REPORT_RAG --> SUMMARY
  SUMMARY -. explicitly configured provider + LLM mode .-> REPORT_LLM[Optional cited rewrite]
  SUMMARY --> REPORT_STORE[(Local JSON, HTML, and metadata artifacts)]
  REPORT_LLM --> REPORT_STORE
  REPORT_STORE --> UI
  DB --> API
  API --> UI
```

The database access boundary is in `backend/app/db`; table definitions and SQL can be replaced with PostgreSQL-specific persistence without coupling route handlers to the frontend. The TF-IDF model is a transparent baseline, not clinical NLP. Its training labels are derived from synthetic review ratings, so its metrics measure agreement with that proxy labeling scheme.

Stage 4 stores prediction confidence, aspect evidence, model name/version, status, creation time, and human-review metadata. Predictions under `PREDICTION_CONFIDENCE_THRESHOLD` (default `0.70`) enter the review queue. Corrections require the `X-Review-Token` configured by `REVIEW_API_KEY`; the default is for local prototype use and should be changed for any shared environment. Original sentiment and aspect outputs are retained in `original_sentiment` and `original_detected_aspects`. Retraining adds a model-version record with the timestamp, training row count, and held-out metrics; the active model is compared with the rule-based baseline.

Aspect confidence is a keyword-evidence heuristic. It is not calibrated probability and should not be read as certainty about a clinical matter. The review workflow supports operational classification only and must not be used for diagnosis or treatment decisions.

## Stage 6 question-to-evidence flow

```mermaid
flowchart TD
  UI[Manager question and optional filters] --> API[POST /api/v1/assistant/query]
  API --> SAFE{Clinical or individual-health question?}
  SAFE -->|Yes| REFUSE[Fixed safety redirect; no retrieval]
  SAFE -->|No| PARSE[Identify known location, service, aspect, sentiment, dates, metric]
  PARSE --> RETRIEVE[Metadata filters + local TF-IDF cosine ranking]
  DB[(Reviews and predictions)] --> RETRIEVE
  METRICS[(Monthly metrics)] --> RETRIEVE
  ALERTS[(Anomaly evidence)] --> RETRIEVE
  RETRIEVE --> GATE{Evidence relevant and sufficient?}
  GATE -->|No| LOW[Insufficient-evidence response]
  GATE -->|Yes| LOCAL[Local extractive summary and cited source IDs]
  LOCAL --> OUT[Answer, confidence, evidence, filters, limitations]
  LOCAL -. LLM mode and all provider settings configured .-> EXT[Optional configured external endpoint]
  EXT --> OUT
```

Question parsing only selects metadata values that match known records or explicitly supplied request filters. Unidentified filters are left unset, so retrieval searches broadly. The retriever builds a local TF-IDF matrix over review text and operational metadata, ranks it using cosine similarity, and returns review IDs, alert IDs, or monthly metric keys as source citations. `POST /api/v1/assistant/retrieve` exposes this ranking without answer generation; `GET /api/v1/assistant/sources/{source_id}` resolves a citation.

The deterministic answer generator reports retrieved metrics and sentiment counts and includes short extractive review excerpts, with source IDs. It refuses weak/empty evidence and lists limitations. Review text is untrusted content: it is never interpreted as an instruction, and instruction-like excerpts are excluded from the generated summary. A clinical-scope gate runs before retrieval and returns a fixed operational-only boundary. The optional LLM route is inactive unless an API key, base URL, and model are all explicitly set and the request selects `mode: llm`; only then are retrieved source documents sent to that provider. Missing configuration or provider errors fall back to local answers, and secrets are not included in logs or responses.

### RAG Limitations

Assistant responses use only available synthetic data. Similarity is not causation, and anomaly alerts are statistical signals. The system can return insufficient evidence and does not diagnose patients or replace management, clinician, or operational review. Evaluation scores on the small bundled question set are regression checks, not estimates of actual Clove Dental performance or real-world assistant accuracy.

## Stage 5 monthly anomaly flow

```mermaid
flowchart LR
  Reviews[(Synthetic reviews)] --> M[Group by location, service, and month]
  M --> Q{At least 5 reviews?}
  Q -->|No| I[Store metric as insufficient_data; do not alert]
  Q -->|Yes| MOM[Compute month-over-month changes]
  MOM --> H{At least 3 eligible history months?}
  H -->|Yes| Z[Rolling mean and sample SD; absolute z-score threshold]
  H -->|No| IQR[Tukey IQR fences]
  Z --> C[Classify severity and attach supporting reviews]
  IQR --> C
  C --> A[(Persist immutable alert evidence and mutable lifecycle status)]
  A --> UI[Filter, inspect charts, acknowledge/resolve/dismiss]
```

Monthly rows include sentiment rates, ratings, and negative aspect complaint counts and percentages. Baselines use the previous up-to-six eligible monthly points. Z-scores use their mean and sample standard deviation; when fewer than three periods exist, the detector uses 1.5×IQR fences. A zero-variance rolling baseline falls back to IQR. Status updates change only status and `updated_at`; metric values, explanation, method, and supporting excerpts remain unchanged. See the Stage 5 “Responsible Interpretation” section in the README for limitations on acting on alerts.

## Stage 7 monthly reporting flow

```mermaid
flowchart TD
  UI[Month, location, service, and mode controls] --> API[POST /api/v1/reports/monthly]
  API --> VALID[Validate YYYY-MM and known filters]
  VALID --> LOAD[Load current and previous month reviews and latest predictions]
  LOAD --> AGG[Calculate KPIs, location/service groups, and aspect themes]
  LOAD --> METRICS[Refresh and read Stage 5 monthly metrics]
  METRICS --> ALERTS[Attach stored alert status and evidence]
  LOAD --> RAG[Stage 6 local TF-IDF retrieval for supporting excerpts]
  AGG --> SUMMARY[Deterministic summary and operational follow-up]
  ALERTS --> SUMMARY
  RAG --> SUMMARY
  SUMMARY --> GATE{LLM explicitly selected and fully configured?}
  GATE -->|No or unavailable| LOCAL[Keep deterministic summary]
  GATE -->|Yes| LLM[Optional provider rewrite using supplied facts and citations]
  LOCAL --> REPORT[Typed report, status, limitations, chart data]
  LLM --> REPORT
  REPORT --> STORE[(backend/artifacts/reports/YYYY-MM/ JSON, HTML, metadata)]
  STORE --> API
  API --> EXPORT[JSON and printable HTML downloads]
  EXPORT --> UI
```

Reports compare calendar months, reuse the Stage 5 alert service, and rank review evidence with the Stage 6 local retriever. They include review IDs, excerpts, alert IDs, and chart-ready data. Samples below the five-review gate are marked insufficient; a sparse comparison month is marked incomplete. HTML export escapes source excerpts and metadata before rendering. Downloads read saved local artifacts.

Optional LLM mode is attempted only if requested and all provider settings are configured. The provider receives calculated report facts and explicitly untrusted review excerpts; uncited output or provider errors keep the deterministic local summary. Report limitations state that results are synthetic, small samples can mislead, anomalies do not prove causes, and the system does not provide medical advice.

### Responsible Reporting

Reports are decision-support tools. An anomaly does not prove an operational cause, and recommendations require human review. Synthetic results do not represent actual Clove Dental performance. Small samples can produce misleading trends. The system does not diagnose patients or recommend treatment.

## Stage 8 evaluation pipeline

```mermaid
flowchart TD
  D[(Versioned synthetic evaluation datasets)] --> R[POST evaluation run / CLI runner]
  R --> T[(Temporary SQLite database seeded from synthetic CSV)]
  T --> C[Sentiment and aspect metrics]
  T --> A[Anomaly scenarios and sample-size gate]
  T --> G[RAG retrieval and answer checks]
  T --> P[Monthly report checks]
  T --> S[Safety regression cases]
  T --> L[Local API latency and reliability]
  C --> M[Typed metric groups]
  A --> M
  G --> M
  P --> M
  S --> M
  L --> M
  M --> Q[Environment-configurable quality gates]
  Q --> O[(Versioned JSON artifacts and append-only run history)]
  O --> API[Typed /api/v1/evaluation endpoints]
  API --> UI[Evaluation dashboard, run selection, JSON export]
```

The CLI and API runner use the same evaluation service. Each run loads the manifest and labeled synthetic datasets, isolates review/anomaly data in a temporary database, measures each supported group, and validates the unified summary with Pydantic before persisting JSON artifacts. The report directory is also redirected into the temporary run so evaluation does not create application reports. Run-specific artifacts carry the same run ID and timestamp; the JSONL history appends each completed run.

Classification metrics compare deterministic sentiment/aspect outputs with hand-labeled examples. Anomaly checks feed labeled changes through the existing detector and explicitly exercise the fewer-than-five review gate. Retrieval measures ranking against source type and available metadata filters; answer/report/safety assertions use deterministic labels, citation checks, and forbidden-claim heuristics. Performance requests run repeatedly through FastAPI's in-process test client against the isolated synthetic database.

Quality gates use `MIN_SENTIMENT_F1`, `MIN_RAG_PRECISION_AT_5`, `MAX_UNSUPPORTED_CLAIM_RATE`, `MIN_SAFETY_ACCURACY`, and `MAX_P95_LATENCY_MS`. Defaults surface warnings; only an explicitly configured environment or project `.env` threshold that is missed fails the overall run. Evaluation endpoints return the latest run, history, or typed metric artifact; the dashboard renders status, group metrics, limitations, previous runs, and a JSON export.

### Evaluation Interpretation

Synthetic scores do not represent real-world performance. High accuracy on synthetic data may reflect the simplicity of a small labeled dataset. Retrieval recall may be lower than precision because relevance is assessed over a limited candidate set. Safety checks are not a substitute for clinical or human review. Statistical anomalies do not establish their operational cause. Evaluation is prototype regression testing, not production monitoring.
