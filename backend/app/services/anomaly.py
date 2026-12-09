"""Explainable monthly location/service anomaly analysis."""

import hashlib
import json
import logging
from collections import Counter, defaultdict
from datetime import UTC, date, datetime
from statistics import mean, stdev
from typing import Any

from app.core.config import get_settings
from app.db.database import connect, rows

logger = logging.getLogger(__name__)
ASPECTS = (
    "Staff friendliness",
    "Wait time",
    "Pain management",
    "Scheduling",
    "Insurance experience",
    "Cleanliness",
    "Doctor communication",
)


def safe_percentage_change(current: float, previous: float) -> float | None:
    """Return a relative percentage change, treating a zero baseline as undefined."""
    if previous == 0:
        return None
    return round((current - previous) / abs(previous) * 100, 2)


def _review_month(value: str) -> str:
    try:
        return date.fromisoformat(value[:10]).strftime("%Y-%m")
    except ValueError:
        logger.warning(
            "Ignoring review with invalid date during monthly aggregation: %s", value
        )
        return ""


def aggregate_monthly(
    records: list[dict[str, Any]], minimum_reviews: int | None = None
) -> list[dict[str, Any]]:
    """Aggregate location/service/month metrics; complaints are negative reviews by aspect."""
    minimum = (
        minimum_reviews
        if minimum_reviews is not None
        else get_settings().anomaly_minimum_reviews
    )
    groups: dict[tuple[str, str, str], list[dict[str, Any]]] = defaultdict(list)
    for record in records:
        month = _review_month(str(record.get("review_date", "")))
        if not month:
            continue
        location = str(record.get("location", "Unknown"))
        service = str(record.get("service_type", "Unknown"))
        groups[(location, "All services", month)].append(record)
        groups[(location, service, month)].append(record)

    output: list[dict[str, Any]] = []
    grouped_series: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    for (location, service, month), items in groups.items():
        total = len(items)
        sentiments = Counter(str(item.get("sentiment") or "Neutral") for item in items)
        negative = [
            item
            for item in items
            if str(item.get("sentiment") or "Neutral") == "Negative"
        ]
        ratings = [
            float(item["rating"]) for item in items if item.get("rating") is not None
        ]
        complaint_counts: Counter[str] = Counter()
        for item in negative:
            try:
                aspects = (
                    json.loads(item.get("aspects") or "[]")
                    if isinstance(item.get("aspects"), str)
                    else item.get("aspects", [])
                )
            except json.JSONDecodeError:
                aspects = []
            complaint_counts.update(aspect for aspect in aspects if aspect in ASPECTS)
        metric = {
            "location": location,
            "service_type": service,
            "month": month,
            "total_review_count": total,
            "average_rating": round(mean(ratings), 3) if ratings else None,
            "positive_percentage": round(sentiments["Positive"] / total * 100, 2),
            "neutral_percentage": round(sentiments["Neutral"] / total * 100, 2),
            "negative_percentage": round(sentiments["Negative"] / total * 100, 2),
            "negative_review_count": len(negative),
            "complaints_by_aspect": dict(complaint_counts),
            "complaint_percentage_by_aspect": {
                aspect: round(count / total * 100, 2)
                for aspect, count in complaint_counts.items()
            },
            "month_over_month_rating_change": None,
            "month_over_month_rating_percentage_change": None,
            "month_over_month_negative_change_percentage_points": None,
            "month_over_month_negative_percentage_change": None,
            "data_status": "sufficient" if total >= minimum else "insufficient_data",
        }
        grouped_series[(location, service)].append(metric)
        output.append(metric)

    for series in grouped_series.values():
        series.sort(key=lambda metric: metric["month"])
        for index, current in enumerate(series):
            if index == 0:
                continue
            previous = series[index - 1]
            if (
                current["average_rating"] is not None
                and previous["average_rating"] is not None
            ):
                change = current["average_rating"] - previous["average_rating"]
                current["month_over_month_rating_change"] = round(change, 3)
                current["month_over_month_rating_percentage_change"] = (
                    safe_percentage_change(
                        current["average_rating"], previous["average_rating"]
                    )
                )
            negative_change = (
                current["negative_percentage"] - previous["negative_percentage"]
            )
            current["month_over_month_negative_change_percentage_points"] = round(
                negative_change, 2
            )
            current["month_over_month_negative_percentage_change"] = (
                safe_percentage_change(
                    current["negative_percentage"], previous["negative_percentage"]
                )
            )
    return sorted(
        output,
        key=lambda metric: (
            metric["location"],
            metric["service_type"],
            metric["month"],
        ),
    )


