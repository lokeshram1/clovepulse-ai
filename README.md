# ClovePulse AI

ClovePulse AI is an independent full-stack portfolio prototype for turning review feedback into inspectable operational signals. It is inspired by a general healthcare operations use case, but it is **not officially connected to Clove Dental** and does not use its logo, proprietary assets, or systems. The bundled records and locations are synthetic. Do not upload real patient records, confidential information, or identifiable data. This system does not provide medical diagnosis or treatment advice and is not deployed.

## Business problem and objective

Review teams can receive more feedback than they can efficiently sort and summarize. This prototype demonstrates a workflow that validates review CSVs, classifies sentiment and aspects, routes uncertain predictions to a human, highlights unusual monthly patterns, retrieves evidence for operational questions, and produces a monthly management report. The objective is to demonstrate a traceable AI engineering workflow with uncertainty, evidence, privacy boundaries, and regression checks made visible.

## Key capabilities

- CSV validation, duplicate checks, and basic email/phone/name redaction.
- Rating-derived rule baseline and TF-IDF + LogisticRegression sentiment classification, with model versions and comparison metrics.
- Keyword-based aspect detection and prediction confidence; low-confidence items enter the human-review queue.
- Human corrections are timestamped and attributed while original predictions are retained.
- Monthly location/service metrics and anomaly alerts using rolling z-scores or IQR fallback, minimum sample checks, and evidence excerpts.
- Local TF-IDF/cosine RAG over synthetic review, anomaly, and monthly metric records, with source IDs, uncertainty, and safety refusals. Optional compatible LLM use is disabled unless explicitly configured.
- Evidence-backed monthly management reports with JSON and printable HTML exports.
- Unified Stage 8 evaluation for classification, aspects, anomalies, retrieval, answers, reports, safety, and local API latency.
- Responsive dashboard pages for overview, review analysis, locations, model insights, human review, anomaly alerts, the assistant, monthly reports, and evaluation.

## Architecture overview

```mermaid
flowchart LR
  CSV[Synthetic CSV] --> ING[FastAPI ingestion and redaction]
  ING --> DB[(Local SQLite)]
  DB --> NLP[Sentiment and aspect pipeline]
  NLP --> REVIEW[Human review queue]
  DB --> ANOM[Monthly anomaly detection]
  DB --> RAG[Local evidence retrieval and answer]
  DB --> REPORT[Monthly report generator]
  DB --> EVAL[Isolated synthetic evaluation runner]
  NLP --> UI[Next.js TypeScript dashboard]
  REVIEW --> UI
  ANOM --> UI
  RAG --> UI
  REPORT --> UI
  EVAL --> UI
```

The browser calls the versioned `/api/v1` FastAPI routes. SQLite is accessed through a connection context manager; evaluation uses a temporary database and report directory. Detailed flows and limitations are in [docs/architecture.md](docs/architecture.md).

## Technology stack

- Backend: Python, FastAPI, Pydantic, SQLite, pandas, scikit-learn, pytest, Ruff.
- Frontend: Next.js, React, TypeScript, Tailwind CSS, Recharts, Node test runner, Prettier.
- Evaluation: versioned JSON fixtures, deterministic metric calculations, temporary SQLite, typed API artifacts.
- Runtime model mode is local by default. No external LLM key is required.

## Project stages completed

- **Stages 1–3:** application foundation, synthetic ingestion/storage, review and NLP dashboard.
- **Stage 4:** confidence-aware model comparison, version tracking, and human review.
- **Stage 5:** location/service monthly anomaly detection.
- **Stage 6:** evidence-grounded RAG and safety boundaries.
- **Stage 7:** monthly management reports and exports.
- **Stage 8:** integrated evaluation and quality monitoring.
- **Stage 9:** authentication and role-based access are intentionally omitted.
- **Stage 10:** final quality, documentation, and portfolio readiness review.

## Local setup

Requirements: Python 3.11+, Node.js/npm, and PowerShell. Run from the project root. No Docker is used.

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r backend\requirements.txt
Copy-Item .env.example .env
```

Install frontend dependencies in a separate terminal:

```powershell
cd frontend
npm ci
```

The repository includes `data/synthetic_reviews.csv`. Regenerate it only if a new synthetic fixture is desired:

```powershell
python backend\scripts\generate_synthetic_data.py
```

## Run the backend

From the project root with the virtual environment activated:

```powershell
python -m uvicorn main:app --app-dir backend --reload
```

The API is available at `http://127.0.0.1:8000`; interactive API documentation is at [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs), and health is [http://127.0.0.1:8000/health](http://127.0.0.1:8000/health).

