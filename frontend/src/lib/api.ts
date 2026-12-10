export type Review = {
  review_id: string;
  location: string;
  review_date: string;
  rating: number;
  service_type: string;
  review_text: string;
  sentiment: string | null;
  sentiment_confidence: number | null;
  aspects: string[];
};
export type Dashboard = {
  total_reviews: number;
  average_rating: number | null;
  positive_percent?: number;
  negative_percent?: number | null;
  open_anomalies: number;
  latest_report: {
    report_month: string;
    report_status: string;
    generated_at: string;
  } | null;
  latest_evaluation: {
    evaluation_status: "Passed" | "Failed" | "Completed with warnings";
    timestamp: string;
    evaluation_run_id: string;
  } | null;
  recent_activity: Array<{
    id: number;
    created_at: string;
    accepted_count: number;
    rejected_count: number;
    duplicate_count: number;
    pii_redaction_count: number;
  }>;
  top_complaint_category?: string | null;
  sentiment_distribution: Record<string, number>;
  aspect_frequency: Record<string, number>;
  sentiment_by_location: Array<{
    name: string;
    Positive?: number;
    Neutral?: number;
    Negative?: number;
  }>;
  sentiment_by_service: Array<{
    name: string;
    Positive?: number;
    Neutral?: number;
    Negative?: number;
  }>;
  recent_reviews: Review[];
};
export type PredictionStatus = "accepted" | "needs_review" | "reviewed";
export type Prediction = {
  prediction_id: string;
  review_id: string;
  sentiment: "Positive" | "Neutral" | "Negative";
  sentiment_confidence: number | null;
  detected_aspects: string[];
  aspect_confidence: Record<string, number>;
  model_name: string;
  model_version: string;
  prediction_status: PredictionStatus;
  created_at: string;
  reviewed_at: string | null;
  reviewed_by: string | null;
  original_sentiment: string | null;
  original_detected_aspects: string[];
  review_text: string;
  location: string;
  rating: number;
  review_date: string;
};
export type PredictionList = { items: Prediction[]; total: number };
export type ModelMetrics = {
  available?: boolean;
  model_name?: string;
  model_version?: string;
  training_timestamp?: string;
  training_dataset_size?: number;
  accuracy?: number;
  precision?: number;
  recall?: number;
  f1?: number;
  labels?: string[];
  confusion_matrix?: number[][];
  confidence_distribution?: {
    bands: {
      low_confidence_band: number;
      medium_confidence_band: number;
      high_confidence_band: number;
    };
    low_confidence_count: number;
    low_confidence_percentage: number;
    threshold: number;
    sample_size: number;
  };
  low_confidence_percentage?: number;
  model_comparison?: Array<Record<string, string | number>>;
  better_model?: string;
  active_model?: string;
};
export type ModelInfo = {
  available?: boolean;
  model_name?: string;
  model_version?: string;
  training_timestamp?: string;
  training_dataset_size?: number;
  evaluation_metrics?: ModelMetrics;
  active?: boolean;
};
export type SupportingReview = { review_id: string; excerpt: string };
export type AnomalyAlert = {
  alert_id: string;
  location: string;
  service_type: string | null;
  aspect: string | null;
  metric_name: string;
  current_value: number;
  baseline_value: number;
  absolute_change: number;
  percentage_change: number | null;
  detection_method: string;
  severity: "Low" | "Medium" | "High";
  evidence_score: number;
  current_month: string;
  comparison_period: string;
  explanation: string;
  supporting_review_count: number;
  supporting_reviews: SupportingReview[];
  status: "Open" | "Acknowledged" | "Resolved" | "Dismissed";
  created_at: string;
  updated_at: string;
};
export type LocationMetric = {
  location: string;
  service_type: string;
  month: string;
  total_review_count: number;
  average_rating: number | null;
  positive_percentage: number | null;
  neutral_percentage: number | null;
  negative_percentage: number | null;
  negative_review_count: number;
  complaints_by_aspect: Record<string, number>;
  complaint_percentage_by_aspect: Record<string, number>;
  month_over_month_rating_change: number | null;
  month_over_month_rating_percentage_change: number | null;
  month_over_month_negative_change_percentage_points: number | null;
  month_over_month_negative_percentage_change: number | null;
  data_status: "sufficient" | "insufficient_data";
};
export type AnomalySummary = {
  open_alerts: number;
  high_severity_alerts: number;
  affected_locations: number;
  new_alerts_this_month: number;
  insufficient_location_months: number;
  data_status: "sufficient" | "insufficient_data";
  alerts: AnomalyAlert[];
  monthly_metrics: LocationMetric[];
};
export type AnomalyTrends = {
  monthly_metrics: LocationMetric[];
  aspect_metrics: Array<{
    location: string;
    service_type: string;
    month: string;
    aspect: string;
    complaint_count: number;
    complaint_percentage: number;
    data_status: "sufficient" | "insufficient_data";
  }>;
  data_status: "sufficient" | "insufficient_data";
};
export type AssistantMode =
  "local" | "llm" | "local_fallback" | "safety_refusal";
