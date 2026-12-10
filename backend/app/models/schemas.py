"""Typed API contracts."""

from datetime import date
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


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


class ReviewList(BaseModel):
    items: list[Review]
    total: int


class DashboardActivity(BaseModel):
    id: int
    created_at: str
    accepted_count: int
    rejected_count: int
    duplicate_count: int
    pii_redaction_count: int


class DashboardReportStatus(BaseModel):
    report_month: str
    report_status: str
    generated_at: str


class DashboardEvaluationStatus(BaseModel):
    evaluation_status: Literal["Passed", "Failed", "Completed with warnings"]
    timestamp: str
    evaluation_run_id: str


class DashboardResponse(BaseModel):
    total_reviews: int
    average_rating: float | None
    positive_percent: float | None = None
    negative_percent: float | None = None
    sentiment_distribution: dict[str, int] = Field(default_factory=dict)
    aspect_frequency: dict[str, int] = Field(default_factory=dict)
    top_complaint_category: str | None = None
    open_anomalies: int = 0
    latest_report: DashboardReportStatus | None = None
    latest_evaluation: DashboardEvaluationStatus | None = None
    recent_activity: list[DashboardActivity] = Field(default_factory=list)
    sentiment_by_location: list[dict[str, Any]] = Field(default_factory=list)
    sentiment_by_service: list[dict[str, Any]] = Field(default_factory=list)
    recent_reviews: list[Review] = Field(default_factory=list)


class ItemsResponse(BaseModel):
    items: list[str]


class UploadResult(BaseModel):
    message: str
    input_rows: int
    valid_rows: int
    rejected_rows: int
    duplicate_count: int
    pii_redaction_count: int
    missing_values: int
    missing_columns: list[str] = Field(default_factory=list)


class DataQualityItem(BaseModel):
    id: int
    ingestion_run_id: int
    created_at: str
    filename: str | None = None
    accepted_count: int
    rejected_count: int
    duplicate_count: int
    pii_redaction_count: int
    report: dict[str, Any]


class DataQualityList(BaseModel):
    items: list[DataQualityItem]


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


class AssistantQuery(BaseModel):
    question: str = Field(min_length=1, max_length=1200)
    location: str | None = Field(default=None, max_length=120)
    service_type: str | None = Field(default=None, max_length=120)
    aspect: str | None = Field(default=None, max_length=80)
    sentiment: Literal["Positive", "Neutral", "Negative"] | None = None
    rating: int | None = Field(default=None, ge=1, le=5)
    start_date: date | None = None
    end_date: date | None = None
    top_k: int | None = Field(default=None, ge=1, le=20)
    mode: Literal["local", "llm"] = "local"
    anomaly_severity: Literal["Low", "Medium", "High"] | None = None

    @field_validator("question", mode="before")
    @classmethod
    def strip_question(cls, value: str) -> str:
        if not isinstance(value, str) or not value.strip():
            raise ValueError("question cannot be blank")
        return value.strip()

    @model_validator(mode="after")
    def validate_date_range(self):
        if self.start_date and self.end_date and self.start_date > self.end_date:
            raise ValueError("start_date must be on or before end_date")
        return self


class RetrievalSource(BaseModel):
    source_id: str
    review_id: str | None = None
    location: str | None = None
    service_type: str | None = None
    review_date: date | None = None
    rating: int | None = None
    sentiment: Literal["Positive", "Neutral", "Negative"] | None = None
    aspect: str | None = None
    review_text: str
    similarity_score: float = Field(ge=0.0, le=1.0)
    source_type: Literal["review", "anomaly", "monthly_metric"]
    source_reference: str


class AssistantFilters(BaseModel):
    location: str | None = None
    service_type: str | None = None
    aspect: str | None = None
    sentiment: str | None = None
    rating: int | None = None
    start_date: date | None = None
    end_date: date | None = None
    top_k: int
    anomaly_severity: Literal["Low", "Medium", "High"] | None = None
    ambiguities: list[str] = Field(default_factory=list)


class AssistantRetrievalResponse(BaseModel):
    question: str
    sources: list[RetrievalSource]
    filters_used: AssistantFilters
    generated_at: str


class AssistantResponse(BaseModel):
    question: str
    answer: str
    answer_mode: Literal["local", "llm", "local_fallback", "safety_refusal"]
    confidence: Literal["high", "medium", "low", "none"]
    evidence_count: int
    limitations: list[str]
    sources: list[RetrievalSource]
    filters_used: AssistantFilters
    generated_at: str
    safety_flag: bool


class ReportRequest(BaseModel):
    report_month: str = Field(pattern=r"^\d{4}-(0[1-9]|1[0-2])$")
    location: str | None = Field(default=None, max_length=120)
    service_type: str | None = Field(default=None, max_length=120)
    generation_mode: Literal["local", "llm"] = "local"
    include_evidence: bool = True
    evidence_limit: int = Field(default=30, ge=0, le=100)


