from functools import lru_cache
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application configuration loaded from environment variables and .env file."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # API Keys & Endpoints
    GROQ_API_KEY: str = ""
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    DATABASE_URL: str = "postgresql://postgres:@localhost:5432/postgres"

    # Model IDs
    LOCAL_MODEL: str = "llama3.2:1b"
    CLASSIFIER_MODEL: str = "openai/gpt-oss-20b"
    MEDIUM_MODEL: str = "openai/gpt-oss-20b"
    HIGH_MODEL: str = "openai/gpt-oss-120b"
    SUMMARIZER_MODEL: str = "openai/gpt-oss-120b"

    # Memory Optimization Settings
    MEMORY_THRESHOLD_MESSAGES: int = 6  # Trigger summarization when messages exceed this count
    MEMORY_WINDOW_SIZE: int = 4         # Number of recent messages to keep verbatim

    # JWT & Authentication
    JWT_SECRET_KEY: str = "adaptive-llm-routing-super-secret-key-change-in-production-2026"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440  # 24 hours

    # Timeouts (in seconds)
    CLASSIFIER_TIMEOUT_SECONDS: float = 20.0
    GENERATION_TIMEOUT_SECONDS: float = 60.0
    SUMMARIZER_TIMEOUT_SECONDS: float = 40.0

    # Pricing per 1,000,000 tokens (USD)
    # openai/gpt-oss-20b pricing
    GROQ_20B_INPUT_PER_M: float = 0.05
    GROQ_20B_OUTPUT_PER_M: float = 0.20

    # openai/gpt-oss-120b pricing
    GROQ_120B_INPUT_PER_M: float = 0.59
    GROQ_120B_OUTPUT_PER_M: float = 0.79

    # Local Ollama pricing (API cost is 0.00; hardware & electricity note documented)
    LOCAL_INPUT_PER_M: float = 0.00
    LOCAL_OUTPUT_PER_M: float = 0.00

    # Application Info
    APP_NAME: str = "Adaptive LLM Routing & Cost Optimization"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False
    CORS_ORIGINS: List[str] = ["*"]


@lru_cache()
def get_settings() -> Settings:
    """Return cached application settings singleton."""
    return Settings()