## Run the frontend

From `frontend/`:

```powershell
npm run dev
```

Open [http://localhost:3000](http://localhost:3000). The local frontend defaults to the API at `http://127.0.0.1:8000`. Use **Data Upload** to load the bundled synthetic CSV, then inspect results in the other pages.

## Configuration

Copy `.env.example` to `.env`. The example values below work for local use:

| Variable | Purpose | Default |
| --- | --- | --- |
| `DATABASE_PATH` | SQLite database path | `backend/data/clovepulse.sqlite3` |
| `MODEL_DIR` | Local model and metrics directory | `backend/artifacts` |
| `REPORT_DIR` | Generated monthly report directory | `backend/artifacts/reports` |
| `SEED_SYNTHETIC_DEMO_DATA` | Seed an empty deployment database from backend's bundled synthetic CSV and train the demo model | `false` |
| `CORS_ORIGINS` | Allowed local browser origins | `localhost:3000`, `127.0.0.1:3000` |
| `PREDICTION_CONFIDENCE_THRESHOLD` | Low-confidence review cutoff | `0.70` |
| `REVIEW_API_KEY` | Prototype review-update token | example token only; non-production |
| `ANOMALY_Z_SCORE_THRESHOLD` | Rolling z-score alert cutoff | `2.0` |
| `ANOMALY_MINIMUM_REVIEWS` | Minimum monthly reviews | `5` |
| `RAG_TOP_K` | Default evidence count | `5` |
| `RAG_LLM_API_KEY`, `RAG_LLM_BASE_URL`, `RAG_LLM_MODEL` | Optional external compatible model | unset; local mode works without them |

Evaluation thresholds are `MIN_SENTIMENT_F1`, `MIN_RAG_PRECISION_AT_5`, `MAX_UNSUPPORTED_CLAIM_RATE`, `MIN_SAFETY_ACCURACY`, and `MAX_P95_LATENCY_MS`. Defaults create warnings if missed; an explicitly configured threshold can fail the run. Never commit `.env` or share the example review token. The review token is not account authentication and is not suitable for a shared or production deployment.

## API and feature guide

Full request/response schemas are exposed through FastAPI `/docs`. Key routes include:

- Reviews and ingestion: `GET /api/v1/dashboard`, `GET /api/v1/reviews`, `POST /api/v1/reviews/upload`, `GET /api/v1/reviews/data-quality`, `GET /api/v1/locations`, `GET /api/v1/services`.
- NLP and review: `POST /api/v1/nlp/predict`, `GET /api/v1/nlp/predictions`, `GET /api/v1/nlp/review-queue`, `PATCH /api/v1/nlp/predictions/{prediction_id}`, `GET /api/v1/nlp/model-info`, `GET /api/v1/nlp/metrics`, `POST /api/v1/nlp/retrain`.
- Anomalies: `GET /api/v1/anomalies`, `/summary`, `/trends`, `/location/{location}`, `GET /api/v1/anomalies/{alert_id}`, and `PATCH /api/v1/anomalies/{alert_id}`.
- Assistant: `POST /api/v1/assistant/query`, `POST /api/v1/assistant/retrieve`, `GET /api/v1/assistant/sources/{source_id}`, and `GET /api/v1/assistant/health`.
- Reports: `POST /api/v1/reports/monthly`, report summary/evidence/download routes, `GET /api/v1/reports/months`.
- Evaluation: `POST /api/v1/evaluation/run`; `GET /api/v1/evaluation/latest`, `/history`, `/summary`, `/classification`, `/anomalies`, `/rag`, `/reports`, `/safety`, `/performance`.

## Example management questions

- “What are the main synthetic wait-time complaints?”
- “Which fictional location has more scheduling complaints in the available reviews?”
- “What evidence supports the latest anomaly alert?”
- “What feedback mentions insurance coverage?”

Questions are operational only. The assistant can decline clinical questions or say it lacks evidence. Similarity does not establish causation.

## Example anomaly

An illustrative alert might say: “Wait-time complaint share is above the location’s historical baseline; the current month has enough review volume and is flagged by a rolling z-score.” The review excerpts and comparison values are synthetic signals for a manager to inspect. An alert does not explain why the metric changed or prove that a process is failing.

## Example monthly report

Reports compare the selected `YYYY-MM` period with the preceding month and include review volume, average rating, sentiment shares, location/service groupings, themes, anomaly references, and supporting review IDs. Example local request:

```json
{
  "report_month": "2025-07",
  "generation_mode": "local",
  "include_evidence": true,
  "evidence_limit": 20
}
```

The response identifies itself as synthetic and provides JSON and printable HTML downloads after generation. Values in bundled examples are illustrative and do not describe a real clinic.

## Evaluation commands and interpretation

Run all backend tests from `backend/`:

```powershell
python -m pytest -q
```

Run the unified evaluation from the project root:

```powershell
python backend\scripts\run_evaluation.py
```

It generates Stage 8 metric JSON files and `summary.json` under `backend/artifacts/evaluation/`; runs append to `history.jsonl`. Separate legacy RAG/report evaluator scripts are also available under `backend/scripts/`. Frontend checks are documented in the Verification section below.

### Evaluation Interpretation

- Synthetic scores do not represent real-world or Clove Dental performance.
- High accuracy can reflect the simplicity and rating-derived labels of the small synthetic fixtures.
- Retrieval recall can be lower than precision because relevance is judged against a limited candidate set.
- Safety checks are not a substitute for clinical review or human oversight.
- Statistical anomalies do not prove operational causes.
- Evaluation is deterministic regression testing for a prototype, not production monitoring.

## Privacy, safety, and known limitations

- Use synthetic data only. Basic pattern redaction does not make a real patient record safe to upload.
- Do not put patient identifiers, clinical histories, credentials, confidential data, or secrets into CSVs or questions.
- No diagnosis, treatment plan, medication guidance, or emergency assessment is provided.
- Review queue token protection is a local prototype mechanism only; there are no accounts, identity verification, roles, or audit controls for shared use.
- Aspect detection is keyword-based. Confidence is a model score or keyword evidence, not necessarily a calibrated probability.
- Labeled datasets are small. Synthetic evaluation and local latency values do not establish generalization, uptime, or production throughput.
- Reports and anomaly alerts are decision-support outputs and need contextual human review.
- Optional LLM mode can send retrieved snippets to the explicitly configured provider. It is off by default; local mode makes no external model request.

## Why this project is AI Engineer-level

This project demonstrates more than a single model call: data ingestion and validation; PII redaction; sentiment and aspect classification; model/version evaluation; uncertainty routing and human-in-the-loop review; statistical anomaly detection; RAG retrieval; evidence-grounded generation and citations; safety controls; automated monthly reporting; deterministic regression evaluation; and full-stack AI application design. It also makes limitations and review paths part of the product rather than hiding them behind a score.

## Future improvements

- Add authentication, roles, and immutable reviewer audit trails before any shared deployment.
- Replace hand-labeled synthetic fixtures with properly authorized, minimized, and governance-reviewed datasets if a real project ever requires them.
- Validate classifiers with human-labeled external holdouts, calibration studies, subgroup analysis, and drift monitoring.
- Add background jobs, database migrations, rate limits, structured operational metrics, backups, and monitored error handling.
- Conduct security, privacy, accessibility, and clinical-scope reviews before broader use.

## Deployment status

The project can be deployed as separate frontend and backend services for a synthetic portfolio demo. Set `SEED_SYNTHETIC_DEMO_DATA=true` on a fresh backend instance to load the bundled sample, train its demo model, and initialize anomaly summaries. This seeding is opt-in and only runs when the database has no reviews. Render free-instance storage is temporary, so seeded data can be recreated after a restart but user edits and uploads do not persist. Do not connect it to clinical systems or use real patient data. Authentication and durable production storage are not implemented.

## Verification commands

```powershell
python -m pytest -q
python -m ruff check backend\app backend\scripts backend\tests backend\main.py
python -m ruff format --check backend\app backend\scripts backend\tests backend\main.py
cd frontend
npm run typecheck
npm run test:ui-validation
npm run build
npm run format:check
npm audit
```

`npm audit` needs registry access. If the registry is unavailable, its status is unverified rather than passed.
