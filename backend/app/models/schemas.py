"""Typed API contracts."""

from datetime import date
from typing import Literal

from pydantic import BaseModel, Field


class Review(BaseModel):
    review_id: str
    location: str
    review_date: date
    rating: int = Field(ge=1, le=5)
    service_type: str
    review_text: str
    sentiment: Literal["Positive", "Neutral", "Negative"] | None = None
    sentiment_confidence: float | None = None
    aspects: list[str] = Field(default_factory=list)


class HealthResponse(BaseModel):
    status: str


class ErrorResponse(BaseModel):
    error: dict[str, str]


class PredictRequest(BaseModel):
    text: str = Field(min_length=1)
    rating: int | None = Field(default=None, ge=1, le=5)


class Prediction(BaseModel):
    prediction_id: str | None = None
    review_id: str | None = None
    sentiment: str
    sentiment_confidence: float | None = None
    detected_aspects: list[str] = Field(default_factory=list)
    aspect_confidence: dict[str, float] = Field(default_factory=dict)
    model_name: str
    model_version: str
    prediction_status: Literal["accepted", "needs_review", "reviewed"] = "accepted"
    created_at: str | None = None
    reviewed_at: str | None = None
    reviewed_by: str | None = None
    review_text: str | None = None
    location: str | None = None
    rating: int | None = None
    review_date: date | None = None
    original_sentiment: str | None = None
    original_detected_aspects: list[str] = Field(default_factory=list)


class PredictionUpdate(BaseModel):
    sentiment: Literal["Positive", "Neutral", "Negative"]
    detected_aspects: list[str]
    reviewed_by: str = Field(min_length=1, max_length=100)


class PredictionList(BaseModel):
    items: list[Prediction]
    total: int


class LocationMetric(BaseModel):
    location: str
    service_type: str
    month: str
    total_review_count: int
    average_rating: float | None
    positive_percentage: float | None
    neutral_percentage: float | None
    negative_percentage: float | None
    negative_review_count: int
    complaints_by_aspect: dict[str, int]
    complaint_percentage_by_aspect: dict[str, float]
    month_over_month_rating_change: float | None
    month_over_month_rating_percentage_change: float | None
    month_over_month_negative_change_percentage_points: float | None
    month_over_month_negative_percentage_change: float | None
    data_status: Literal["sufficient", "insufficient_data"]


class AspectMetric(BaseModel):
    location: str
    service_type: str
    month: str
    aspect: str
    complaint_count: int
    complaint_percentage: float
    data_status: Literal["sufficient", "insufficient_data"]


class SupportingReview(BaseModel):
    review_id: str
    excerpt: str


class AnomalyAlert(BaseModel):
    alert_id: str
    location: str
    service_type: str | None = None
    aspect: str | None = None
    metric_name: str
    current_value: float
    baseline_value: float
    absolute_change: float
    percentage_change: float | None
    detection_method: str
    severity: Literal["Low", "Medium", "High"]
    evidence_score: float
    current_month: str
    comparison_period: str
    explanation: str
    supporting_review_count: int
    supporting_reviews: list[SupportingReview] = Field(default_factory=list)
    status: Literal["Open", "Acknowledged", "Resolved", "Dismissed"]
    created_at: str
    updated_at: str


class AnomalySummary(BaseModel):
    open_alerts: int
    high_severity_alerts: int
    affected_locations: int
    new_alerts_this_month: int
    insufficient_location_months: int
    data_status: Literal["sufficient", "insufficient_data"]
    alerts: list[AnomalyAlert] = Field(default_factory=list)
    monthly_metrics: list[LocationMetric] = Field(default_factory=list)


class AnomalyList(BaseModel):
    items: list[AnomalyAlert]
    total: int
    data_status: Literal["sufficient", "insufficient_data"]
    insufficient_months: int


class AnomalyTrends(BaseModel):
    monthly_metrics: list[LocationMetric]
    aspect_metrics: list[AspectMetric]
    data_status: Literal["sufficient", "insufficient_data"]


class AnomalyStatusUpdate(BaseModel):
    status: Literal["Acknowledged", "Resolved", "Dismissed"]


class ModelInfo(BaseModel):
    model_name: str
    model_version: str
    training_timestamp: str
    training_dataset_size: int
    evaluation_metrics: dict
    active: bool = True


class ModelComparison(BaseModel):
    models: list[dict]
    better_model: str | None = None
    active_model: str | None = None