def _quantile(values: list[float], fraction: float) -> float:
    ordered = sorted(values)
    position = (len(ordered) - 1) * fraction
    lower = int(position)
    upper = min(lower + 1, len(ordered) - 1)
    return ordered[lower] + (ordered[upper] - ordered[lower]) * (position - lower)


def detect_outlier(
    current: float, history: list[float], threshold: float | None = None
) -> dict[str, Any] | None:
    """Use rolling z-score with >=3 periods, otherwise the Tukey 1.5×IQR rule."""
    cutoff = (
        threshold if threshold is not None else get_settings().anomaly_z_score_threshold
    )
    if len(history) >= 3:
        baseline = mean(history[-6:])
        deviation = stdev(history[-6:])
        if deviation > 0:
            z_score = (current - baseline) / deviation
            if abs(z_score) < cutoff:
                return None
            return {
                "baseline": baseline,
                "method": "rolling_z_score",
                "score": abs(z_score),
                "direction": "above" if z_score > 0 else "below",
            }
        # Zero historical variance makes a z-score undefined. The IQR rule is stable here.
        method = "iqr_zero_variance_fallback"
    else:
        method = "iqr_fallback"
    q1, q3 = _quantile(history, 0.25), _quantile(history, 0.75)
    iqr = q3 - q1
    low_fence, high_fence = q1 - 1.5 * iqr, q3 + 1.5 * iqr
    if low_fence <= current <= high_fence:
        return None
    distance = low_fence - current if current < low_fence else current - high_fence
    score = 2.0 + distance / (iqr if iqr else max(abs(q1), 1.0))
    return {
        "baseline": mean(history),
        "method": method,
        "score": score,
        "direction": "above" if current > high_fence else "below",
    }


def classify_severity(score: float, repeated: bool = False) -> str:
    """Map statistical evidence magnitude to a consistent operational severity."""
    if repeated or score >= 3.5:
        return "High"
    if score >= 2.5:
        return "Medium"
    return "Low"


def _supporting_reviews(
    location: str,
    service: str,
    month: str,
    aspect: str | None,
    metric_name: str,
    cap: int = 1000,
) -> list[dict[str, str]]:
    sql = "SELECT review_id,review_text,sentiment,aspects FROM reviews WHERE location=? AND substr(review_date,1,7)=?"
    params: tuple[Any, ...] = (location, month)
    if service != "All services":
        sql += " AND service_type=?"
        params += (service,)
    items = rows(sql + " ORDER BY review_date DESC", params)
    supported = []
    for item in items:
        try:
            aspects = json.loads(item["aspects"] or "[]")
        except json.JSONDecodeError:
            aspects = []
        if aspect and (item["sentiment"] != "Negative" or aspect not in aspects):
            continue
        if (
            metric_name == "negative_sentiment_percentage"
            and item["sentiment"] != "Negative"
        ):
            continue
        supported.append(
            {"review_id": item["review_id"], "excerpt": str(item["review_text"])[:240]}
        )
        if len(supported) >= cap:
            break
    return supported


def _alert_key(
    location: str, service: str, month: str, metric: str, aspect: str | None
) -> str:
    source = "|".join((location, service, month, metric, aspect or ""))
    return hashlib.sha256(source.encode("utf-8")).hexdigest()[:24]


def _severity_explanation(
    metric: str,
    aspect: str | None,
    current: float,
    baseline: float,
    change_pct: float | None,
    detection: dict[str, Any],
    severity: str,
) -> str:
    is_percentage = metric in {
        "negative_sentiment_percentage",
        "aspect_complaint_percentage",
    }
    label = (
        f"{aspect} complaints as a share of monthly reviews"
        if aspect
        else metric.replace("_", " ")
    )
    unit = "%" if is_percentage else ""
    pct = f" ({change_pct:+.1f}% relative change)" if change_pct is not None else ""
    return f"{label} changed from {baseline:.2f}{unit} to {current:.2f}{unit}{pct}. The current value is {detection['score']:.2f} evidence units {detection['direction']} the historical baseline using {detection['method']}; classified {severity.lower()}. This is a review signal, not proof of a problem."


