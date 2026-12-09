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
  DB --> API
  API --> UI
```

The database access boundary is in `backend/app/db`; table definitions and SQL can be replaced with PostgreSQL-specific persistence without coupling route handlers to the frontend. The TF-IDF model is a transparent baseline, not clinical NLP. Its training labels are derived from synthetic review ratings, so its metrics measure agreement with that proxy labeling scheme.

Stage 4 stores prediction confidence, aspect evidence, model name/version, status, creation time, and human-review metadata. Predictions under `PREDICTION_CONFIDENCE_THRESHOLD` (default `0.70`) enter the review queue. Corrections require the `X-Review-Token` configured by `REVIEW_API_KEY`; the default is for local prototype use and should be changed for any shared environment. Original sentiment and aspect outputs are retained in `original_sentiment` and `original_detected_aspects`. Retraining adds a model-version record with the timestamp, training row count, and held-out metrics; the active model is compared with the rule-based baseline.

Aspect confidence is a keyword-evidence heuristic. It is not calibrated probability and should not be read as certainty about a clinical matter. The review workflow supports operational classification only and must not be used for diagnosis or treatment decisions.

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