export type AssistantSource = {
  source_id: string;
  review_id: string | null;
  location: string | null;
  service_type: string | null;
  review_date: string | null;
  rating: number | null;
  sentiment: "Positive" | "Neutral" | "Negative" | null;
  aspect: string | null;
  review_text: string;
  similarity_score: number;
  source_type: "review" | "anomaly" | "monthly_metric";
  source_reference: string;
};
export type AssistantFilters = {
  location?: string | null;
  service_type?: string | null;
  aspect?: string | null;
  sentiment?: string | null;
  rating?: number | null;
  start_date?: string | null;
  end_date?: string | null;
  top_k: number;
  anomaly_severity?: string | null;
  ambiguities?: string[];
};
export type AssistantResponse = {
  question: string;
  answer: string;
  answer_mode: AssistantMode;
  confidence: "high" | "medium" | "low" | "none";
  evidence_count: number;
  limitations: string[];
  sources: AssistantSource[];
  filters_used: AssistantFilters;
  generated_at: string;
  safety_flag: boolean;
};
export type AssistantRequest = {
  question: string;
  location?: string;
  service_type?: string;
  aspect?: string;
  sentiment?: "Positive" | "Neutral" | "Negative";
  rating?: number;
  anomaly_severity?: "Low" | "Medium" | "High";
  start_date?: string;
  end_date?: string;
  top_k?: number;
  mode?: "local" | "llm";
};
export type RagEvaluation = {
  available?: boolean;
  evaluation_dataset_size?: number;
  retrieval_precision_at_k?: number;
  retrieval_recall_at_k?: number;
  evidence_coverage?: number;
  unsupported_answer_rate?: number;
  safety_refusal_accuracy?: number;
  no_evidence_handling_accuracy?: number;
  average_response_latency_ms?: number;
  note?: string;
};
export type ReportKPI = {
  total_reviews: number;
  previous_total_reviews: number;
  review_volume_change: number;
  review_volume_change_percentage: number | null;
  average_rating: number | null;
  previous_average_rating: number | null;
  rating_change: number | null;
  positive_sentiment_percentage: number | null;
  previous_positive_sentiment_percentage: number | null;
  positive_change_percentage_points: number | null;
  neutral_sentiment_percentage: number | null;
  previous_neutral_sentiment_percentage: number | null;
  neutral_change_percentage_points: number | null;
  negative_sentiment_percentage: number | null;
  previous_negative_sentiment_percentage: number | null;
  negative_change_percentage_points: number | null;
  open_anomalies: number;
  high_severity_anomalies: number;
};
export type MonthlyReport = {
  report_id: string;
  report_month: string;
  comparison_month: string;
  generated_at: string;
  generation_mode: "local" | "llm" | "local_fallback";
  dataset_type: "synthetic";
  evidence_count: number;
  report_status: "Generated" | "Incomplete" | "Insufficient data" | "Failed";
  executive_summary: string;
  kpis: ReportKPI;
  limitations: string[];
  period: {
    report_month: string;
    comparison_month: string;
    start_date: string;
    end_date: string;
  };
  location_filter: string | null;
  service_filter: string | null;
  locations: Array<{
    location: string;
    review_count: number;
    average_rating: number | null;
    positive_sentiment_percentage: number | null;
    neutral_sentiment_percentage: number | null;
    negative_sentiment_percentage: number | null;
    top_negative_aspect: string | null;
    top_positive_aspect: string | null;
    rating_change: number | null;
    review_volume_change: number;
    alert_count: number;
  }>;
  services: Array<{
    service_type: string;
    review_count: number;
    average_rating: number | null;
    positive_sentiment_percentage: number | null;
    neutral_sentiment_percentage: number | null;
    negative_sentiment_percentage: number | null;
    most_frequent_aspects: string[];
    rating_change: number | null;
    review_volume_change: number;
  }>;
  top_positive_themes: Array<{
    aspect: string;
    review_count: number;
    sentiment: string;
    supporting_review_ids: string[];
  }>;
  top_negative_themes: Array<{
    aspect: string;
    review_count: number;
    sentiment: string;
    supporting_review_ids: string[];
  }>;
  anomalies: Array<{
    alert_id: string;
    location: string;
    service_type: string | null;
    aspect: string | null;
    metric_name: string;
    severity: "Low" | "Medium" | "High";
    current_value: number;
    baseline_value: number;
    absolute_change: number;
    detection_method: string;
    supporting_reviews: SupportingReview[];
    status: "Open" | "Acknowledged" | "Resolved" | "Dismissed";
  }>;
  recommended_follow_up_actions: string[];
  evidence: Array<{
    source_type: "review" | "anomaly";
    review_id: string | null;
    alert_id: string | null;
    location: string;
    review_date: string | null;
    aspect: string | null;
    sentiment: string | null;
    rating: number | null;
    excerpt: string;
  }>;
  data_quality_warnings: string[];
  chart_data: Record<string, Array<Record<string, string | number | null>>>;
};
export type MonthlyReportRequest = {
  report_month: string;
  location?: string;
  service_type?: string;
  generation_mode: "local" | "llm";
  include_evidence: boolean;
  evidence_limit: number;
};
export type EvaluationMetricGroup = {
  evaluation_run_id?: string;
  timestamp?: string;
  dataset_name?: string;
  dataset_version?: string;
  dataset_type?: "synthetic_regression";
  model_name?: string;
  model_version?: string;
  number_of_examples?: number;
  evaluation_status?: "Passed" | "Failed" | "Completed with warnings";
  overall_score_summary?: Record<string, number>;
  sentiment?: Record<string, unknown>;
  aspects?: Record<string, unknown>;
  metrics?: Record<string, number>;
  operations?: Record<string, Record<string, number>>;
  limitations?: string[];
  [key: string]: unknown;
};
export type EvaluationSummary = {
  evaluation_run_id: string;
  timestamp: string;
  dataset_name: string;
  dataset_type: "synthetic_regression";
  model_name: string;
  model_version: string;
  number_of_examples: number;
  evaluation_status: "Passed" | "Failed" | "Completed with warnings";
  overall_score_summary: Record<string, number>;
  dataset_versions: Record<string, string>;
  model_versions: Record<string, string>;
  metric_groups: Record<string, EvaluationMetricGroup>;
  passed_checks: string[];
  warning_checks: string[];
  failed_checks: string[];
  limitations: string[];
};
export type EvaluationHistory = { items: EvaluationSummary[]; total: number };
export const getEvaluationLatest = () =>
  request<EvaluationSummary>("/api/v1/evaluation/latest");
