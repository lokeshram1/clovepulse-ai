"""Transparent rule baseline and persisted TF-IDF sentiment classifier."""

import json
import logging
import re
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import joblib
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    precision_recall_fscore_support,
)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline

from app.core.config import get_settings

logger = logging.getLogger(__name__)
ASPECT_KEYWORDS = {
    "Staff friendliness": ["friendly", "kind", "staff", "reception", "welcoming"],
    "Wait time": ["wait", "waiting", "waited", "late", "delay"],
    "Pain management": ["pain", "hurt", "numb", "gentle", "comfort"],
    "Scheduling": ["schedule", "appointment", "reschedule", "available"],
    "Insurance experience": ["insurance", "claim", "coverage", "billing"],
    "Cleanliness": ["clean", "tidy", "sanitized", "hygiene"],
    "Doctor communication": [
        "doctor",
        "dentist",
        "explained",
        "communication",
        "answer",
    ],
}
MODEL_NAME = "tfidf-logistic-regression"
BASELINE_NAME = "rule-based-baseline"
BASELINE_VERSION = "1.0.0"
MODEL_VERSION = "1.0.0"


def _aspect_confidence(text: str, aspects: list[str]) -> dict[str, float]:
    """Estimate keyword evidence strength for each detected aspect."""
    normalized = text.casefold()
    return {
        aspect: min(
            0.95,
            0.72 + 0.12 * sum(word in normalized for word in ASPECT_KEYWORDS[aspect]),
        )
        for aspect in aspects
    }


def _apply_review_policy(
    result: dict[str, Any], threshold: float | None = None
) -> dict[str, Any]:
    """Set the queue status using the configured sentiment confidence floor."""
    from app.core.config import get_settings

    cutoff = (
        get_settings().prediction_confidence_threshold
        if threshold is None
        else threshold
    )
    result["prediction_status"] = (
        "needs_review"
        if result["sentiment_confidence"] is None
        or result["sentiment_confidence"] < cutoff
        else "accepted"
    )
    return result


def detect_aspects(text: str) -> list[str]:
    """Return all aspect categories with at least one matching keyword."""
    normalized = text.casefold()
    return [
        aspect
        for aspect, words in ASPECT_KEYWORDS.items()
        if any(re.search(r"\b" + re.escape(word) + r"\b", normalized) for word in words)
    ]


def rule_predict(text: str, rating: int | None = None) -> dict[str, Any]:
    """Rating and keyword sentiment baseline, distinct from learned model."""
    words = text.casefold()
    pos = sum(
        w in words
        for w in (
            "great",
            "excellent",
            "friendly",
            "comfortable",
            "clean",
            "recommend",
            "helpful",
        )
    )
    neg = sum(
        w in words
        for w in (
            "poor",
            "rude",
            "painful",
            "waited",
            "delay",
            "dirty",
            "confusing",
            "unhappy",
        )
    )
    if rating is not None:
        sentiment = (
            "Positive" if rating >= 4 else "Negative" if rating <= 2 else "Neutral"
        )
    else:
        sentiment = "Positive" if pos > neg else "Negative" if neg > pos else "Neutral"
    confidence = (
        (0.78 if rating in (1, 2, 4, 5) else 0.70)
        if rating is not None
        else min(0.90, 0.55 + 0.12 * abs(pos - neg))
    )
    confidence = min(
        0.98, confidence + (0.08 if pos and not neg or neg and not pos else 0)
    )
    aspects = detect_aspects(text)
    return _apply_review_policy(
        {
            "sentiment": sentiment,
            "sentiment_confidence": confidence,
            "confidence": confidence,
            "detected_aspects": aspects,
            "aspects": aspects,
            "aspect_confidence": _aspect_confidence(text, aspects),
            "model_name": BASELINE_NAME,
            "model_version": BASELINE_VERSION,
        }
    )


def _confidence_distribution(values: list[float], threshold: float) -> dict[str, Any]:
    """Summarize probability coverage and the configured low-confidence rate."""
    total = len(values)
    low_boundary = min(0.50, threshold)
    high_boundary = max(0.50, threshold)
    return {
        "bands": {
            "low_confidence_band": sum(value < low_boundary for value in values),
            "medium_confidence_band": sum(
                low_boundary <= value < high_boundary for value in values
            ),
            "high_confidence_band": sum(value >= high_boundary for value in values),
        },
        "low_confidence_count": sum(value < threshold for value in values),
        "low_confidence_percentage": round(
            100 * sum(value < threshold for value in values) / total, 2
        )
        if total
        else 0.0,
        "threshold": threshold,
        "band_boundaries": {
            "low_upper_exclusive": low_boundary,
            "high_lower_inclusive": high_boundary,
        },
        "sample_size": total,
    }


