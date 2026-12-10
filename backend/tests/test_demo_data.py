import csv

from app.core.config import get_settings
from app.db.database import connect, rows
from app.services import demo_data
from fastapi.testclient import TestClient
from main import app


def test_demo_data_is_opt_in(tmp_path, monkeypatch):
    settings = get_settings()
    monkeypatch.setattr(settings, "database_path", str(tmp_path / "demo.sqlite3"))
    monkeypatch.setattr(settings, "seed_synthetic_demo_data", False)
    with connect():
        pass

    assert demo_data.initialize_demo_data() == 0
    assert rows("SELECT COUNT(*) AS count FROM reviews")[0]["count"] == 0


def test_demo_data_seeds_predictions_and_is_idempotent(tmp_path, monkeypatch):
    settings = get_settings()
    monkeypatch.setattr(settings, "database_path", str(tmp_path / "demo.sqlite3"))
    monkeypatch.setattr(settings, "model_dir", str(tmp_path / "models"))
    monkeypatch.setattr(settings, "seed_synthetic_demo_data", True)
    trained = []
    anomaly_refreshes = []

    def record_training(records):
        trained.append(len(records))
        model_path = tmp_path / "models" / "sentiment_model.joblib"
        model_path.parent.mkdir(parents=True, exist_ok=True)
        model_path.touch()

    monkeypatch.setattr(demo_data, "train_model", record_training)
    monkeypatch.setattr(
        demo_data, "refresh_anomaly_data", lambda: anomaly_refreshes.append(True)
    )

    with demo_data.DEMO_DATASET.open(encoding="utf-8", newline="") as stream:
        expected = len(list(csv.DictReader(stream)))

    assert demo_data.initialize_demo_data() == expected
    assert demo_data.initialize_demo_data() == 0
    assert rows("SELECT COUNT(*) AS count FROM reviews")[0]["count"] == expected
    assert rows("SELECT COUNT(*) AS count FROM predictions")[0]["count"] == expected
    assert rows("SELECT COUNT(*) AS count FROM ingestion_runs")[0]["count"] == 1
    assert trained == [expected]
    assert anomaly_refreshes == [True]


def test_enabled_demo_seed_populates_dashboard_on_startup(tmp_path, monkeypatch):
    settings = get_settings()
    monkeypatch.setattr(settings, "database_path", str(tmp_path / "demo.sqlite3"))
    monkeypatch.setattr(settings, "model_dir", str(tmp_path / "models"))
    monkeypatch.setattr(settings, "seed_synthetic_demo_data", True)

    with TestClient(app) as client:
        dashboard = client.get("/api/v1/dashboard")
        model = client.get("/api/v1/nlp/model-info")

    assert dashboard.status_code == 200
    payload = dashboard.json()
    assert payload["total_reviews"] > 0
    assert payload["average_rating"] is not None
    assert sum(payload["sentiment_distribution"].values()) == payload["total_reviews"]
    assert payload["sentiment_by_location"]
    assert model.status_code == 200
    assert model.json()["training_dataset_size"] == payload["total_reviews"]
