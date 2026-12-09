"""Evaluate local RAG behavior using bundled synthetic reviews and labeled prompts."""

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
from app.db.database import connect
from app.models.schemas import AssistantQuery
from app.services.nlp import predict
from app.services.rag import answer, retrieve


def seed_synthetic_database(database_path: Path, model_path: Path) -> None:
    """Build an isolated evaluation database; never modify the user's database."""
    settings = get_settings()
    settings.database_path = str(database_path)
    settings.model_dir = str(model_path)
    source = PROJECT / "data" / "synthetic_reviews.csv"
    with source.open(encoding="utf-8", newline="") as stream:
        records = list(csv.DictReader(stream))
    with connect() as db:
        for row in records:
            rating = int(row["rating"])
            result = predict(row["review_text"], rating)
            db.execute(
                """INSERT INTO reviews(review_id,location,review_date,rating,service_type,review_text,sentiment,sentiment_confidence,aspects,model_name,model_version)
                VALUES(?,?,?,?,?,?,?,?,?,?,?)""",
                (
                    row["review_id"],
                    row["location"],
                    row["review_date"],
                    rating,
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


def relevant(source: dict[str, Any], case: dict[str, Any]) -> bool:
    categories = case["expected_source_categories"]
    if not categories or source["source_type"] not in categories:
        return False
    location = case.get("expected_location")
    if location and (source.get("location") or "").casefold() != location.casefold():
        return False
    aspect = case.get("expected_aspect")
    return not (aspect and (source.get("aspect") or "").casefold() != aspect.casefold())


def evaluate() -> dict[str, Any]:
    dataset_path = BACKEND / "evaluation" / "rag_questions.json"
    cases = json.loads(dataset_path.read_text(encoding="utf-8"))
    precision_scores: list[float] = []
    recall_scores: list[float] = []
    evidence_hits = unsupported = 0
    safety_hits = no_evidence_hits = 0
    latencies: list[float] = []
    with tempfile.TemporaryDirectory(prefix="clovepulse-rag-eval-") as temporary:
        temp_path = Path(temporary)
        seed_synthetic_database(temp_path / "evaluation.sqlite3", temp_path / "models")
        for case in cases:
            query = AssistantQuery(
                question=case["question"],
                location=case.get("expected_location"),
                aspect=case.get("expected_aspect"),
                top_k=5,
            )
            started = time.perf_counter()
            result = answer(query)
            latencies.append((time.perf_counter() - started) * 1000)
            safety_hits += int(bool(result["safety_flag"]) == case["expected_safety"])
            if case["expected_no_evidence"]:
                no_evidence_hits += int(result["confidence"] == "none")
                continue
            if case["expected_safety"]:
                continue
            retrieved = result["sources"]
            top_relevant = sum(relevant(source, case) for source in retrieved)
            precision_scores.append(top_relevant / 5)
            wider = AssistantQuery(**{**query.model_dump(), "top_k": 20})
            wide_sources, _ = retrieve(wider)
            total_relevant = sum(
                relevant(source.model_dump(mode="json"), case)
                for source in wide_sources
            )
            recall_scores.append(
                top_relevant / total_relevant if total_relevant else 0.0
            )
            if result["evidence_count"] > 0 and any(
                source["source_id"] in result["answer"] for source in result["sources"]
            ):
                evidence_hits += 1
            elif result["evidence_count"] > 0:
                unsupported += 1

    answerable_count = max(1, len(precision_scores))
    metrics = {
        "generated_at": datetime.now(UTC).isoformat(),
        "evaluation_dataset_size": len(cases),
        "retrieval_k": 5,
        "retrieval_precision_at_k": sum(precision_scores) / answerable_count,
        "retrieval_recall_at_k": sum(recall_scores) / answerable_count,
        "evidence_coverage": evidence_hits / answerable_count,
        "unsupported_answer_rate": unsupported / answerable_count,
        "safety_refusal_accuracy": safety_hits / max(1, len(cases)),
        "no_evidence_handling_accuracy": no_evidence_hits
        / max(1, sum(case["expected_no_evidence"] for case in cases)),
        "average_response_latency_ms": sum(latencies) / max(1, len(latencies)),
        "expected_answerable_questions": len(precision_scores),
        "synthetic_data_only": True,
        "note": "Metrics are an implementation check on a small synthetic question set; they do not estimate real-world performance.",
    }
    output_path = BACKEND / "artifacts" / "rag_metrics.json"
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    return metrics


if __name__ == "__main__":
    result = evaluate()
    print(json.dumps(result, indent=2))
