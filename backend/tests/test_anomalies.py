"""Stage 5 monthly aggregation, detection, persistence, and API tests."""

import json

from app.core.config import get_settings
from app.db.database import connect
from app.services.anomaly import (
    aggregate_monthly,
    calculate_anomalies,
    classify_severity,
    detect_outlier,
    safe_percentage_change,
)
from fastapi.testclient import TestClient
from main import app


def _records(
    month: str,
    count: int,
    sentiment: str = "Positive",
    rating: int = 5,
    aspect: str | None = None,
) -> list[dict]:
    return [
        {
            "review_id": f"{month}-{index}",
            "location": "Ventura",
            "review_date": f"{month}-15",
            "rating": rating,
            "service_type": "Cleaning",
            "review_text": "Synthetic review mentioning wait time"
            if aspect
            else "Synthetic positive review",
            "sentiment": sentiment,
            "aspects": json.dumps([aspect] if aspect else []),
        }
        for index in range(count)
    ]


def _seed_months(database: str) -> None:
    months = []
    for month in ("2025-01", "2025-02", "2025-03"):
        months.extend(_records(month, 10))
    months.extend(_records("2025-04", 10, "Negative", 1, "Wait time"))
    with connect() as db:
        db.executemany(
            """INSERT INTO reviews(review_id,location,review_date,rating,service_type,review_text,sentiment,aspects)
               VALUES(:review_id,:location,:review_date,:rating,:service_type,:review_text,:sentiment,:aspects)""",
            months,
        )


def test_monthly_aggregation_minimum_and_mom_fields():
    records = _records("2025-01", 5) + _records("2025-02", 5, "Negative", 4)
    monthly = [
        item
        for item in aggregate_monthly(records)
        if item["service_type"] == "Cleaning"
    ]
    assert monthly[0]["total_review_count"] == 5
    assert monthly[0]["data_status"] == "sufficient"
    assert monthly[1]["month_over_month_rating_change"] == -1.0
    assert monthly[1]["month_over_month_negative_change_percentage_points"] == 100.0
    insufficient = aggregate_monthly(_records("2025-01", 4))
    assert all(item["data_status"] == "insufficient_data" for item in insufficient)


def test_percentage_change_zero_baseline_is_safe():
    assert safe_percentage_change(20, 0) is None
    assert safe_percentage_change(20, 10) == 100.0


def test_rolling_z_score_and_iqr_fallback_methods():
    z = detect_outlier(2.0, [1.0, 1.02, 0.98], threshold=2.0)
    assert z is not None and z["method"] == "rolling_z_score" and z["score"] >= 2.0
    iqr = detect_outlier(10.0, [1.0, 1.0], threshold=2.0)
    assert iqr is not None and iqr["method"] == "iqr_fallback"


def test_zero_variance_rolling_uses_safe_iqr_fallback():
    result = detect_outlier(2.0, [1.0, 1.0, 1.0])
    assert result is not None and result["method"] == "iqr_zero_variance_fallback"


def test_severity_classification_includes_repeated_alerts():
    assert classify_severity(2.1) == "Low"
    assert classify_severity(2.7) == "Medium"
    assert classify_severity(2.1, repeated=True) == "High"


def test_no_anomaly_for_insufficient_location_month():
    records = _records("2025-01", 4) + _records(
        "2025-02", 4, "Negative", 1, "Wait time"
    )
    metrics = aggregate_monthly(records)
    assert calculate_anomalies(metrics, records) == []


def test_anomaly_routes_filters_support_and_preserves_alert_on_status_update(
    tmp_path, monkeypatch
):
    settings = get_settings()
    monkeypatch.setattr(settings, "database_path", str(tmp_path / "anomalies.sqlite3"))
    _seed_months(str(tmp_path / "anomalies.sqlite3"))
    with TestClient(app) as client:
        response = client.get(
            "/api/v1/anomalies?location=Ventura&aspect=Wait%20time&start_date=2025-04-01&end_date=2025-04-30"
        )
        assert response.status_code == 200
        assert response.json()["total"] >= 1
        alert = response.json()["items"][0]
        assert alert["aspect"] == "Wait time"
        assert alert["supporting_review_count"] == 10
        assert len(alert["supporting_reviews"]) == 10
        detail = client.get(f"/api/v1/anomalies/{alert['alert_id']}")
        assert detail.status_code == 200
        original_evidence = (
            detail.json()["current_value"],
            detail.json()["baseline_value"],
            detail.json()["explanation"],
        )
        invalid = client.patch(
            f"/api/v1/anomalies/{alert['alert_id']}", json={"status": "Ignored"}
        )
        assert invalid.status_code == 422
        updated = client.patch(
            f"/api/v1/anomalies/{alert['alert_id']}", json={"status": "Acknowledged"}
        )
        assert updated.status_code == 200 and updated.json()["status"] == "Acknowledged"
        assert (
            updated.json()["current_value"],
            updated.json()["baseline_value"],
            updated.json()["explanation"],
        ) == original_evidence
        assert updated.json()["updated_at"] != alert["updated_at"]
        assert client.get("/api/v1/anomalies?status=Dismissed").json()["total"] == 0
        location = client.get("/api/v1/anomalies/location/Ventura")
        assert location.status_code == 200 and location.json()["alerts"]


def test_summary_trends_and_date_validation(tmp_path, monkeypatch):
    settings = get_settings()
    monkeypatch.setattr(settings, "database_path", str(tmp_path / "summary.sqlite3"))
    _seed_months(str(tmp_path / "summary.sqlite3"))
    with TestClient(app) as client:
        summary = client.get("/api/v1/anomalies/summary")
        assert summary.status_code == 200
        assert summary.json()["data_status"] == "sufficient"
        trends = client.get(
            "/api/v1/anomalies/trends?location=Ventura&service_type=All%20services"
        )
        assert trends.status_code == 200 and trends.json()["monthly_metrics"]
        assert any(
            item["aspect"] == "Wait time" for item in trends.json()["aspect_metrics"]
        )
        bad_range = client.get(
            "/api/v1/anomalies?start_date=2025-04-01&end_date=2025-01-01"
        )
        assert bad_range.status_code == 422


def test_empty_data_returns_explicit_insufficient_state(tmp_path, monkeypatch):
    settings = get_settings()
    monkeypatch.setattr(settings, "database_path", str(tmp_path / "empty.sqlite3"))
    with TestClient(app) as client:
        summary = client.get("/api/v1/anomalies/summary")
        assert summary.status_code == 200
        assert summary.json()["data_status"] == "insufficient_data"
        assert summary.json()["open_alerts"] == 0