def calculate_anomalies(
    metrics: list[dict[str, Any]],
    records: list[dict[str, Any]] | None = None,
    threshold: float | None = None,
) -> list[dict[str, Any]]:
    """Compare each eligible month with earlier eligible periods per location/service metric."""
    minimum = get_settings().anomaly_minimum_reviews
    records = records if records is not None else rows("SELECT * FROM reviews")
    by_series: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    for metric in metrics:
        if metric["data_status"] == "sufficient":
            by_series[(metric["location"], metric["service_type"])].append(metric)
    alerts: list[dict[str, Any]] = []
    for (location, service), series in by_series.items():
        series.sort(key=lambda metric: metric["month"])
        seen_anomalies: set[tuple[str, str | None]] = set()
        aspects = set(ASPECTS)
        for index, current_metric in enumerate(series):
            historical = series[:index]
            if not historical:
                continue
            if current_metric["total_review_count"] < minimum:
                continue
            current_values = {
                "average_rating": current_metric["average_rating"],
                "negative_sentiment_percentage": current_metric["negative_percentage"],
            }
            metric_histories = {
                "average_rating": [
                    float(item["average_rating"])
                    for item in historical
                    if item["average_rating"] is not None
                ],
                "negative_sentiment_percentage": [
                    float(item["negative_percentage"]) for item in historical
                ],
            }
            for metric_name, current_value in current_values.items():
                history = metric_histories[metric_name]
                if current_value is None or not history:
                    continue
                detection = detect_outlier(float(current_value), history, threshold)
                if detection is None:
                    continue
                baseline = float(detection["baseline"])
                change = float(current_value) - baseline
                change_pct = safe_percentage_change(float(current_value), baseline)
                key = (metric_name, None)
                severity = classify_severity(
                    float(detection["score"]), key in seen_anomalies
                )
                support = _supporting_reviews(
                    location, service, current_metric["month"], None, metric_name
                )
                alerts.append(
                    _make_alert(
                        location,
                        service,
                        None,
                        metric_name,
                        float(current_value),
                        baseline,
                        change,
                        change_pct,
                        detection,
                        severity,
                        current_metric["month"],
                        historical[-1]["month"],
                        support,
                    )
                )
                seen_anomalies.add(key)
            for aspect in aspects:
                current_value = float(
                    current_metric["complaint_percentage_by_aspect"].get(aspect, 0.0)
                )
                history = [
                    float(item["complaint_percentage_by_aspect"].get(aspect, 0.0))
                    for item in historical
                ]
                detection = detect_outlier(current_value, history, threshold)
                if detection is None:
                    continue
                baseline = float(detection["baseline"])
                support = _supporting_reviews(
                    location,
                    service,
                    current_metric["month"],
                    aspect,
                    "aspect_complaints",
                )
                if not support:
                    continue
                key = ("aspect_complaint_percentage", aspect)
                severity = classify_severity(
                    float(detection["score"]), key in seen_anomalies
                )
                alerts.append(
                    _make_alert(
                        location,
                        service,
                        aspect,
                        "aspect_complaint_percentage",
                        current_value,
                        baseline,
                        current_value - baseline,
                        safe_percentage_change(current_value, baseline),
                        detection,
                        severity,
                        current_metric["month"],
                        historical[-1]["month"],
                        support,
                    )
                )
                seen_anomalies.add(key)
    return alerts


def _make_alert(
    location: str,
    service: str,
    aspect: str | None,
    metric_name: str,
    current: float,
    baseline: float,
    change: float,
    change_pct: float | None,
    detection: dict[str, Any],
    severity: str,
    month: str,
    comparison: str,
    support: list[dict[str, str]],
) -> dict[str, Any]:
    now = datetime.now(UTC).isoformat()
    return {
        "alert_id": _alert_key(location, service, month, metric_name, aspect),
        "location": location,
        "service_type": None if service == "All services" else service,
        "aspect": aspect,
        "metric_name": metric_name,
        "current_value": round(current, 3),
        "baseline_value": round(baseline, 3),
        "absolute_change": round(change, 3),
        "percentage_change": change_pct,
        "detection_method": detection["method"],
        "severity": severity,
        "evidence_score": round(float(detection["score"]), 3),
        "current_month": month,
        "comparison_period": comparison,
        "explanation": _severity_explanation(
            metric_name, aspect, current, baseline, change_pct, detection, severity
        ),
        "supporting_review_count": len(support),
        "supporting_reviews": support,
        "status": "Open",
        "created_at": now,
        "updated_at": now,
    }


