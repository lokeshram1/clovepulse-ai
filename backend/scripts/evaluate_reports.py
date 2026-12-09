"""Evaluate Stage 7 reports with isolated bundled synthetic review scenarios."""

from __future__ import annotations

import csv
import json
import sys
import tempfile
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

BACKEND = Path(__file__).resolve().parents[1]
PROJECT = BACKEND.parent
sys.path.insert(0, str(BACKEND))

from app.core.config import get_settings
from app.db.database import connect, rows
from app.models.schemas import ReportRequest
from app.services.nlp import predict
from app.services.reports import generate_report, month_bounds


def _seed(database: Path, model_dir: Path) -> None:
    settings = get_settings()
    settings.database_path = str(database)
    settings.model_dir = str(model_dir)
    csv_path = PROJECT / "data" / "synthetic_reviews.csv"
    with csv_path.open(encoding="utf-8", newline="") as stream:
        records = list(csv.DictReader(stream))
    with connect() as db:
        for row in records:
            result = predict(row["review_text"], int(row["rating"]))
            db.execute(
                """INSERT INTO reviews(review_id,location,review_date,rating,service_type,review_text,sentiment,sentiment_confidence,aspects,model_name,model_version)
                VALUES(?,?,?,?,?,?,?,?,?,?,?)""",
                (
                    row["review_id"],
                    row["location"],
                    row["review_date"],
                    int(row["rating"]),
                    row["service_type"],
                    row["review_text"],
                    result["sentiment"],
                    result["sentiment_confidence"],
                    json.dumps(result["detected_aspects"]),
                    result["model_name"],
                    result["model_version"],
                ),
            )
            db.execute(
                """INSERT INTO predictions(prediction_id,review_id,sentiment,sentiment_confidence,detected_aspects,aspect_confidence,model_name,model_version,prediction_status,original_sentiment,original_detected_aspects)
                VALUES(?,?,?,?,?,?,?,?,?,?,?)""",
                (
                    f"eval-{row['review_id']}",
                    row["review_id"],
                    result["sentiment"],
                    result["sentiment_confidence"],
                    json.dumps(result["detected_aspects"]),
                    json.dumps(result["aspect_confidence"]),
                    result["model_name"],
                    result["model_version"],
                    result["prediction_status"],
                    result["sentiment"],
                    json.dumps(result["detected_aspects"]),
                ),
            )


def _count(month: str) -> int:
    return int(
        rows(
            "SELECT COUNT(*) AS n FROM reviews WHERE substr(review_date,1,7)=?",
            (month,),
        )[0]["n"]
    )


def evaluate() -> dict[str, Any]:
    scenarios = json.loads(
        (BACKEND / "evaluation" / "report_scenarios.json").read_text(encoding="utf-8")
    )
    kpi_correct = mom_correct = evidence_present = anomaly_correct = missing_correct = (
        unsupported
    ) = 0
    latency_ms: list[float] = []
    kpi_checks = mom_checks = evidence_checks = anomaly_checks = 0
    supported_cases = 0
    missing_checks = sum(
        1 for item in scenarios if item["scenario"] == "Missing-data handling"
    )
    with tempfile.TemporaryDirectory(prefix="clovepulse-report-eval-") as temporary:
        temp = Path(temporary)
        _seed(temp / "report-evaluation.sqlite3", temp / "models")
        for scenario in scenarios:
            month = scenario["report_month"]
            _, _, comparison = month_bounds(month)
            expected_current = _count(month)
            expected_previous = _count(comparison)
            started = time.perf_counter()
            report = generate_report(
                ReportRequest(
                    report_month=month, include_evidence=True, evidence_limit=30
                )
            )
            latency_ms.append((time.perf_counter() - started) * 1000)
            kpi_checks += 1
            kpi_correct += int(report.kpis.total_reviews == expected_current)
            if expected_previous or expected_current:
                mom_checks += 1
                mom_correct += int(
                    report.kpis.review_volume_change
                    == expected_current - expected_previous
                )
            if expected_current:
                evidence_checks += 1
                evidence_present += int(report.evidence_count > 0)
            expected_alerts = {
                item["alert_id"]
                for item in rows(
                    "SELECT alert_id FROM anomaly_alerts WHERE current_month=?",
                    (month,),
                )
            }
            anomaly_checks += 1
            anomaly_correct += int(
                {item.alert_id for item in report.anomalies} == expected_alerts
            )
            if expected_current >= 5 and report.evidence_count:
                supported_cases += 1
                cited = any(
                    item.review_id and item.review_id in report.executive_summary
                    for item in report.evidence
                )
                cited = cited or any(
                    item.alert_id and item.alert_id in report.executive_summary
                    for item in report.anomalies
                )
                unsupported += int(not cited)
            if scenario["scenario"] == "Missing-data handling":
                missing_correct += int(
                    report.report_status == "Insufficient data"
                    and "Insufficient evidence" in report.executive_summary
                )

    unsupported_denominator = max(1, supported_cases)
    result = {
        "generated_at": datetime.now(UTC).isoformat(),
        "evaluation_dataset_size": len(scenarios),
        "kpi_calculation_correctness": kpi_correct / max(1, kpi_checks),
        "month_over_month_calculation_correctness": mom_correct / max(1, mom_checks),
        "evidence_presence": evidence_present / max(1, evidence_checks),
        "anomaly_inclusion_correctness": anomaly_correct / max(1, anomaly_checks),
        "unsupported_claim_rate": unsupported / unsupported_denominator,
        "missing_data_handling_accuracy": missing_correct / max(1, missing_checks),
        "average_report_generation_latency_ms": sum(latency_ms)
        / max(1, len(latency_ms)),
        "synthetic_data_only": True,
        "note": "Regression measurements on bundled synthetic monthly scenarios only; they do not represent actual Clove Dental performance.",
    }
    output = BACKEND / "artifacts" / "report_metrics.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2), encoding="utf-8")
    return result


if __name__ == "__main__":
    print(json.dumps(evaluate(), indent=2))