def train_model(records: list[dict[str, Any]]) -> dict[str, Any]:
    """Train, evaluate and persist a reproducible TF-IDF logistic model."""
    texts = [str(row["review_text"]) for row in records]
    labels = [
        "Positive"
        if int(row["rating"]) >= 4
        else "Negative"
        if int(row["rating"]) <= 2
        else "Neutral"
        for row in records
    ]
    if len(set(labels)) < 2 or min([labels.count(x) for x in set(labels)]) < 2:
        raise ValueError(
            "Training needs at least two sentiment classes with two examples each"
        )
    x_train, x_test, y_train, y_test = train_test_split(
        texts, labels, test_size=0.25, random_state=42, stratify=labels
    )
    model = Pipeline(
        [
            (
                "tfidf",
                TfidfVectorizer(ngram_range=(1, 2), min_df=1, max_features=12000),
            ),
            ("classifier", LogisticRegression(max_iter=1000, random_state=42)),
        ]
    )
    model.fit(x_train, y_train)
    predicted = model.predict(x_test)
    probabilities = model.predict_proba(x_test)
    confidence_values = [float(max(probability)) for probability in probabilities]
    classes = sorted(set(labels))
    precision, recall, f1, _ = precision_recall_fscore_support(
        y_test, predicted, labels=classes, average="weighted", zero_division=0
    )
    artifact = Path(get_settings().model_dir)
    artifact.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, artifact / "sentiment_model.joblib")
    training_timestamp = datetime.now(UTC).isoformat()
    model_version = f"1.0.0-{datetime.now(UTC).strftime('%Y%m%dT%H%M%SZ')}"
    threshold = (
        __import__("app.core.config", fromlist=["get_settings"])
        .get_settings()
        .prediction_confidence_threshold
    )
    baseline_predictions = [rule_predict(text, None)["sentiment"] for text in x_test]
    baseline_precision, baseline_recall, baseline_f1, _ = (
        precision_recall_fscore_support(
            y_test,
            baseline_predictions,
            labels=classes,
            average="weighted",
            zero_division=0,
        )
    )
    ml_accuracy = accuracy_score(y_test, predicted)
    baseline_accuracy = accuracy_score(y_test, baseline_predictions)
    comparison = [
        {
            "model_name": BASELINE_NAME,
            "accuracy": baseline_accuracy,
            "precision": baseline_precision,
            "recall": baseline_recall,
            "f1": baseline_f1,
        },
        {
            "model_name": MODEL_NAME,
            "accuracy": ml_accuracy,
            "precision": precision,
            "recall": recall,
            "f1": f1,
        },
    ]
    better_model = max(comparison, key=lambda item: (item["f1"], item["accuracy"]))[
        "model_name"
    ]
    metrics = {
        "model_name": MODEL_NAME,
        "model_version": model_version,
        "training_timestamp": training_timestamp,
        "training_dataset_size": len(records),
        "accuracy": ml_accuracy,
        "precision": precision,
        "recall": recall,
        "f1": f1,
        "labels": classes,
        "confusion_matrix": confusion_matrix(
            y_test, predicted, labels=classes
        ).tolist(),
        "classification_report": classification_report(
            y_test, predicted, labels=classes, output_dict=True, zero_division=0
        ),
        "test_rows": len(y_test),
        "confidence_distribution": _confidence_distribution(
            confidence_values, threshold
        ),
        "low_confidence_predictions": sum(
            value < threshold for value in confidence_values
        ),
        "low_confidence_percentage": _confidence_distribution(
            confidence_values, threshold
        )["low_confidence_percentage"],
        "confidence_threshold": threshold,
        "model_comparison": comparison,
        "better_model": better_model,
        "active_model": MODEL_NAME,
    }
    (artifact / "metrics.json").write_text(
        json.dumps(metrics, indent=2), encoding="utf-8"
    )
    from app.db.database import connect

    with connect() as db:
        db.execute("UPDATE model_versions SET active=0")
        db.execute(
            """INSERT OR REPLACE INTO model_versions(model_version,model_name,training_timestamp,training_dataset_size,evaluation_metrics,active)
          VALUES(?,?,?,?,?,1)""",
            (
                model_version,
                MODEL_NAME,
                training_timestamp,
                len(records),
                json.dumps(metrics),
            ),
        )
    logger.info("Trained %s on %d rows", MODEL_NAME, len(x_train))
    return metrics


def predict(text: str, rating: int | None = None) -> dict[str, Any]:
    """Use trained model when present; otherwise expose the rule baseline."""
    path = Path(get_settings().model_dir) / "sentiment_model.joblib"
    if not path.exists():
        return rule_predict(text, rating)
    model = joblib.load(path)
    probabilities = model.predict_proba([text])[0]
    index = int(probabilities.argmax())
    metadata_path = path.parent / "metrics.json"
    metadata = (
        json.loads(metadata_path.read_text(encoding="utf-8"))
        if metadata_path.exists()
        else {}
    )
    aspects = detect_aspects(text)
    return _apply_review_policy(
        {
            "sentiment": str(model.classes_[index]),
            "sentiment_confidence": float(probabilities[index]),
            "confidence": float(probabilities[index]),
            "aspects": aspects,
            "detected_aspects": aspects,
            "aspect_confidence": _aspect_confidence(text, aspects),
            "model_name": MODEL_NAME,
            "model_version": metadata.get("model_version", MODEL_VERSION),
        }
    )