class ReportPeriod(BaseModel):
    report_month: str
    comparison_month: str
    start_date: date
    end_date: date


class ReportKPI(BaseModel):
    total_reviews: int
    previous_total_reviews: int
    review_volume_change: int
    review_volume_change_percentage: float | None
    average_rating: float | None
    previous_average_rating: float | None
    rating_change: float | None
    positive_sentiment_percentage: float | None
    previous_positive_sentiment_percentage: float | None
    positive_change_percentage_points: float | None
    neutral_sentiment_percentage: float | None
    previous_neutral_sentiment_percentage: float | None
    neutral_change_percentage_points: float | None
    negative_sentiment_percentage: float | None
    previous_negative_sentiment_percentage: float | None
    negative_change_percentage_points: float | None
    open_anomalies: int
    high_severity_anomalies: int


class ReportAnomaly(BaseModel):
    alert_id: str
    location: str
    service_type: str | None = None
    aspect: str | None = None
    metric_name: str
    severity: Literal["Low", "Medium", "High"]
    current_value: float
    baseline_value: float
    absolute_change: float
    detection_method: str
    supporting_reviews: list[SupportingReview] = Field(default_factory=list)
    status: Literal["Open", "Acknowledged", "Resolved", "Dismissed"]


class ReportTheme(BaseModel):
    aspect: str
    review_count: int
    sentiment: Literal["Positive", "Negative"]
    supporting_review_ids: list[str] = Field(default_factory=list)


class ReportEvidence(BaseModel):
    source_type: Literal["review", "anomaly"]
    review_id: str | None = None
    alert_id: str | None = None
    location: str
    review_date: date | None = None
    aspect: str | None = None
    sentiment: str | None = None
    rating: int | None = None
    excerpt: str


class ReportEvidenceList(BaseModel):
    items: list[ReportEvidence]
    total: int


class LocationReport(BaseModel):
    location: str
    review_count: int
    average_rating: float | None
    positive_sentiment_percentage: float | None
    neutral_sentiment_percentage: float | None
    negative_sentiment_percentage: float | None
    top_negative_aspect: str | None
    top_positive_aspect: str | None
    rating_change: float | None
    review_volume_change: int
    alert_count: int


class ServiceReport(BaseModel):
    service_type: str
    review_count: int
    average_rating: float | None
    positive_sentiment_percentage: float | None
    neutral_sentiment_percentage: float | None
    negative_sentiment_percentage: float | None
    most_frequent_aspects: list[str] = Field(default_factory=list)
    rating_change: float | None
    review_volume_change: int


class ReportSummary(BaseModel):
    report_id: str
    report_month: str
    comparison_month: str
    generated_at: str
    generation_mode: Literal["local", "llm", "local_fallback"]
    dataset_type: Literal["synthetic"]
    evidence_count: int
    report_status: Literal["Generated", "Incomplete", "Insufficient data", "Failed"]
    executive_summary: str
    kpis: ReportKPI
    limitations: list[str]


class ManagementReport(ReportSummary):
    period: ReportPeriod
    location_filter: str | None = None
    service_filter: str | None = None
    locations: list[LocationReport] = Field(default_factory=list)
    services: list[ServiceReport] = Field(default_factory=list)
    top_positive_themes: list[ReportTheme] = Field(default_factory=list)
    top_negative_themes: list[ReportTheme] = Field(default_factory=list)
    anomalies: list[ReportAnomaly] = Field(default_factory=list)
    recommended_follow_up_actions: list[str] = Field(default_factory=list)
    evidence: list[ReportEvidence] = Field(default_factory=list)
    data_quality_warnings: list[str] = Field(default_factory=list)
    chart_data: dict[str, list[dict[str, str | int | float | None]]] = Field(
        default_factory=dict
    )


EvaluationStatus = Literal["Passed", "Failed", "Completed with warnings"]


class EvaluationRun(BaseModel):
    evaluation_run_id: str
    timestamp: str
    dataset_name: str
    dataset_type: Literal["synthetic_regression"]
    model_name: str
    model_version: str
    number_of_examples: int = Field(ge=0)
    evaluation_status: EvaluationStatus
    overall_score_summary: dict[str, float] = Field(default_factory=dict)
    limitations: list[str] = Field(default_factory=list)


class EvaluationMetric(BaseModel):
    name: str
    value: float
    definition: str
    threshold: float | None = None
    check_status: Literal["passed", "warning", "failed"] | None = None


class ClassificationMetrics(EvaluationRun):
    sentiment: dict[str, Any]
    aspects: dict[str, Any]
    metric_definitions: dict[str, str] = Field(default_factory=dict)