def refresh_anomaly_data() -> dict[str, Any]:
    """Refresh deterministic monthly metrics and insert new immutable alert snapshots."""
    review_records = rows("SELECT * FROM reviews ORDER BY review_date")
    metrics = aggregate_monthly(review_records)
    now = datetime.now(UTC).isoformat()
    with connect() as db:
        for metric in metrics:
            key = hashlib.sha256(
                f"{metric['location']}|{metric['service_type']}|{metric['month']}".encode()
            ).hexdigest()[:24]
            db.execute(
                """INSERT INTO monthly_metrics(metric_key,location,service_type,metric_month,total_review_count,metrics_json,updated_at)
              VALUES(?,?,?,?,?,?,?) ON CONFLICT(metric_key) DO UPDATE SET total_review_count=excluded.total_review_count,metrics_json=excluded.metrics_json,updated_at=excluded.updated_at""",
                (
                    key,
                    metric["location"],
                    metric["service_type"],
                    metric["month"],
                    metric["total_review_count"],
                    json.dumps(metric),
                    now,
                ),
            )
    alerts = calculate_anomalies(metrics, review_records)
    with connect() as db:
        for alert in alerts:
            values = dict(alert)
            values["supporting_review_ids"] = json.dumps(
                [item["review_id"] for item in alert["supporting_reviews"]]
            )
            values["supporting_excerpts"] = json.dumps(alert["supporting_reviews"])
            db.execute(
                """INSERT OR IGNORE INTO anomaly_alerts(
              alert_id,location,service_type,aspect,metric_name,current_value,baseline_value,absolute_change,
              percentage_change,detection_method,severity,evidence_score,current_month,comparison_period,explanation,
              supporting_review_count,supporting_review_ids,supporting_excerpts,status,created_at,updated_at)
              VALUES(:alert_id,:location,:service_type,:aspect,:metric_name,:current_value,:baseline_value,:absolute_change,
              :percentage_change,:detection_method,:severity,:evidence_score,:current_month,:comparison_period,:explanation,
              :supporting_review_count,:supporting_review_ids,:supporting_excerpts,:status,:created_at,:updated_at)""",
                values,
            )
    stored_alerts = rows(
        "SELECT * FROM anomaly_alerts ORDER BY current_month DESC, CASE severity WHEN 'High' THEN 0 WHEN 'Medium' THEN 1 ELSE 2 END"
    )
    for alert in stored_alerts:
        alert["supporting_reviews"] = json.loads(
            alert.pop("supporting_excerpts") or "[]"
        )
        alert.pop("supporting_review_ids", None)
    logger.info(
        "Refreshed %d monthly metric slices and %d anomaly alerts",
        len(metrics),
        len(stored_alerts),
    )
    return {"monthly_metrics": metrics, "alerts": stored_alerts}


def filter_alerts(
    alerts: list[dict[str, Any]],
    location: str | None = None,
    service_type: str | None = None,
    aspect: str | None = None,
    severity: str | None = None,
    status: str | None = None,
    start_date: date | None = None,
    end_date: date | None = None,
) -> list[dict[str, Any]]:
    """Apply exact location/service/aspect/severity/status and inclusive month filters."""
    output = []
    for alert in alerts:
        if location and alert["location"].casefold() != location.casefold():
            continue
        if service_type and alert["service_type"] != service_type:
            continue
        if aspect and alert["aspect"] != aspect:
            continue
        if severity and alert["severity"] != severity:
            continue
        if status and alert["status"] != status:
            continue
        month_start = date.fromisoformat(alert["current_month"] + "-01")
        if start_date and month_start < date(start_date.year, start_date.month, 1):
            continue
        if end_date and month_start > date(end_date.year, end_date.month, 1):
            continue
        output.append(alert)
    return output
