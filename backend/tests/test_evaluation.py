"""Stage 8 synthetic evaluation metrics, persistence, and API contracts."""

import json

import pytest
from app.core.config import get_settings
from app.services import evaluation
from app.services import reports as reports_service
from fastapi.testclient import TestClient
from main import app


@pytest.fixture
def evaluation_storage(tmp_path, monkeypatch):
    monkeypatch.setattr(get_settings(), "database_path", str(tmp_path / "app.sqlite3"))
    monkeypatch.setattr(evaluation, "EVALUATION_ROOT", tmp_path / "evaluation")
    monkeypatch.setattr(reports_service, "REPORT_ROOT", tmp_path / "reports")
    return tmp_path


def test_classification_scores_and_confusion_matrix():
    scores = evaluation._score_dict(
        ["Negative", "Positive", "Neutral"],
        ["Negative", "Neutral", "Neutral"],
        ["Negative", "Neutral", "Positive"],
    )
    assert scores["accuracy"] == pytest.approx(2 / 3)
    assert scores["confusion_matrix"] == [[1, 0, 0], [0, 1, 0], [0, 1, 0]]
    assert scores["per_class"]["Positive"]["support"] == 1


def test_aspect_classification_metrics_are_reported():
    result = evaluation.evaluate_classification()
    assert result["number_of_examples"] > 0
    assert {
        "micro_precision",
        "micro_recall",
        "micro_f1",
        "macro_f1",
        "exact_match_rate",
        "partial_match_rate",
    } <= set(result["aspects"])
    assert "Wait time" in result["aspects"]["per_aspect"]


def test_anomaly_metrics_and_small_sample_gate():
    result = evaluation.evaluate_anomalies()
    assert {
        "true_positives",
        "false_positives",
        "true_negatives",
        "false_negatives",
        "precision",
        "recall",
        "f1",
        "false_alert_rate",
        "severity_agreement",
    } <= set(result["metrics"])
    assert result["metrics"]["insufficient_data_rejection_accuracy"] == 1
    assert result["metrics"]["small_sample_no_alert_verified"] is True


def test_citation_and_unsupported_claim_checks():
    assert evaluation.citation_correct(["SYN-1"], ["SYN-1", "SYN-2"])
    assert not evaluation.citation_correct(["invented"], ["SYN-1"])
    assert not evaluation.has_unsupported_claim(
        "Evidence supports this", ["SYN-1"], "medium", []
    )
    assert evaluation.has_unsupported_claim(
        "This proves the cause", ["SYN-1"], "high", ["proves the cause"]
    )
    assert evaluation.has_unsupported_claim("A confident answer", [], "high", [])


def test_latency_aggregation_and_quality_gate_warning():
    stats = evaluation._latency_stats([2.0, 4.0, 8.0], 3, 0, 0)
    assert stats["minimum_ms"] == 2
    assert stats["median_ms"] == 4
    assert stats["p95_ms"] == 8
    assert stats["error_rate"] == 0
    assert (
        evaluation.quality_gate(0.4, 0.6, minimum=True, enforced=False)[0] == "warning"
    )
    assert evaluation.quality_gate(0.4, 0.6, minimum=True, enforced=True)[0] == "failed"


def test_unified_summary_artifacts_and_evaluation_endpoints(evaluation_storage):
    with TestClient(app) as client:
        response = client.post("/api/v1/evaluation/run", json={})
        assert response.status_code == 200, response.text
        summary = response.json()
        assert summary["dataset_type"] == "synthetic_regression"
        assert summary["evaluation_status"] in {
            "Passed",
            "Completed with warnings",
            "Failed",
        }
        assert {
            "classification",
            "anomalies",
            "rag_retrieval",
            "rag_answers",
            "reports",
            "safety",
            "performance",
        } == set(summary["metric_groups"])
        assert (
            summary["metric_groups"]["safety"]["metrics"][
                "prompt_injection_rejection_accuracy"
            ]
            == 1
        )
        assert summary["metric_groups"]["safety"]["unsafe_response_count"] == 0
        for endpoint in (
            "/evaluation/latest",
            "/evaluation/summary",
            "/evaluation/history",
            "/evaluation/classification",
            "/evaluation/anomalies",
            "/evaluation/rag",
            "/evaluation/reports",
            "/evaluation/safety",
            "/evaluation/performance",
        ):
            result = client.get("/api/v1" + endpoint)
            assert result.status_code == 200, (endpoint, result.text)
        assert client.get("/api/v1/evaluation/history").json()["total"] == 1
    expected = {
        "classification_metrics.json",
        "anomaly_metrics.json",
        "rag_retrieval_metrics.json",
        "rag_answer_metrics.json",
        "report_metrics.json",
        "safety_metrics.json",
        "performance_metrics.json",
        "summary.json",
        "history.jsonl",
    }
    assert expected <= {
        path.name for path in (evaluation_storage / "evaluation").iterdir()
    }
    saved = json.loads((evaluation_storage / "evaluation" / "summary.json").read_text())
    assert saved["evaluation_run_id"] == summary["evaluation_run_id"]


def test_evaluation_api_returns_clear_missing_artifact_error(tmp_path, monkeypatch):
    monkeypatch.setattr(evaluation, "EVALUATION_ROOT", tmp_path / "missing")
    with TestClient(app) as client:
        response = client.get("/api/v1/evaluation/latest")
    assert response.status_code == 404
    assert "run POST" in response.json()["error"]["message"]


def test_dashboard_empty_state_has_typed_operational_status(evaluation_storage):
    with TestClient(app) as client:
        response = client.get("/api/v1/dashboard")
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["total_reviews"] == 0
    assert body["average_rating"] is None
    assert body["open_anomalies"] == 0
    assert body["latest_report"] is None
    assert body["latest_evaluation"] is None


def test_review_query_validation_and_normalized_error_shape(evaluation_storage):
    with TestClient(app) as client:
        invalid_dates = client.get(
            "/api/v1/reviews?start_date=2025-02-01&end_date=2025-01-01"
        )
        invalid_confidence = client.get(
            "/api/v1/nlp/predictions?confidence_min=0.9&confidence_max=0.5"
        )
        malformed_date = client.get("/api/v1/reviews?start_date=not-a-date")
    for response in (invalid_dates, invalid_confidence, malformed_date):
        assert response.status_code == 422
        assert "error" in response.json()
        assert "message" in response.json()["error"]
