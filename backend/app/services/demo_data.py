"""Opt-in synthetic portfolio data for a freshly deployed demo instance."""

from __future__ import annotations

import csv
import json
import logging
from pathlib import Path
from typing import Any

from app.core.config import get_settings
from app.db.database import connect, rows
from app.services.anomaly import refresh_anomaly_data
from app.services.nlp import predict, train_model

logger = logging.getLogger(__name__)
DEMO_DATASET = Path(__file__).resolve().parents[2] / "data" / "synthetic_reviews.csv"


def _load_demo_records() -> list[dict[str, Any]]:
    """Read the synthetic CSV bundled inside the backend service directory."""
    if not DEMO_DATASET.is_file():
        raise FileNotFoundError(f"Synthetic demo dataset is missing: {DEMO_DATASET}")
    with DEMO_DATASET.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def _insert_demo_records(records: list[dict[str, Any]]) -> None:
    """Insert initial reviews, predictions, and upload provenance atomically."""
    with connect() as db:
        if db.execute("SELECT 1 FROM reviews LIMIT 1").fetchone():
            return

        for row in records:
            review_id = str(row["review_id"])
            result = predict(str(row["review_text"]), int(row["rating"]))
            aspects = json.dumps(result["detected_aspects"])
            db.execute(
                """INSERT INTO reviews(
                    review_id,location,review_date,rating,service_type,review_text,
                    sentiment,sentiment_confidence,aspects,model_name,model_version)
                VALUES(?,?,?,?,?,?,?,?,?,?,?)""",
                (
                    review_id,
                    row["location"],
                    row["review_date"],
                    int(row["rating"]),
                    row["service_type"],
                    row["review_text"],
                    result["sentiment"],
                    result["sentiment_confidence"],
                    aspects,
                    result["model_name"],
                    result["model_version"],
                ),
            )
            db.execute(
                """INSERT INTO predictions(
                    prediction_id,review_id,sentiment,sentiment_confidence,
                    detected_aspects,aspect_confidence,model_name,model_version,
                    prediction_status,original_sentiment,original_detected_aspects)
                VALUES(?,?,?,?,?,?,?,?,?,?,?)""",
                (
                    f"demo-{review_id}",
                    review_id,
                    result["sentiment"],
                    result["sentiment_confidence"],
                    aspects,
                    json.dumps(result["aspect_confidence"]),
                    result["model_name"],
                    result["model_version"],
                    result["prediction_status"],
                    result["sentiment"],
                    aspects,
                ),
            )

        report = {
            "input_rows": len(records),
            "valid_rows": len(records),
            "rejected_rows": 0,
            "duplicate_count": 0,
            "pii_redaction_count": 0,
            "missing_values": 0,
            "missing_columns": [],
        }
        run = db.execute(
            """INSERT INTO ingestion_runs(
                filename,accepted_count,rejected_count,duplicate_count,pii_redaction_count)
            VALUES(?,?,?,?,?)""",
            (DEMO_DATASET.name, len(records), 0, 0, 0),
        )
        db.execute(
            "INSERT INTO data_quality_reports(ingestion_run_id,report_json) VALUES(?,?)",
            (run.lastrowid, json.dumps(report)),
        )


def initialize_demo_data() -> int:
    """Seed an empty instance only when the explicit demo-data flag is enabled."""
    if not get_settings().seed_synthetic_demo_data:
        return 0

    records = _load_demo_records()
    existing = rows("SELECT COUNT(*) AS count FROM reviews")[0]["count"]
    seeded = 0
    if not existing:
        _insert_demo_records(records)
        seeded = len(records)
        logger.info("Loaded %d bundled synthetic demo reviews", seeded)

    stored_records = rows("SELECT review_text,rating FROM reviews")
    model_path = Path(get_settings().model_dir) / "sentiment_model.joblib"
    if not model_path.is_file() and _can_train(stored_records):
        train_model(stored_records)

    if seeded:
        refresh_anomaly_data()
    return seeded


def _can_train(records: list[dict[str, Any]]) -> bool:
    """Avoid failing startup when an existing database is too small to train."""
    counts = {"Negative": 0, "Neutral": 0, "Positive": 0}
    for record in records:
        rating = int(record["rating"])
        sentiment = (
            "Positive" if rating >= 4 else "Negative" if rating <= 2 else "Neutral"
        )
        counts[sentiment] += 1
    return len(records) >= 12 and all(count >= 2 for count in counts.values())