export const getEvaluationHistory = () =>
  request<EvaluationHistory>("/api/v1/evaluation/history");
export const runEvaluation = (groups?: string[]) =>
  request<EvaluationSummary>("/api/v1/evaluation/run", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(groups?.length ? { groups } : {}),
  });
export const getEvaluationGroup = <T>(group: string) =>
  request<T>(`/api/v1/evaluation/${encodeURIComponent(group)}`);
export const queryAssistant = (body: AssistantRequest) =>
  request<AssistantResponse>("/api/v1/assistant/query", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
export const retrieveAssistant = (body: AssistantRequest) =>
  request<{
    question: string;
    sources: AssistantSource[];
    filters_used: AssistantFilters;
    generated_at: string;
  }>("/api/v1/assistant/retrieve", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
export const getAssistantSource = (id: string) =>
  request<Record<string, unknown>>(
    `/api/v1/assistant/sources/${encodeURIComponent(id)}`,
  );
export const getAssistantHealth = () =>
  request<{
    status: string;
    retrieval: string;
    answer_mode: string;
    review_count: number;
    optional_llm_configured: boolean;
  }>("/api/v1/assistant/health");
export const getRagEvaluation = () =>
  request<RagEvaluation>("/api/v1/assistant/metrics");
export const getReportMonths = () =>
  request<{ items: string[] }>("/api/v1/reports/months");
export const generateMonthlyReport = (body: MonthlyReportRequest) =>
  request<MonthlyReport>("/api/v1/reports/monthly", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
export const getMonthlyReport = (month: string, query = "") =>
  request<MonthlyReport>(
    `/api/v1/reports/monthly/${encodeURIComponent(month)}${query ? `?${query}` : ""}`,
  );
export const getMonthlyReportEvidence = (month: string, query = "") =>
  request<{ items: MonthlyReport["evidence"]; total: number }>(
    `/api/v1/reports/monthly/${encodeURIComponent(month)}/evidence${query ? `?${query}` : ""}`,
  );
export const reportDownloadUrl = (
  month: string,
  format: "json" | "html",
  query = "",
) =>
  `${API}/api/v1/reports/monthly/${encodeURIComponent(month)}/download/${format}${query ? `?${query}` : ""}`;
const API = process.env.NEXT_PUBLIC_API_URL ?? "http://127.0.0.1:8000";
async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API}${path}`, { ...init, cache: "no-store" });
  if (!response.ok) {
    const body = await response.json().catch(() => ({}));
    throw new Error(
      body.detail?.message ??
        body.error?.message ??
        `Request failed (${response.status})`,
    );
  }
  return response.json() as Promise<T>;
}
export const getDashboard = () => request<Dashboard>("/api/v1/dashboard");
export const getLocations = () =>
  request<{ items: string[] }>("/api/v1/locations");
export const getServices = () =>
  request<{ items: string[] }>("/api/v1/services");
export const getReviews = (query = "") =>
  request<{ items: Review[]; total: number }>(
    `/api/v1/reviews${query ? `?${query}` : ""}`,
  );
export const uploadReviews = (file: File) => {
  const data = new FormData();
  data.append("file", file);
  return request<Record<string, number | string>>("/api/v1/reviews/upload", {
    method: "POST",
    body: data,
  });
};
export const getMetrics = () => request<ModelMetrics>("/api/v1/nlp/metrics");
export const getModelInfo = () => request<ModelInfo>("/api/v1/nlp/model-info");
export const retrainModel = () =>
  request<ModelMetrics>("/api/v1/nlp/retrain", { method: "POST" });
export const getPredictions = (query = "", queue = false) =>
  request<PredictionList>(
    `/api/v1/nlp/${queue ? "review-queue" : "predictions"}${query ? `?${query}` : ""}`,
  );
export const updatePrediction = (
  predictionId: string,
  token: string,
  reviewedBy: string,
  sentiment: Prediction["sentiment"],
  detectedAspects: string[],
) =>
  request<Prediction>(`/api/v1/nlp/predictions/${predictionId}`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json", "X-Review-Token": token },
    body: JSON.stringify({
      sentiment,
      detected_aspects: detectedAspects,
      reviewed_by: reviewedBy,
    }),
  });
export const getAnomalySummary = (query = "") =>
  request<AnomalySummary>(
    `/api/v1/anomalies/summary${query ? `?${query}` : ""}`,
  );
export const getAnomalyTrends = (query = "") =>
  request<AnomalyTrends>(`/api/v1/anomalies/trends${query ? `?${query}` : ""}`);
export const updateAnomalyStatus = (
  alertId: string,
  status: "Acknowledged" | "Resolved" | "Dismissed",
) =>
  request<AnomalyAlert>(`/api/v1/anomalies/${alertId}`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ status }),
  });
