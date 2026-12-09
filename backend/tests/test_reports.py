"""Stage 7 monthly report aggregation, storage, API, and export tests."""

import json

import pytest
from app.core.config import get_settings
from app.db.database import connect
from app.models.schemas import ReportRequest
from app.services import reports as reports_service
from app.services.reports import generate_report, month_bounds, report_html
from fastapi.testclient import TestClient
from main import app


@pytest.fixture
def report_db(tmp_path, monkeypatch):
    settings = get_settings()
    monkeypatch.setattr(settings, "database_path", str(tmp_path / "reports.sqlite3"))
    monkeypatch.setattr(settings, "model_dir", str(tmp_path / "models"))
    monkeypatch.setattr(settings, "rag_llm_api_key", None)
    monkeypatch.setattr(settings, "rag_llm_base_url", None)
    monkeypatch.setattr(settings, "rag_llm_model", None)
    monkeypatch.setattr(reports_service, "REPORT_ROOT", tmp_path / "report-artifacts")
    with connect() as db:
        for month, count, positive_count in (("2025-01", 10, 8), ("2025-02", 10, 6)):
            for index in range(count):
                review_id = f"{month}-{index:02d}"
                sentiment = "Positive" if index < positive_count else "Negative"
                rating = (
                    5 if sentiment == "Positive" else (2 if month == "2025-01" else 3)
                )
                aspect = (
                    "Staff friendliness" if sentiment == "Positive" else "Wait time"
                )
                service = "Cleaning" if index % 2 == 0 else "Consultation"
                review_text = (
                    "Friendly staff made the visit easy."
                    if sentiment == "Positive"
                    else "Wait time and appointment delay were frustrating."
                )
                db.execute(
                    """INSERT INTO reviews(review_id,location,review_date,rating,service_type,review_text,sentiment,aspects)
                    VALUES(?,?,?,?,?,?,?,?)""",
                    (
                        review_id,
                        "North",
                        f"{month}-{10 + index:02d}",
                        rating,
                        service,
                        review_text,
                        sentiment,
                        json.dumps([aspect]),
                    ),
                )
                db.execute(
                    """INSERT INTO predictions(prediction_id,review_id,sentiment,sentiment_confidence,detected_aspects,aspect_confidence,model_name,model_version,prediction_status,original_sentiment,original_detected_aspects)
                    VALUES(?,?,?,?,?,?,?,?,?,?,?)""",
                    (
                        f"p-{review_id}",
                        review_id,
                        sentiment,
                        0.8,
                        json.dumps([aspect]),
                        "{}",
                        "test-model",
                        "test-1",
                        "accepted",
                        sentiment,
                        json.dumps([aspect]),
                    ),
                )
    return tmp_path


def _seed_alert():
    with connect() as db:
        db.execute(
            """INSERT INTO anomaly_alerts(alert_id,location,service_type,aspect,metric_name,current_value,baseline_value,absolute_change,percentage_change,detection_method,severity,evidence_score,current_month,comparison_period,explanation,supporting_review_count,supporting_review_ids,supporting_excerpts,status,created_at,updated_at)
            VALUES('alert-feb','North',NULL,'Wait time','aspect_complaint_percentage',60,20,40,200,'rolling_z_score','Medium',2.6,'2025-02','2025-01','Wait-time complaint rate increased in this monthly slice.',1,'["2025-02-09"]','[{"review_id":"2025-02-09","excerpt":"Wait time and appointment delay were frustrating."}]','Open','2025-02-28','2025-02-28')"""
        )


def test_month_bounds_validation_and_previous_month_rollover():
    assert month_bounds("2025-01") == (
        __import__("datetime").date(2025, 1, 1),
        __import__("datetime").date(2025, 1, 31),
        "2024-12",
    )
    with pytest.raises(ValueError, match="YYYY-MM"):
        month_bounds("2025-13")
    with pytest.raises(ValueError):
        ReportRequest(report_month="2025-2")


