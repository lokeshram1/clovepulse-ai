"""ClovePulse API v1 routes."""

import json
import logging
import secrets
import uuid
from collections import Counter
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Literal

from fastapi import APIRouter, File, Header, HTTPException, Query, UploadFile
from fastapi.responses import FileResponse

from app.core.config import get_settings
from app.db.database import connect, rows
from app.models.schemas import (
    AnomalyAlert,
    AnomalyEvaluationMetrics,
    AnomalyList,
    AnomalyLocationData,
    AnomalyStatusUpdate,
    AnomalySummary,
    AnomalyTrends,
    AssistantHealth,
    AssistantQuery,
    AssistantResponse,
    AssistantRetrievalResponse,
    AssistantSourceDetail,
    ClassificationMetrics,
    DashboardResponse,
    DataQualityList,
    EvaluationHistory,
    EvaluationRequest,
    EvaluationSummary,
    ItemsResponse,
    LatencyMetrics,
    ManagementReport,
    ModelMetricsResponse,
    OptionalModelInfo,
    Prediction,
    PredictionList,
    PredictionUpdate,
    PredictRequest,
    RagEvaluationResponse,
    RagMetricsResponse,
    ReportEvidenceList,
    ReportMetrics,
    ReportRequest,
    ReportSummary,
    RetrievalMetrics,
    ReviewList,
    SafetyMetrics,
    ServiceHealth,
    UploadResult,
)
from app.services.anomaly import ASPECTS, filter_alerts, refresh_anomaly_data
from app.services.ingestion import read_upload
from app.services.nlp import predict, train_model
from app.services.rag import answer as answer_assistant
from app.services.rag import retrieve as retrieve_assistant
from app.services.rag import source_by_id
from app.services.reports import (
    available_months,
    generate_report,
    latest_report_status,
    load_report,
    report_files,
    store_report,
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/v1")


def _evaluation_artifact(filename: str, schema):
    from app.services.evaluation import read_artifact

    try:
        artifact = read_artifact(filename)
    except RuntimeError as exc:
        raise HTTPException(500, detail={"message": str(exc)}) from exc
    if artifact is None:
        raise HTTPException(
            404,
            detail={
                "message": "No evaluation results found; run POST /api/v1/evaluation/run first"
            },
        )
    try:
        return schema.model_validate(artifact)
    except Exception as exc:
        logger.exception("Evaluation artifact validation failed: %s", filename)
        raise HTTPException(
            500, detail={"message": "Evaluation results are invalid"}
        ) from exc


@router.post("/evaluation/run", response_model=EvaluationSummary)
def run_evaluation_endpoint(
    request: EvaluationRequest | None = None,
) -> EvaluationSummary:
    """Run deterministic Stage 8 checks over bundled synthetic datasets."""
    from app.services.evaluation import run_evaluation

    try:
        return EvaluationSummary.model_validate(
            run_evaluation(request.groups if request else None)
        )
    except ValueError as exc:
        raise HTTPException(422, detail={"message": str(exc)}) from exc
    except Exception as exc:
        logger.exception("Evaluation run failed")
        raise HTTPException(
            500,
            detail={"message": "Evaluation run failed; check server logs for details"},
        ) from exc


@router.get("/evaluation/latest", response_model=EvaluationSummary)
def latest_evaluation() -> EvaluationSummary:
    return _evaluation_artifact("summary.json", EvaluationSummary)


@router.get("/evaluation/summary", response_model=EvaluationSummary)
def evaluation_summary() -> EvaluationSummary:
    return latest_evaluation()


@router.get("/evaluation/history", response_model=EvaluationHistory)
def evaluation_history(limit: int = 50) -> EvaluationHistory:
    from app.services.evaluation import read_history

    try:
        items = [EvaluationSummary.model_validate(item) for item in read_history(limit)]
        return EvaluationHistory(items=items, total=len(items))
    except RuntimeError as exc:
        raise HTTPException(500, detail={"message": str(exc)}) from exc


@router.get("/evaluation/classification", response_model=ClassificationMetrics)
def evaluation_classification() -> ClassificationMetrics:
    return _evaluation_artifact("classification_metrics.json", ClassificationMetrics)


@router.get("/evaluation/anomalies", response_model=AnomalyEvaluationMetrics)
def evaluation_anomalies() -> AnomalyEvaluationMetrics:
    return _evaluation_artifact("anomaly_metrics.json", AnomalyEvaluationMetrics)


@router.get("/evaluation/rag", response_model=RagEvaluationResponse)
def evaluation_rag() -> RagEvaluationResponse:
    retrieval = _evaluation_artifact("rag_retrieval_metrics.json", RetrievalMetrics)
    answers = _evaluation_artifact("rag_answer_metrics.json", EvaluationSummary)
    return RagEvaluationResponse(
        retrieval=retrieval, answers=answers.model_dump(mode="json")
    )


@router.get("/evaluation/reports", response_model=ReportMetrics)
def evaluation_reports() -> ReportMetrics:
    return _evaluation_artifact("report_metrics.json", ReportMetrics)


@router.get("/evaluation/safety", response_model=SafetyMetrics)
def evaluation_safety() -> SafetyMetrics:
    return _evaluation_artifact("safety_metrics.json", SafetyMetrics)


@router.get("/evaluation/performance", response_model=LatencyMetrics)
def evaluation_performance() -> LatencyMetrics:
    return _evaluation_artifact("performance_metrics.json", LatencyMetrics)


@router.post("/reports/monthly", response_model=ManagementReport)
def create_monthly_report(request: ReportRequest) -> ManagementReport:
    """Generate and persist a synthetic monthly management report."""
    try:
        report = generate_report(request)
        store_report(report)
        return report
    except ValueError as exc:
        raise HTTPException(422, detail={"message": str(exc)}) from exc
    except OSError as exc:
        logger.exception(
            "Failed to persist monthly report for %s", request.report_month
        )
        raise HTTPException(
            500, detail={"message": "The report was generated but could not be saved"}
        ) from exc


def _stored_report_or_404(
    report_month: str, location: str | None, service_type: str | None
) -> ManagementReport:
    try:
        report = load_report(report_month, location, service_type)
    except ValueError as exc:
        raise HTTPException(422, detail={"message": str(exc)}) from exc
    except RuntimeError as exc:
        raise HTTPException(500, detail={"message": str(exc)}) from exc
    if report is None:
        raise HTTPException(
            404, detail={"message": "No saved report matches this month and filters"}
        )
    return report


@router.get("/reports/monthly/{report_month}", response_model=ManagementReport)
def get_monthly_report(
    report_month: str, location: str | None = None, service_type: str | None = None
) -> ManagementReport:
    """Load a previously generated monthly report."""
    return _stored_report_or_404(report_month, location, service_type)


@router.get("/reports/monthly/{report_month}/summary", response_model=ReportSummary)
def get_monthly_report_summary(
    report_month: str, location: str | None = None, service_type: str | None = None
) -> ReportSummary:
    """Return report metadata, executive summary, KPIs, and limitations."""
    report = _stored_report_or_404(report_month, location, service_type)
    return ReportSummary.model_validate(report.model_dump())


@router.get(
    "/reports/monthly/{report_month}/evidence", response_model=ReportEvidenceList
)
def get_monthly_report_evidence(
    report_month: str, location: str | None = None, service_type: str | None = None
) -> dict:
    """Return supporting review excerpts and anomaly source references."""
    report = _stored_report_or_404(report_month, location, service_type)
    return {"items": report.evidence, "total": report.evidence_count}


@router.get("/reports/monthly/{report_month}/download/json")
def download_monthly_report_json(
    report_month: str, location: str | None = None, service_type: str | None = None
) -> FileResponse:
    """Download saved JSON report."""
    try:
        files = report_files(report_month, location, service_type)
    except ValueError as exc:
        raise HTTPException(422, detail={"message": str(exc)}) from exc
    if not files or not files["json"].is_file():
        raise HTTPException(404, detail={"message": "Saved JSON report not found"})
    return FileResponse(
        files["json"],
        media_type="application/json",
        filename=f"clovepulse-report-{report_month}.json",
    )


@router.get("/reports/monthly/{report_month}/download/html")
def download_monthly_report_html(
    report_month: str, location: str | None = None, service_type: str | None = None
) -> FileResponse:
    """Download escaped, printable HTML report."""
    try:
        files = report_files(report_month, location, service_type)
    except ValueError as exc:
        raise HTTPException(422, detail={"message": str(exc)}) from exc
    if not files or not files["html"].is_file():
        raise HTTPException(404, detail={"message": "Saved HTML report not found"})
    return FileResponse(
        files["html"],
        media_type="text/html",
        filename=f"clovepulse-report-{report_month}.html",
    )


@router.get("/reports/months", response_model=ItemsResponse)
def get_report_months() -> dict:
    """List reportable months available in stored reviews."""
    return {"items": available_months()}


@router.get("/reports/health", response_model=ServiceHealth)
def reports_health() -> dict:
    """Report monthly-report subsystem readiness without exposing settings."""
    return {
        "status": "ok",
        "storage": "local_artifacts",
        "generation_mode": "deterministic_local",
        "available_months": len(available_months()),
    }


@router.post("/assistant/query", response_model=AssistantResponse)
def assistant_query(request: AssistantQuery) -> dict:
    """Answer management questions from locally stored review evidence."""
    if not request.question.strip():
        raise HTTPException(422, detail={"message": "Question cannot be blank"})
    return answer_assistant(request)


@router.post("/assistant/retrieve", response_model=AssistantRetrievalResponse)
def assistant_retrieve(request: AssistantQuery) -> dict:
    """Return ranked evidence without generating an answer."""
    if not request.question.strip():
        raise HTTPException(422, detail={"message": "Question cannot be blank"})
    sources, filters = retrieve_assistant(request)
    return {
        "question": request.question.strip(),
        "sources": sources,
        "filters_used": filters,
        "generated_at": datetime.now(UTC).isoformat(),
    }


@router.get("/assistant/sources/{source_id}", response_model=AssistantSourceDetail)
def assistant_source(source_id: str) -> dict:
    """Resolve a source ID used in an assistant answer citation."""
    result = source_by_id(source_id)
    if result is None:
        raise HTTPException(404, detail={"message": "Evidence source not found"})
    return result


@router.get("/assistant/health", response_model=AssistantHealth)
def assistant_health() -> dict:
    """Report local assistant availability without exposing provider settings."""
    settings = get_settings()
    review_count = rows("SELECT COUNT(*) AS count FROM reviews")[0]["count"]
    return {
        "status": "ok",
        "retrieval": "tfidf_cosine",
        "answer_mode": "local",
        "review_count": review_count,
        "optional_llm_configured": bool(
            settings.rag_llm_api_key
            and settings.rag_llm_base_url
            and settings.rag_llm_model
        ),
    }


@router.get("/assistant/metrics", response_model=RagMetricsResponse)
def assistant_metrics() -> dict:
    """Expose the most recent local synthetic retrieval evaluation report."""
    path = Path(__file__).resolve().parents[2] / "artifacts" / "rag_metrics.json"
    if not path.exists():
        return {
            "available": False,
            "message": "Run backend/scripts/evaluate_rag.py to generate evaluation metrics",
        }
    try:
        return {"available": True, **json.loads(path.read_text(encoding="utf-8"))}
    except (OSError, json.JSONDecodeError) as exc:
        logger.exception("Could not load RAG evaluation metrics")
        raise HTTPException(
            500, detail={"message": "RAG evaluation metrics could not be read"}
        ) from exc


@router.get("/reviews", response_model=ReviewList)
def get_reviews(
    location: str | None = None,
    service: str | None = None,
    sentiment: Literal["Positive", "Neutral", "Negative"] | None = None,
    start_date: date | None = None,
    end_date: date | None = None,
    limit: int = Query(default=500, ge=1, le=2000),
) -> dict:
    if start_date and end_date and start_date > end_date:
        raise HTTPException(
            422, detail={"message": "start_date must be on or before end_date"}
        )
    clauses, params = [], []
    for column, value in [
        ("location", location),
        ("service_type", service),
        ("sentiment", sentiment),
    ]:
        if value:
            clauses.append(f"{column} = ?")
            params.append(value.isoformat() if isinstance(value, date) else value)
    if start_date:
        clauses.append("review_date >= ?")
        params.append(start_date.isoformat())
    if end_date:
        clauses.append("review_date <= ?")
        params.append(end_date.isoformat())
    where = " WHERE " + " AND ".join(clauses) if clauses else ""
    data = rows(
        "SELECT * FROM reviews" + where + " ORDER BY review_date DESC LIMIT ?",
        tuple(params + [max(1, min(limit, 2000))]),
    )
    for item in data:
        item["aspects"] = json.loads(item["aspects"] or "[]")
    return {"items": data, "total": len(data)}


@router.post("/reviews/upload", response_model=UploadResult)
async def upload_reviews(file: UploadFile = File(...)) -> dict:  # noqa: B008
    records, report = await read_upload(file)
    with connect() as db:
        inserted = 0
        for item in records:
            exists = db.execute(
                "SELECT 1 FROM reviews WHERE review_id=?", (item["review_id"],)
            ).fetchone()
            if exists:
                report["duplicate_count"] += 1
                report["rejected_rows"] += 1
                continue
            result = predict(item["review_text"], item["rating"])
            db.execute(
                """INSERT INTO reviews(review_id,location,review_date,rating,service_type,review_text,sentiment,sentiment_confidence,aspects,model_name,model_version)
              VALUES(:review_id,:location,:review_date,:rating,:service_type,:review_text,:sentiment,:sentiment_confidence,:aspects,:model_name,:model_version)""",
                {
                    **item,
                    "sentiment": result["sentiment"],
                    "sentiment_confidence": result["confidence"],
                    "aspects": json.dumps(result["aspects"]),
                    "model_name": result["model_name"],
                    "model_version": result["model_version"],
                },
            )
            _store_prediction(db, item["review_id"], result)
            inserted += 1
        cursor = db.execute(
            "INSERT INTO ingestion_runs(filename,accepted_count,rejected_count,duplicate_count,pii_redaction_count) VALUES(?,?,?,?,?)",
            (
                file.filename,
                inserted,
                report["rejected_rows"],
                report["duplicate_count"],
                report["pii_redaction_count"],
            ),
        )
        db.execute(
            "INSERT INTO data_quality_reports(ingestion_run_id,report_json) VALUES(?,?)",
            (cursor.lastrowid, json.dumps(report)),
        )
    return {"message": "Upload processed", **report, "valid_rows": inserted}


@router.get("/reviews/data-quality", response_model=DataQualityList)
def quality() -> dict:
    data = rows(
        """SELECT q.id,q.ingestion_run_id,q.report_json,i.created_at,i.filename,
        i.accepted_count,i.rejected_count,i.duplicate_count,i.pii_redaction_count
        FROM data_quality_reports q JOIN ingestion_runs i ON i.id=q.ingestion_run_id
        ORDER BY q.id DESC LIMIT 20"""
    )
    for item in data:
        item["report"] = json.loads(item.pop("report_json"))
    return {"items": data}


@router.get("/locations", response_model=ItemsResponse)
def locations() -> dict:
    return {
        "items": [
            r["location"]
            for r in rows("SELECT DISTINCT location FROM reviews ORDER BY location")
        ]
    }


@router.get("/services", response_model=ItemsResponse)
def services() -> dict:
    return {
        "items": [
            r["service_type"]
            for r in rows(
                "SELECT DISTINCT service_type FROM reviews ORDER BY service_type"
            )
        ]
    }


@router.post("/nlp/train", response_model=ModelMetricsResponse)
def train() -> dict:
    records = rows("SELECT review_text,rating FROM reviews")
    if not records:
        raise HTTPException(400, detail={"message": "Upload reviews before training"})
    try:
        return train_model(records)
    except ValueError as exc:
        raise HTTPException(422, detail={"message": str(exc)}) from exc


@router.post("/nlp/predict", response_model=Prediction)
def predict_review(request: PredictRequest) -> dict:
    return predict(request.text, request.rating)


def _store_prediction(db, review_id: str, result: dict) -> str:
    """Append a model prediction while retaining prior versions and decisions."""
    prediction_id = uuid.uuid4().hex
    db.execute(
        """INSERT INTO predictions(
      prediction_id,review_id,sentiment,sentiment_confidence,detected_aspects,aspect_confidence,
      model_name,model_version,prediction_status,created_at,original_sentiment,original_detected_aspects)
      VALUES(?,?,?,?,?,?,?,?,?,?,?,?)""",
        (
            prediction_id,
            review_id,
            result["sentiment"],
            result["sentiment_confidence"],
            json.dumps(result["detected_aspects"]),
            json.dumps(result["aspect_confidence"]),
            result["model_name"],
            result["model_version"],
            result["prediction_status"],
            datetime.now(UTC).isoformat(),
            result["sentiment"],
            json.dumps(result["detected_aspects"]),
        ),
    )
    return prediction_id


def _prediction_filters(
    location: str | None,
    sentiment: str | None,
    confidence_min: float | None,
    confidence_max: float | None,
    prediction_status: str | None,
    start_date: date | None,
    end_date: date | None,
) -> tuple[str, list]:
    """Build whitelisted SQL filters shared by predictions and review queue."""
    filters, params = [], []
    for column, value in [
        ("r.location", location),
        ("p.sentiment", sentiment),
        ("p.prediction_status", prediction_status),
    ]:
        if value:
            filters.append(f"{column}=?")
            params.append(value)
    if confidence_min is not None:
        filters.append("p.sentiment_confidence>=?")
        params.append(confidence_min)
    if confidence_max is not None:
        filters.append("p.sentiment_confidence<=?")
        params.append(confidence_max)
    if start_date:
        filters.append("r.review_date>=?")
        params.append(start_date.isoformat())
    if end_date:
        filters.append("r.review_date<=?")
        params.append(end_date.isoformat())
    return (" WHERE " + " AND ".join(filters) if filters else "", params)


def _list_predictions(
    location: str | None,
    sentiment: str | None,
    confidence_min: float | None,
    confidence_max: float | None,
    prediction_status: str | None,
    start_date: str | None,
    end_date: str | None,
    limit: int,
) -> dict:
    where, params = _prediction_filters(
        location,
        sentiment,
        confidence_min,
        confidence_max,
        prediction_status,
        start_date,
        end_date,
    )
    query = (
        """SELECT p.*,r.review_text,r.location,r.rating,r.review_date
      FROM predictions p JOIN reviews r ON r.review_id=p.review_id"""
        + where
        + " ORDER BY p.created_at DESC LIMIT ?"
    )
    items = rows(query, tuple(params + [max(1, min(limit, 2000))]))
    for item in items:
        item["detected_aspects"] = json.loads(item["detected_aspects"] or "[]")
        item["aspect_confidence"] = json.loads(item["aspect_confidence"] or "{}")
        item["original_detected_aspects"] = json.loads(
            item["original_detected_aspects"] or "[]"
        )
    count = rows(
        "SELECT COUNT(*) AS n FROM predictions p JOIN reviews r ON r.review_id=p.review_id"
        + where,
        tuple(params),
    )[0]["n"]
    return {"items": items, "total": count}


@router.get("/nlp/predictions", response_model=PredictionList)
def get_predictions(
    location: str | None = None,
    sentiment: Literal["Positive", "Neutral", "Negative"] | None = None,
    confidence_min: float | None = Query(default=None, ge=0.0, le=1.0),
    confidence_max: float | None = Query(default=None, ge=0.0, le=1.0),
    prediction_status: Literal["accepted", "needs_review", "reviewed"] | None = None,
    start_date: date | None = None,
    end_date: date | None = None,
    limit: int = Query(default=500, ge=1, le=2000),
) -> dict:
    """List model predictions with review metadata and optional filters."""
    _validate_prediction_filters(confidence_min, confidence_max, start_date, end_date)
    return _list_predictions(
        location,
        sentiment,
        confidence_min,
        confidence_max,
        prediction_status,
        start_date,
        end_date,
        limit,
    )


@router.get("/nlp/review-queue", response_model=PredictionList)
def get_review_queue(
    location: str | None = None,
    sentiment: Literal["Positive", "Neutral", "Negative"] | None = None,
    confidence_min: float | None = Query(default=None, ge=0.0, le=1.0),
    confidence_max: float | None = Query(default=None, ge=0.0, le=1.0),
    prediction_status: Literal["accepted", "needs_review", "reviewed"] = "needs_review",
    start_date: date | None = None,
    end_date: date | None = None,
    limit: int = Query(default=500, ge=1, le=2000),
) -> dict:
    """Return unresolved low-confidence predictions, with optional filters."""
    if prediction_status == "reviewed":
        raise HTTPException(
            422,
            detail={"message": "The review queue only includes unresolved predictions"},
        )
    _validate_prediction_filters(confidence_min, confidence_max, start_date, end_date)
    return _list_predictions(
        location,
        sentiment,
        confidence_min,
        confidence_max,
        prediction_status,
        start_date,
        end_date,
        limit,
    )


def _validate_prediction_filters(
    confidence_min: float | None,
    confidence_max: float | None,
    start_date: date | None,
    end_date: date | None,
) -> None:
    if (
        confidence_min is not None
        and confidence_max is not None
        and confidence_min > confidence_max
    ):
        raise HTTPException(
            422, detail={"message": "confidence_min must not exceed confidence_max"}
        )
    if start_date and end_date and start_date > end_date:
        raise HTTPException(
            422, detail={"message": "start_date must be on or before end_date"}
        )


@router.patch("/nlp/predictions/{prediction_id}", response_model=Prediction)
def update_prediction(
    prediction_id: str,
    update: PredictionUpdate,
    x_review_token: str | None = Header(default=None),
) -> dict:
    """Apply a human correction while preserving the original model output."""
    expected = get_settings().review_api_key
    if not x_review_token or not secrets.compare_digest(x_review_token, expected):
        raise HTTPException(401, detail={"message": "A valid review token is required"})
    existing = rows("SELECT * FROM predictions WHERE prediction_id=?", (prediction_id,))
    if not existing:
        raise HTTPException(404, detail={"message": "Prediction not found"})
    original = existing[0]
    reviewed_at = datetime.now(UTC).isoformat()
    with connect() as db:
        db.execute(
            """UPDATE predictions SET sentiment=?,detected_aspects=?,prediction_status='reviewed',
          reviewed_at=?,reviewed_by=? WHERE prediction_id=?""",
            (
                update.sentiment,
                json.dumps(update.detected_aspects),
                reviewed_at,
                update.reviewed_by,
                prediction_id,
            ),
        )
        db.execute(
            "UPDATE reviews SET sentiment=?,aspects=? WHERE review_id=?",
            (
                update.sentiment,
                json.dumps(update.detected_aspects),
                original["review_id"],
            ),
        )
    return {
        "prediction_id": prediction_id,
        "review_id": original["review_id"],
        "sentiment": update.sentiment,
        "detected_aspects": update.detected_aspects,
        "sentiment_confidence": original["sentiment_confidence"],
        "aspect_confidence": json.loads(original["aspect_confidence"] or "{}"),
        "model_name": original["model_name"],
        "model_version": original["model_version"],
        "prediction_status": "reviewed",
        "reviewed_at": reviewed_at,
        "reviewed_by": update.reviewed_by,
        "original_sentiment": original["original_sentiment"],
        "original_detected_aspects": json.loads(
            original["original_detected_aspects"] or "[]"
        ),
    }


@router.get("/nlp/model-info", response_model=OptionalModelInfo)
def model_info() -> dict:
    """Report active model metadata and held-out model comparison."""
    active = rows(
        "SELECT * FROM model_versions WHERE active=1 ORDER BY training_timestamp DESC LIMIT 1"
    )
    if not active:
        return {
            "available": False,
            "message": "Train a model to produce model information",
        }
    item = active[0]
    metrics_data = json.loads(item["evaluation_metrics"])
    return {
        "model_name": item["model_name"],
        "model_version": item["model_version"],
        "training_timestamp": item["training_timestamp"],
        "training_dataset_size": item["training_dataset_size"],
        "evaluation_metrics": metrics_data,
        "active": True,
    }


@router.post("/nlp/retrain", response_model=ModelMetricsResponse)
def retrain() -> dict:
    """Retrain the TF-IDF classifier and persist version and comparison metadata."""
    return train()


@router.get("/nlp/metrics", response_model=ModelMetricsResponse)
def metrics() -> dict:
    from app.core.config import get_settings

    path = Path(get_settings().model_dir) / "metrics.json"
    return (
        json.loads(path.read_text(encoding="utf-8"))
        if path.exists()
        else {
            "available": False,
            "message": "Train the model to produce evaluation metrics",
        }
    )


@router.get("/nlp/review/{review_id}", response_model=Prediction)
def review_prediction(review_id: str) -> dict:
    review = rows("SELECT * FROM reviews WHERE review_id=?", (review_id,))
    if not review:
        raise HTTPException(404, detail={"message": "Review not found"})
    result = predict(review[0]["review_text"], review[0]["rating"])
    with connect() as db:
        db.execute(
            "UPDATE reviews SET sentiment=?,sentiment_confidence=?,aspects=?,model_name=?,model_version=? WHERE review_id=?",
            (
                result["sentiment"],
                result["confidence"],
                json.dumps(result["aspects"]),
                result["model_name"],
                result["model_version"],
                review_id,
            ),
        )
        prediction_id = _store_prediction(db, review_id, result)
    return {"review_id": review_id, "prediction_id": prediction_id, **result}


@router.get("/dashboard", response_model=DashboardResponse)
def dashboard() -> dict:
    reviews = rows("SELECT * FROM reviews ORDER BY review_date DESC")
    anomaly_count = rows(
        "SELECT COUNT(*) AS count FROM anomaly_alerts WHERE status='Open'"
    )[0]["count"]
    activity = rows(
        """SELECT id,created_at,accepted_count,rejected_count,duplicate_count,pii_redaction_count
        FROM ingestion_runs ORDER BY created_at DESC,id DESC LIMIT 5"""
    )
    report_status = latest_report_status()
    from app.services.evaluation import read_artifact

    evaluation = read_artifact("summary.json")
    evaluation_status = (
        {
            key: evaluation[key]
            for key in ("evaluation_status", "timestamp", "evaluation_run_id")
        }
        if evaluation
        else None
    )
    if not reviews:
        return {
            "total_reviews": 0,
            "average_rating": None,
            "positive_percent": None,
            "negative_percent": None,
            "sentiment_distribution": {},
            "aspect_frequency": {},
            "top_complaint_category": None,
            "open_anomalies": anomaly_count,
            "latest_report": report_status,
            "latest_evaluation": evaluation_status,
            "recent_activity": activity,
            "sentiment_by_location": [],
            "sentiment_by_service": [],
            "recent_reviews": [],
        }
    from app.services.nlp import predict

    for row in reviews:
        result = predict(row["review_text"], row["rating"])
        row.update(result)
        latest = rows(
            """SELECT sentiment,sentiment_confidence,detected_aspects,prediction_status,
            model_name,model_version FROM predictions WHERE review_id=? ORDER BY created_at DESC LIMIT 1""",
            (row["review_id"],),
        )
        selected_aspects = result["aspects"]
        if latest:
            row["sentiment"] = latest[0]["sentiment"]
            row["sentiment_confidence"] = latest[0]["sentiment_confidence"]
            row["model_name"] = latest[0]["model_name"]
            row["model_version"] = latest[0]["model_version"]
            selected_aspects = json.loads(latest[0]["detected_aspects"] or "[]")
        row["aspects"] = json.dumps(selected_aspects)
    distribution = Counter(row["sentiment"] for row in reviews)
    aspect_counts = Counter(a for row in reviews for a in json.loads(row["aspects"]))

    def group_by(key: str) -> list[dict]:
        groups = {}
        for row in reviews:
            bucket = groups.setdefault(row[key], Counter())
            bucket[row["sentiment"]] += 1
        return [{"name": name, **dict(counts)} for name, counts in groups.items()]

    complaints = Counter(
        a
        for row in reviews
        if row["sentiment"] == "Negative"
        for a in json.loads(row["aspects"] or "[]")
    )
    return {
        "total_reviews": len(reviews),
        "average_rating": round(sum(r["rating"] for r in reviews) / len(reviews), 2),
        "sentiment_distribution": dict(distribution),
        "positive_percent": round(100 * distribution["Positive"] / len(reviews), 1),
        "negative_percent": round(100 * distribution["Negative"] / len(reviews), 1),
        "aspect_frequency": dict(aspect_counts),
        "top_complaint_category": complaints.most_common(1)[0][0]
        if complaints
        else None,
        "open_anomalies": anomaly_count,
        "latest_report": report_status,
        "latest_evaluation": evaluation_status,
        "recent_activity": activity,
        "sentiment_by_location": group_by("location"),
        "sentiment_by_service": group_by("service_type"),
        "recent_reviews": [
            {
                k: r[k]
                for k in (
                    "review_id",
                    "location",
                    "review_date",
                    "rating",
                    "service_type",
                    "review_text",
                    "sentiment",
                    "sentiment_confidence",
                )
                if k in r
            }
            | {"aspects": json.loads(r["aspects"] or "[]")}
            for r in reviews[:8]
        ],
    }


def _anomaly_data(
    location: str | None,
    service_type: str | None,
    aspect: str | None,
    severity: str | None,
    status: str | None,
    start_date: date | None,
    end_date: date | None,
) -> dict:
    """Refresh persisted calculations, then return consistently filtered alert data."""
    if start_date and end_date and start_date > end_date:
        raise HTTPException(
            422, detail={"message": "start_date must be on or before end_date"}
        )
    refreshed = refresh_anomaly_data()
    filtered = filter_alerts(
        refreshed["alerts"],
        location,
        service_type,
        aspect,
        severity,
        status,
        start_date,
        end_date,
    )
    monthly = [
        metric
        for metric in refreshed["monthly_metrics"]
        if (not location or metric["location"].casefold() == location.casefold())
        and (not service_type or metric["service_type"] == service_type)
        and (not start_date or metric["month"] >= start_date.strftime("%Y-%m"))
        and (not end_date or metric["month"] <= end_date.strftime("%Y-%m"))
    ]
    return {"alerts": filtered, "monthly_metrics": monthly}


@router.get("/anomalies", response_model=AnomalyList)
def get_anomalies(
    location: str | None = None,
    service_type: str | None = None,
    aspect: str | None = None,
    severity: Literal["Low", "Medium", "High"] | None = None,
    status: Literal["Open", "Acknowledged", "Resolved", "Dismissed"] | None = None,
    start_date: date | None = None,
    end_date: date | None = None,
) -> dict:
    """List anomaly alerts with validated location/service/aspect/status/date filters."""
    data = _anomaly_data(
        location, service_type, aspect, severity, status, start_date, end_date
    )
    sufficient = any(
        item["data_status"] == "sufficient" for item in data["monthly_metrics"]
    )
    return {
        "items": data["alerts"],
        "total": len(data["alerts"]),
        "data_status": "sufficient" if sufficient else "insufficient_data",
        "insufficient_months": sum(
            item["data_status"] == "insufficient_data"
            for item in data["monthly_metrics"]
        ),
    }


@router.get("/anomalies/summary", response_model=AnomalySummary)
def anomaly_summary(
    location: str | None = None,
    service_type: str | None = None,
    aspect: str | None = None,
    severity: Literal["Low", "Medium", "High"] | None = None,
    status: Literal["Open", "Acknowledged", "Resolved", "Dismissed"] | None = None,
    start_date: date | None = None,
    end_date: date | None = None,
) -> dict:
    """Return overview counts, eligible metrics, and a clear insufficient-data state."""
    data = _anomaly_data(
        location, service_type, aspect, severity, status, start_date, end_date
    )
    active = [
        item for item in data["alerts"] if item["status"] in {"Open", "Acknowledged"}
    ]
    current_month = date.today().strftime("%Y-%m")
    insufficient = sum(
        item["data_status"] == "insufficient_data"
        for item in data["monthly_metrics"]
        if item["service_type"] == "All services"
    )
    return {
        "open_alerts": sum(item["status"] == "Open" for item in data["alerts"]),
        "high_severity_alerts": sum(
            item["severity"] == "High" and item["status"] == "Open"
            for item in data["alerts"]
        ),
        "affected_locations": len({item["location"] for item in active}),
        "new_alerts_this_month": sum(
            item["created_at"][:7] == current_month for item in data["alerts"]
        ),
        "insufficient_location_months": insufficient,
        "data_status": "sufficient"
        if any(item["data_status"] == "sufficient" for item in data["monthly_metrics"])
        else "insufficient_data",
        "alerts": data["alerts"],
        "monthly_metrics": data["monthly_metrics"],
    }


@router.get("/anomalies/location/{location}", response_model=AnomalyLocationData)
def anomalies_by_location(
    location: str,
    service_type: str | None = None,
    aspect: str | None = None,
    severity: Literal["Low", "Medium", "High"] | None = None,
    status: Literal["Open", "Acknowledged", "Resolved", "Dismissed"] | None = None,
    start_date: date | None = None,
    end_date: date | None = None,
) -> dict:
    """Return location-specific alert and monthly trend data."""
    return _anomaly_data(
        location, service_type, aspect, severity, status, start_date, end_date
    )


@router.get("/anomalies/trends", response_model=AnomalyTrends)
def anomaly_trends(
    location: str | None = None,
    service_type: str | None = None,
    aspect: str | None = None,
    severity: Literal["Low", "Medium", "High"] | None = None,
    status: Literal["Open", "Acknowledged", "Resolved", "Dismissed"] | None = None,
    start_date: date | None = None,
    end_date: date | None = None,
) -> dict:
    """Return monthly and aspect metric series for rating, sentiment, and complaint charts."""
    data = _anomaly_data(
        location, service_type, aspect, severity, status, start_date, end_date
    )
    aspects = [
        {
            "location": metric["location"],
            "service_type": metric["service_type"],
            "month": metric["month"],
            "aspect": key,
            "complaint_count": metric["complaints_by_aspect"].get(key, 0),
            "complaint_percentage": metric["complaint_percentage_by_aspect"].get(
                key, 0.0
            ),
            "data_status": metric["data_status"],
        }
        for metric in data["monthly_metrics"]
        for key in ASPECTS
        if not aspect or key == aspect
    ]
    return {
        "monthly_metrics": data["monthly_metrics"],
        "aspect_metrics": aspects,
        "data_status": "sufficient"
        if any(item["data_status"] == "sufficient" for item in data["monthly_metrics"])
        else "insufficient_data",
    }


@router.get("/anomalies/{alert_id}", response_model=AnomalyAlert)
def get_anomaly(alert_id: str) -> dict:
    """Fetch one persisted alert with supporting excerpts."""
    refreshed = refresh_anomaly_data()
    alert = next(
        (item for item in refreshed["alerts"] if item["alert_id"] == alert_id), None
    )
    if not alert:
        raise HTTPException(404, detail={"message": "Anomaly alert not found"})
    return alert


@router.patch("/anomalies/{alert_id}", response_model=AnomalyAlert)
def update_anomaly(alert_id: str, update: AnomalyStatusUpdate) -> dict:
    """Update lifecycle status without changing the original alert evidence."""
    existing = rows("SELECT * FROM anomaly_alerts WHERE alert_id=?", (alert_id,))
    if not existing:
        raise HTTPException(404, detail={"message": "Anomaly alert not found"})
    updated_at = datetime.now(UTC).isoformat()
    with connect() as db:
        db.execute(
            "UPDATE anomaly_alerts SET status=?,updated_at=? WHERE alert_id=?",
            (update.status, updated_at, alert_id),
        )
    item = rows("SELECT * FROM anomaly_alerts WHERE alert_id=?", (alert_id,))[0]
    item["supporting_reviews"] = json.loads(item.pop("supporting_excerpts") or "[]")
    item.pop("supporting_review_ids", None)
    return item
