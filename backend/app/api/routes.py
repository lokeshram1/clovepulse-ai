"""ClovePulse API v1 routes."""

import json
import logging
import secrets
import uuid
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path

from fastapi import APIRouter, File, Header, HTTPException, UploadFile

from app.core.config import get_settings
from app.db.database import connect, rows
from app.models.schemas import (
    Prediction,
    PredictionList,
    PredictionUpdate,
    PredictRequest,
)
from app.services.ingestion import read_upload
from app.services.nlp import detect_aspects, predict, train_model

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/v1")


@router.get("/reviews")
def get_reviews(
    location: str | None = None,
    service: str | None = None,
    sentiment: str | None = None,
    start_date: str | None = None,
    end_date: str | None = None,
    limit: int = 500,
) -> dict:
    clauses, params = [], []
    for column, value in [
        ("location", location),
        ("service_type", service),
        ("sentiment", sentiment),
    ]:
        if value:
            clauses.append(f"{column} = ?")
            params.append(value)
    if start_date:
        clauses.append("review_date >= ?")
        params.append(start_date)
    if end_date:
        clauses.append("review_date <= ?")
        params.append(end_date)
    where = " WHERE " + " AND ".join(clauses) if clauses else ""
    data = rows(
        "SELECT * FROM reviews" + where + " ORDER BY review_date DESC LIMIT ?",
        tuple(params + [max(1, min(limit, 2000))]),
    )
    for item in data:
        item["aspects"] = json.loads(item["aspects"] or "[]")
    return {"items": data, "total": len(data)}


@router.post("/reviews/upload")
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


@router.get("/reviews/data-quality")
def quality() -> dict:
    data = rows("SELECT * FROM data_quality_reports ORDER BY id DESC LIMIT 20")
    for item in data:
        item["report"] = json.loads(item.pop("report_json"))
    return {"items": data}


@router.get("/locations")
def locations() -> dict:
    return {
        "items": [
            r["location"]
            for r in rows("SELECT DISTINCT location FROM reviews ORDER BY location")
        ]
    }


@router.get("/services")
def services() -> dict:
    return {
        "items": [
            r["service_type"]
            for r in rows(
                "SELECT DISTINCT service_type FROM reviews ORDER BY service_type"
            )
        ]
    }


@router.post("/nlp/train")
def train() -> dict:
    records = rows("SELECT review_text,rating FROM reviews")
    if not records:
        raise HTTPException(400, detail={"message": "Upload reviews before training"})
    try:
        return train_model(records)
    except ValueError as exc:
        raise HTTPException(422, detail={"message": str(exc)}) from exc


@router.post("/nlp/predict")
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
    start_date: str | None,
    end_date: str | None,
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
        params.append(start_date)
    if end_date:
        filters.append("r.review_date<=?")
        params.append(end_date)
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
    sentiment: str | None = None,
    confidence_min: float | None = None,
    confidence_max: float | None = None,
    prediction_status: str | None = None,
    start_date: str | None = None,
    end_date: str | None = None,
    limit: int = 500,
) -> dict:
    """List model predictions with review metadata and optional filters."""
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
    sentiment: str | None = None,
    confidence_min: float | None = None,
    confidence_max: float | None = None,
    prediction_status: str = "needs_review",
    start_date: str | None = None,
    end_date: str | None = None,
    limit: int = 500,
) -> dict:
    """Return unresolved low-confidence predictions, with optional filters."""
    if prediction_status == "reviewed":
        raise HTTPException(
            422,
            detail={"message": "The review queue only includes unresolved predictions"},
        )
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


@router.get("/nlp/model-info")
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


@router.post("/nlp/retrain")
def retrain() -> dict:
    """Retrain the TF-IDF classifier and persist version and comparison metadata."""
    return train()


@router.get("/nlp/metrics")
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


@router.get("/nlp/review/{review_id}")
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


@router.get("/dashboard")
def dashboard() -> dict:
    reviews = rows("SELECT * FROM reviews ORDER BY review_date DESC")
    if not reviews:
        return {
            "total_reviews": 0,
            "average_rating": 0,
            "sentiment_distribution": {},
            "aspect_frequency": {},
            "top_complaint_category": None,
            "sentiment_by_location": [],
            "sentiment_by_service": [],
            "recent_reviews": [],
        }
    from app.services.nlp import predict

    for row in reviews:
        result = predict(row["review_text"], row["rating"])
        row.update(result)
        latest = rows(
            "SELECT sentiment,detected_aspects,prediction_status FROM predictions WHERE review_id=? ORDER BY created_at DESC LIMIT 1",
            (row["review_id"],),
        )
        selected_aspects = result["aspects"]
        if latest and latest[0]["prediction_status"] == "reviewed":
            row["sentiment"] = latest[0]["sentiment"]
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
        for a in detect_aspects(row["review_text"])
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
                    "aspects",
                )
                if k in r
            }
            for r in reviews[:8]
        ],
    }