def test_monthly_kpis_comparison_location_service_and_themes(report_db):
    report = generate_report(ReportRequest(report_month="2025-02"))
    assert report.report_status == "Generated"
    assert report.kpis.total_reviews == 10
    assert report.kpis.previous_total_reviews == 10
    assert report.kpis.positive_sentiment_percentage == 60
    assert report.kpis.negative_sentiment_percentage == 40
    assert report.kpis.positive_change_percentage_points == -20
    assert report.kpis.rating_change == -0.2
    assert report.locations[0].location == "North"
    assert report.locations[0].review_count == 10
    assert {item.service_type for item in report.services} == {
        "Cleaning",
        "Consultation",
    }
    assert report.top_negative_themes[0].aspect == "Wait time"
    assert report.top_positive_themes[0].aspect == "Staff friendliness"
    assert report.evidence and report.evidence[0].review_id
    assert "synthetic" in report.executive_summary.lower()
    assert all(
        "diagnos" not in action.lower() and "treatment" not in action.lower()
        for action in report.recommended_follow_up_actions
    )


def test_anomaly_evidence_limitations_insufficient_and_llm_fallback(report_db):
    _seed_alert()
    report = generate_report(
        ReportRequest(report_month="2025-02", generation_mode="llm", evidence_limit=3)
    )
    assert report.generation_mode == "local_fallback"
    assert report.kpis.open_anomalies >= 1
    assert report.kpis.high_severity_anomalies <= report.kpis.open_anomalies
    assert any(item.alert_id == "alert-feb" for item in report.anomalies)
    assert any(item.source_type == "anomaly" for item in report.evidence)
    assert any(
        "unavailable" in warning.lower() for warning in report.data_quality_warnings
    )
    insufficient = generate_report(ReportRequest(report_month="2025-03"))
    assert insufficient.report_status == "Insufficient data"
    assert "Insufficient evidence" in insufficient.executive_summary
    assert insufficient.kpis.total_reviews == 0


def test_html_escapes_review_text_and_contains_report_sections(report_db):
    with connect() as db:
        db.execute(
            "UPDATE reviews SET review_text='<script>bad()</script> delayed appointment' WHERE review_id='2025-02-09'"
        )
    report = generate_report(ReportRequest(report_month="2025-02"))
    markup = report_html(report)
    assert "<script>bad()" not in markup
    assert "&lt;script&gt;bad()&lt;/script&gt;" in markup
    for section in (
        "Executive summary",
        "Key performance indicators",
        "Anomalies",
        "Evidence",
        "Limitations",
    ):
        assert section in markup


def test_report_api_persistence_summary_evidence_months_and_downloads(report_db):
    _seed_alert()
    with TestClient(app) as client:
        invalid_month = client.post(
            "/api/v1/reports/monthly", json={"report_month": "2025-2"}
        )
        assert invalid_month.status_code == 422
        invalid_mode = client.post(
            "/api/v1/reports/monthly",
            json={"report_month": "2025-02", "generation_mode": "remote"},
        )
        assert invalid_mode.status_code == 422
        invalid_location = client.post(
            "/api/v1/reports/monthly",
            json={"report_month": "2025-02", "location": "Unknown"},
        )
        assert invalid_location.status_code == 422
        invalid_service = client.post(
            "/api/v1/reports/monthly",
            json={"report_month": "2025-02", "service_type": "Unknown"},
        )
        assert invalid_service.status_code == 422
        response = client.post(
            "/api/v1/reports/monthly",
            json={"report_month": "2025-02", "include_evidence": True},
        )
        assert response.status_code == 200
        report = response.json()
        assert report["report_status"] == "Generated"
        assert report["evidence"]
        assert (
            client.get("/api/v1/reports/monthly/2025-02").json()["report_id"]
            == report["report_id"]
        )
        summary = client.get("/api/v1/reports/monthly/2025-02/summary")
        assert (
            summary.status_code == 200 and summary.json()["kpis"]["total_reviews"] == 10
        )
        evidence = client.get("/api/v1/reports/monthly/2025-02/evidence")
        assert evidence.status_code == 200 and evidence.json()["total"] > 0
        assert (
            client.get("/api/v1/reports/monthly/2025-02/download/json")
            .headers["content-type"]
            .startswith("application/json")
        )
        html_response = client.get("/api/v1/reports/monthly/2025-02/download/html")
        assert html_response.status_code == 200 and "<html" in html_response.text
        assert "2025-02" in client.get("/api/v1/reports/months").json()["items"]
        assert client.get("/api/v1/reports/health").json()["status"] == "ok"
