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
