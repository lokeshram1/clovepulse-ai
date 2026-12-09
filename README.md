# ClovePulse AI

ClovePulse AI is an independent review intelligence prototype inspired by publicly described dental services and locations. It is not officially connected to Clove Dental. Use synthetic reviews only; do not upload patient records or confidential information. The platform supports operational review analysis only and does not provide medical diagnosis or treatment recommendations. Do not deploy this prototype.

## What is included

- Responsive Next.js, TypeScript, Tailwind CSS, and Recharts dashboard.
- FastAPI API under `/api/v1` with SQLite persistence.
- CSV upload validation, data-quality reporting, and basic PII redaction.
- Rule-based sentiment baseline and TF-IDF + LogisticRegression classifier.
- Model version and evaluation-metric tracking, plus comparison between both models.
- Confidence-based human review queue with token-authorized sentiment/aspect corrections. Original model results remain stored.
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

## Verification

```powershell
python -m pytest -q
python -m ruff check backend\app backend\scripts backend\tests backend\main.py
python -m ruff format --check backend\app backend\scripts backend\tests backend\main.py
cd frontend
npm run typecheck
npm run build
npx prettier --check "src/**/*.{ts,tsx,css}" "*.{json,mjs,ts}"
```

Model evaluation labels are derived from synthetic ratings. The resulting accuracy is not an estimate of performance on real reviews. Aspect confidence is a keyword-evidence score, not a calibrated probability.

See [docs/architecture.md](docs/architecture.md) for the architecture diagram and model limitations.
