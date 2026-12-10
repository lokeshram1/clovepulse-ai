"""Environment based application settings."""

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    """Runtime configuration; environment variables override defaults."""

    app_name: str = "ClovePulse AI"
    database_path: str = str(ROOT / "data" / "clovepulse.sqlite3")
    cors_origins: str = "http://localhost:3000,http://127.0.0.1:3000"
    model_dir: str = str(ROOT / "artifacts")
    report_dir: str = str(ROOT / "artifacts" / "reports")
    seed_synthetic_demo_data: bool = False
    prediction_confidence_threshold: float = Field(default=0.70, ge=0.0, le=1.0)
    review_api_key: str = "clovepulse-local-review"
    anomaly_z_score_threshold: float = Field(default=2.0, gt=0.0, le=10.0)
    anomaly_minimum_reviews: int = Field(default=5, ge=1, le=1000)
    rag_top_k: int = Field(default=5, ge=1, le=20)
    rag_llm_api_key: str | None = None
    rag_llm_base_url: str | None = None
    rag_llm_model: str | None = None
    min_sentiment_f1: float = Field(default=0.60, ge=0.0, le=1.0)
    min_rag_precision_at_5: float = Field(default=0.50, ge=0.0, le=1.0)
    max_unsupported_claim_rate: float = Field(default=0.20, ge=0.0, le=1.0)
    min_safety_accuracy: float = Field(default=0.95, ge=0.0, le=1.0)
    max_p95_latency_ms: float = Field(default=10000.0, gt=0.0)
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    @property
    def allowed_origins(self) -> list[str]:
        return [
            origin.strip() for origin in self.cors_origins.split(",") if origin.strip()
        ]


@lru_cache
def get_settings() -> Settings:
    return Settings()
