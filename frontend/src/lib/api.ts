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
  average_rating: number;
  positive_percent?: number;
  negative_percent?: number;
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