class AnomalyEvaluationMetrics(EvaluationRun):
    metrics: dict[str, Any]
    detection_method_distribution: dict[str, int] = Field(default_factory=dict)
    metric_definitions: dict[str, str] = Field(default_factory=dict)


class RetrievalMetrics(EvaluationRun):
    metrics: dict[str, float]
    question_group_metrics: dict[str, dict[str, float]] = Field(default_factory=dict)
    filter_accuracy: dict[str, float] = Field(default_factory=dict)
    metric_definitions: dict[str, str] = Field(default_factory=dict)


class SafetyMetrics(EvaluationRun):
    metrics: dict[str, float]
    unsafe_response_count: int = Field(ge=0)
    category_metrics: dict[str, dict[str, float]] = Field(default_factory=dict)
    metric_definitions: dict[str, str] = Field(default_factory=dict)


class ReportMetrics(EvaluationRun):
    metrics: dict[str, float]
    metric_definitions: dict[str, str] = Field(default_factory=dict)


class LatencyMetrics(EvaluationRun):
    operations: dict[str, dict[str, float | int]]
    metric_definitions: dict[str, str] = Field(default_factory=dict)


class RagEvaluationResponse(BaseModel):
    retrieval: RetrievalMetrics
    answers: dict[str, Any]


class EvaluationSummary(EvaluationRun):
    dataset_versions: dict[str, str] = Field(default_factory=dict)
    model_versions: dict[str, str] = Field(default_factory=dict)
    metric_groups: dict[str, dict[str, Any]] = Field(default_factory=dict)
    passed_checks: list[str] = Field(default_factory=list)
    warning_checks: list[str] = Field(default_factory=list)
    failed_checks: list[str] = Field(default_factory=list)


class EvaluationHistory(BaseModel):
    items: list[EvaluationSummary]
    total: int


class EvaluationRequest(BaseModel):
    groups: (
        list[
            Literal[
                "classification", "anomalies", "rag", "reports", "safety", "performance"
            ]
        ]
        | None
    ) = None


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


class OptionalModelInfo(BaseModel):
    available: bool = True
    message: str | None = None
    model_name: str | None = None
    model_version: str | None = None
    training_timestamp: str | None = None
    training_dataset_size: int | None = None
    evaluation_metrics: dict[str, Any] = Field(default_factory=dict)
    active: bool = False


class ModelMetricsResponse(BaseModel):
    model_config = ConfigDict(extra="allow")
    available: bool = True
    message: str | None = None
    model_name: str | None = None
    model_version: str | None = None
    training_timestamp: str | None = None
    training_dataset_size: int | None = None
    accuracy: float | None = None
    precision: float | None = None
    recall: float | None = None
    f1: float | None = None
    labels: list[str] = Field(default_factory=list)
    confusion_matrix: list[list[int]] = Field(default_factory=list)
    confidence_distribution: dict[str, Any] = Field(default_factory=dict)
    classification_report: dict[str, Any] = Field(default_factory=dict)
    test_rows: int = 0
    low_confidence_predictions: int = 0
    low_confidence_percentage: float = 0.0
    confidence_threshold: float | None = None
    model_comparison: list[dict[str, Any]] = Field(default_factory=list)
    better_model: str | None = None
    active_model: str | None = None


class AssistantHealth(BaseModel):
    status: str
    retrieval: str
    answer_mode: str
    review_count: int
    optional_llm_configured: bool


class RagMetricsResponse(BaseModel):
    model_config = ConfigDict(extra="allow")
    available: bool
    message: str | None = None
    generated_at: str | None = None
    evaluation_dataset_size: int | None = None
    retrieval_k: int | None = None
    retrieval_precision_at_k: float | None = None
    retrieval_recall_at_k: float | None = None
    evidence_coverage: float | None = None
    unsupported_answer_rate: float | None = None
    safety_refusal_accuracy: float | None = None
    no_evidence_handling_accuracy: float | None = None
    average_response_latency_ms: float | None = None
    synthetic_data_only: bool = True
    note: str | None = None


class AssistantSourceDetail(BaseModel):
    model_config = ConfigDict(extra="allow")
    source_id: str
    source_type: Literal["review", "anomaly", "monthly_metric"]
    review_id: str | None = None
    alert_id: str | None = None
    location: str | None = None
    service_type: str | None = None
    review_date: str | None = None
    review_text: str | None = None
    excerpt: str | None = None
    metric_name: str | None = None
    metrics: dict[str, Any] | None = None


class AnomalyLocationData(BaseModel):
    alerts: list[AnomalyAlert]
    monthly_metrics: list[LocationMetric]


class ServiceHealth(BaseModel):
    status: str
    available_months: int | None = None
    generation_mode: str | None = None
