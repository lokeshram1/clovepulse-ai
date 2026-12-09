"""Small SQLite repository, portable to PostgreSQL behind this boundary."""

import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from app.core.config import get_settings

SCHEMA = """
CREATE TABLE IF NOT EXISTS reviews (
 review_id TEXT PRIMARY KEY, location TEXT NOT NULL, review_date TEXT NOT NULL,
 rating INTEGER NOT NULL CHECK(rating BETWEEN 1 AND 5), service_type TEXT NOT NULL,
 review_text TEXT NOT NULL, sentiment TEXT, sentiment_confidence REAL,
 aspects TEXT NOT NULL DEFAULT '[]', model_name TEXT, model_version TEXT
);
CREATE TABLE IF NOT EXISTS ingestion_runs (
 id INTEGER PRIMARY KEY AUTOINCREMENT, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
 filename TEXT, accepted_count INTEGER NOT NULL, rejected_count INTEGER NOT NULL,
 duplicate_count INTEGER NOT NULL, pii_redaction_count INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS data_quality_reports (
 id INTEGER PRIMARY KEY AUTOINCREMENT, ingestion_run_id INTEGER NOT NULL,
 report_json TEXT NOT NULL, FOREIGN KEY(ingestion_run_id) REFERENCES ingestion_runs(id)
);
CREATE TABLE IF NOT EXISTS predictions (
 prediction_id TEXT PRIMARY KEY, review_id TEXT NOT NULL, sentiment TEXT NOT NULL,
 sentiment_confidence REAL, detected_aspects TEXT NOT NULL DEFAULT '[]',
 aspect_confidence TEXT NOT NULL DEFAULT '{}', model_name TEXT NOT NULL,
 model_version TEXT NOT NULL, prediction_status TEXT NOT NULL DEFAULT 'accepted'
  CHECK(prediction_status IN ('accepted','needs_review','reviewed')),
 created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, reviewed_at TEXT, reviewed_by TEXT,
 original_sentiment TEXT, original_detected_aspects TEXT,
 FOREIGN KEY(review_id) REFERENCES reviews(review_id)
);
CREATE TABLE IF NOT EXISTS model_versions (
 model_version TEXT PRIMARY KEY, model_name TEXT NOT NULL, training_timestamp TEXT NOT NULL,
 training_dataset_size INTEGER NOT NULL, evaluation_metrics TEXT NOT NULL,
 active INTEGER NOT NULL DEFAULT 0 CHECK(active IN (0,1))
);
CREATE TABLE IF NOT EXISTS monthly_metrics (
 metric_key TEXT PRIMARY KEY, location TEXT NOT NULL, service_type TEXT NOT NULL,
 metric_month TEXT NOT NULL, total_review_count INTEGER NOT NULL,
 metrics_json TEXT NOT NULL, updated_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_monthly_metrics_location_month ON monthly_metrics(location, metric_month);
CREATE TABLE IF NOT EXISTS anomaly_alerts (
 alert_id TEXT PRIMARY KEY, location TEXT NOT NULL, service_type TEXT,
 aspect TEXT, metric_name TEXT NOT NULL, current_value REAL NOT NULL,
 baseline_value REAL NOT NULL, absolute_change REAL NOT NULL,
 percentage_change REAL, detection_method TEXT NOT NULL, severity TEXT NOT NULL,
 evidence_score REAL NOT NULL, current_month TEXT NOT NULL,
 comparison_period TEXT NOT NULL, explanation TEXT NOT NULL,
 supporting_review_count INTEGER NOT NULL, supporting_review_ids TEXT NOT NULL,
 supporting_excerpts TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'Open'
  CHECK(status IN ('Open','Acknowledged','Resolved','Dismissed')),
 created_at TEXT NOT NULL, updated_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_anomaly_alerts_location_month ON anomaly_alerts(location, current_month);
"""


def _migrate_predictions(db: sqlite3.Connection) -> None:
    """Upgrade the Stage 3 prediction table without discarding model outputs."""
    columns = {row["name"] for row in db.execute("PRAGMA table_info(predictions)")}
    if "prediction_id" in columns:
        return
    legacy = f"predictions_legacy_{int(datetime.now(UTC).timestamp())}"
    db.execute(f"ALTER TABLE predictions RENAME TO {legacy}")
    db.executescript("""
    CREATE TABLE predictions (
      prediction_id TEXT PRIMARY KEY, review_id TEXT NOT NULL, sentiment TEXT NOT NULL,
      sentiment_confidence REAL, detected_aspects TEXT NOT NULL DEFAULT '[]',
      aspect_confidence TEXT NOT NULL DEFAULT '{}', model_name TEXT NOT NULL,
      model_version TEXT NOT NULL, prediction_status TEXT NOT NULL DEFAULT 'accepted'
       CHECK(prediction_status IN ('accepted','needs_review','reviewed')),
      created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, reviewed_at TEXT, reviewed_by TEXT,
      original_sentiment TEXT, original_detected_aspects TEXT,
      FOREIGN KEY(review_id) REFERENCES reviews(review_id)
    );
    CREATE INDEX IF NOT EXISTS idx_predictions_review_status ON predictions(review_id, prediction_status);
    """)
    old_rows = db.execute(f"SELECT * FROM {legacy}").fetchall()
    threshold = get_settings().prediction_confidence_threshold
    for row in old_rows:
        data = dict(row)
        confidence = data.get("confidence")
        old_aspects = data.get("aspects") or "[]"
        db.execute(
            """INSERT INTO predictions(
          prediction_id,review_id,sentiment,sentiment_confidence,detected_aspects,
          aspect_confidence,model_name,model_version,prediction_status,created_at,
          original_sentiment,original_detected_aspects)
          VALUES(?,?,?,?,?,?,?,?,?,?,?,?)""",
            (
                f"{data['review_id']}@{data.get('model_version', 'legacy')}@{data.get('updated_at', 'legacy')}",
                data["review_id"],
                data["sentiment"],
                confidence,
                old_aspects,
                "{}",
                data["model_name"],
                data["model_version"],
                "needs_review"
                if confidence is not None and confidence < threshold
                else "accepted",
                data.get("updated_at") or datetime.now(UTC).isoformat(),
                data["sentiment"],
                old_aspects,
            ),
        )
    db.execute(f"DROP TABLE {legacy}")


@contextmanager
def connect() -> Iterator[sqlite3.Connection]:
    """Open a configured connection and commit or roll back atomically."""
    path = Path(get_settings().database_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path)
    db.row_factory = sqlite3.Row
    try:
        db.execute("PRAGMA foreign_keys = ON")
        db.executescript(SCHEMA)
        _migrate_predictions(db)
        db.execute(
            "CREATE INDEX IF NOT EXISTS idx_predictions_review_status ON predictions(review_id, prediction_status)"
        )
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def rows(sql: str, params: tuple[Any, ...] = ()) -> list[dict[str, Any]]:
    with connect() as db:
        return [dict(row) for row in db.execute(sql, params).fetchall()]


def save_reviews(items: list[dict[str, Any]]) -> int:
    """Insert or update normalized reviews; report number newly inserted."""
    with connect() as db:
        before = db.total_changes
        db.executemany(
            """INSERT INTO reviews(review_id,location,review_date,rating,service_type,review_text)
          VALUES(:review_id,:location,:review_date,:rating,:service_type,:review_text)
          ON CONFLICT(review_id) DO UPDATE SET location=excluded.location,review_date=excluded.review_date,
          rating=excluded.rating,service_type=excluded.service_type,review_text=excluded.review_text""",
            items,
        )
        return db.total_changes - before
