"""Focused API and NLP ingestion checks for the prototype."""

import csv
import sqlite3
from pathlib import Path

from app.services.ingestion import redact_pii, validate_csv
from app.services.nlp import detect_aspects, predict, rule_predict, train_model
from fastapi import HTTPException
from fastapi.testclient import TestClient
from main import app


def test_csv_validation_and_duplicates():
    csv = b"review_id,location,review_date,rating,service_type,review_text\na,North,2025-01-01,5,Cleaning,Great staff\na,North,2025-01-02,4,Cleaning,Kind staff\nb,North,2025-01-03,7,Cleaning,Invalid rating\n"
    rows, report = validate_csv(csv)
    assert (
        len(rows) == 1
        and report["duplicate_count"] == 1
        and report["rejected_rows"] == 1
    )


def test_pii_redaction():
    text, count = redact_pii("Contact me at jane@example.com or 555-212-1212")
    assert count == 2 and "jane@example.com" not in text


def test_aspect_and_prediction():
    assert "Wait time" in detect_aspects("I waited 30 minutes")
    assert rule_predict("A great and friendly visit", 5)["sentiment"] == "Positive"


def test_api_health():
    with TestClient(app) as client:
        assert client.get("/health").json() == {"status": "ok"}


def test_missing_csv_columns():
    try:
        validate_csv(b"foo\nbar\n")
    except HTTPException as exc:
        assert "columns" in str(exc.detail)
    else:
        assert False, "Invalid CSV must be rejected"


def test_upload_persists_cleaned_reviews(tmp_path, monkeypatch):
    from app.core.config import get_settings

    monkeypatch.setattr(get_settings(), "database_path", str(tmp_path / "test.sqlite3"))
    with TestClient(app) as client:
        response = client.post(
            "/api/v1/reviews/upload",
            files={
                "file": (
                    "reviews.csv",
                    b"review_id,location,review_date,rating,service_type,review_text\nsyn-1,North,2025-01-01,5,Cleaning,Great staff".replace(
                        b"Great staff", b"Great staff jane@example.com"
                    ),
                    "text/csv",
                )
            },
        )
        assert response.status_code == 200
        assert response.json()["pii_redaction_count"] == 1
        stored = client.get("/api/v1/reviews").json()["items"][0]
        assert "jane@example.com" not in stored["review_text"]
        assert stored["sentiment"] == "Positive"


def test_confidence_threshold_routes_uncertain_prediction(tmp_path, monkeypatch):
    from app.core.config import get_settings

    settings = get_settings()
    monkeypatch.setattr(settings, "model_dir", str(tmp_path / "no-model"))
    monkeypatch.setattr(settings, "prediction_confidence_threshold", 0.75)
    result = predict("routine visit", 3)
    assert result["sentiment_confidence"] == 0.70
    assert result["prediction_status"] == "needs_review"


def test_review_queue_correction_keeps_original_prediction(tmp_path, monkeypatch):
    from app.core.config import get_settings

    settings = get_settings()
    monkeypatch.setattr(settings, "database_path", str(tmp_path / "queue.sqlite3"))
    monkeypatch.setattr(settings, "model_dir", str(tmp_path / "no-model"))
    monkeypatch.setattr(settings, "prediction_confidence_threshold", 0.95)
    csv_data = b"review_id,location,review_date,rating,service_type,review_text\nsyn-q1,North,2025-01-01,3,Cleaning,Routine visit"
    with TestClient(app) as client:
        uploaded = client.post(
            "/api/v1/reviews/upload",
            files={"file": ("reviews.csv", csv_data, "text/csv")},
        )
        assert uploaded.status_code == 200
        queue = client.get("/api/v1/nlp/review-queue")
        assert queue.status_code == 200 and queue.json()["total"] == 1
        prediction = queue.json()["items"][0]
        assert prediction["prediction_status"] == "needs_review"
        rejected = client.patch(
            f"/api/v1/nlp/predictions/{prediction['prediction_id']}",
            json={
                "sentiment": "Positive",
                "detected_aspects": ["Cleanliness"],
                "reviewed_by": "Reviewer",
            },
        )
        assert rejected.status_code == 401
        corrected = client.patch(
            f"/api/v1/nlp/predictions/{prediction['prediction_id']}",
            headers={"X-Review-Token": "clovepulse-local-review"},
            json={
                "sentiment": "Positive",
                "detected_aspects": ["Cleanliness"],
                "reviewed_by": "Reviewer",
            },
        )
        assert corrected.status_code == 200
        assert corrected.json()["prediction_status"] == "reviewed"
        assert corrected.json()["original_sentiment"] == "Neutral"
        assert corrected.json()["sentiment"] == "Positive"
        assert client.get("/api/v1/nlp/review-queue").json()["total"] == 0
        assert (
            client.get("/api/v1/nlp/predictions?prediction_status=reviewed").json()[
                "total"
            ]
            == 1
        )


def test_training_stores_model_version_and_metrics(tmp_path, monkeypatch):
    from app.core.config import get_settings

    settings = get_settings()
    monkeypatch.setattr(settings, "database_path", str(tmp_path / "models.sqlite3"))
    monkeypatch.setattr(settings, "model_dir", str(tmp_path / "artifacts"))
    dataset = Path(__file__).resolve().parents[2] / "data" / "synthetic_reviews.csv"
    with dataset.open(encoding="utf-8", newline="") as handle:
        records = list(csv.DictReader(handle))
    metrics = train_model(records)
    assert metrics["training_dataset_size"] == len(records)
    assert (
        sum(metrics["confidence_distribution"]["bands"].values())
        == metrics["test_rows"]
    )
    assert {row["model_name"] for row in metrics["model_comparison"]} == {
        "rule-based-baseline",
        "tfidf-logistic-regression",
    }
    with TestClient(app) as client:
        info = client.get("/api/v1/nlp/model-info")
        assert info.status_code == 200
        assert info.json()["model_version"] == metrics["model_version"]
        assert info.json()["training_dataset_size"] == len(records)
        assert (
            client.get("/api/v1/nlp/metrics").json()["confusion_matrix"]
            == metrics["confusion_matrix"]
        )


def test_stage3_prediction_table_migration_preserves_model_output(
    tmp_path, monkeypatch
):
    from app.core.config import get_settings
    from app.db.database import connect

    settings = get_settings()
    database_path = tmp_path / "stage3.sqlite3"
    monkeypatch.setattr(settings, "database_path", str(database_path))
    with sqlite3.connect(database_path) as db:
        db.execute(
            "CREATE TABLE reviews(review_id TEXT PRIMARY KEY,location TEXT,review_date TEXT,rating INTEGER,service_type TEXT,review_text TEXT)"
        )
        db.execute(
            "INSERT INTO reviews VALUES('legacy-1','North','2025-01-01',4,'Cleaning','Friendly staff')"
        )
        db.execute(
            "CREATE TABLE predictions(review_id TEXT PRIMARY KEY,sentiment TEXT NOT NULL,confidence REAL,aspects TEXT NOT NULL,model_name TEXT NOT NULL,model_version TEXT NOT NULL,updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)"
        )
        db.execute(
            "INSERT INTO predictions(review_id,sentiment,confidence,aspects,model_name,model_version) VALUES('legacy-1','Positive',0.65,'[\"Staff friendliness\"]','old-model','0.9')"
        )
    with connect():
        pass
    with sqlite3.connect(database_path) as db:
        row = db.execute(
            "SELECT review_id,sentiment,sentiment_confidence,prediction_status,original_sentiment FROM predictions"
        ).fetchone()
    assert row == ("legacy-1", "Positive", 0.65, "needs_review", "Positive")
