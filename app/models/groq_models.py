import time
import logging
from typing import Optional, Dict, Any
from langchain_groq import ChatGroq
from langchain_core.messages import HumanMessage, SystemMessage

from app.config.settings import get_settings
from app.models.local_model import ModelOutput

logger = logging.getLogger(__name__)


class GroqModelConnector:
    """Connector for Groq cloud models using LangChain."""

    def __init__(
        self,
        model_name: str,
        api_key: Optional[str] = None,
        timeout: Optional[float] = None,
        temperature: float = 0.7,
        model_kwargs: Optional[Dict[str, Any]] = None,
    ):
        settings = get_settings()
        self.api_key = api_key or settings.GROQ_API_KEY
        self.model_name = model_name
        self.timeout = timeout or settings.GENERATION_TIMEOUT_SECONDS
        self.provider = "groq"
        self.model_kwargs = model_kwargs or {}

        if not self.api_key:
            logger.warning("GroqModelConnector initialized without GROQ_API_KEY")

        self._llm = ChatGroq(
            model_name=self.model_name,
            groq_api_key=self.api_key,
            timeout=self.timeout,
            temperature=temperature,
            model_kwargs=self.model_kwargs,
        )

    @classmethod
    def get_medium_model(cls) -> "GroqModelConnector":
        settings = get_settings()
        return cls(model_name=settings.MEDIUM_MODEL)

    @classmethod
    def get_high_model(cls) -> "GroqModelConnector":
        settings = get_settings()
        return cls(model_name=settings.HIGH_MODEL)

    @classmethod
    def check_configuration(cls) -> Dict[str, Any]:
        """Check if Groq credentials and models are properly configured."""
        settings = get_settings()
        has_key = bool(settings.GROQ_API_KEY and len(settings.GROQ_API_KEY) > 10)
        return {
            "configured": has_key,
            "classifier_model": settings.CLASSIFIER_MODEL,
            "medium_model": settings.MEDIUM_MODEL,
            "high_model": settings.HIGH_MODEL,
            "error": None if has_key else "GROQ_API_KEY is not set or empty",
        }

    def generate(self, prompt: str, system_prompt: Optional[str] = None) -> ModelOutput:
        """Generate response using the Groq model."""
        if not self.api_key:
            raise ValueError("GROQ_API_KEY is missing. Please configure it in .env.")

        start_time = time.perf_counter()
        messages = []
        if system_prompt:
            messages.append(SystemMessage(content=system_prompt))
        messages.append(HumanMessage(content=prompt))

        try:
            ai_message = self._llm.invoke(messages)
            elapsed = time.perf_counter() - start_time

            # Extract token metadata
            input_tokens = None
            output_tokens = None
            total_tokens = None

            usage = getattr(ai_message, "usage_metadata", None)
            if usage and isinstance(usage, dict):
                input_tokens = usage.get("input_tokens")
                output_tokens = usage.get("output_tokens")
                total_tokens = usage.get("total_tokens")

            resp_meta = getattr(ai_message, "response_metadata", {}) or {}
            token_usage = resp_meta.get("token_usage", {})
            if input_tokens is None and token_usage:
                input_tokens = token_usage.get("prompt_tokens")
            if output_tokens is None and token_usage:
                output_tokens = token_usage.get("completion_tokens")
            if total_tokens is None and token_usage:
                total_tokens = token_usage.get("total_tokens")

            return ModelOutput(
                content=str(ai_message.content),
                model_name=self.model_name,
                provider=self.provider,
                latency_seconds=round(elapsed, 4),
                input_tokens=input_tokens,
                output_tokens=output_tokens,
                total_tokens=total_tokens,
                raw_metadata=resp_meta,
            )

        except Exception as e:
            elapsed = time.perf_counter() - start_time
            logger.error(f"Groq generation failed on {self.model_name} after {elapsed:.2f}s: {e}")
            raise RuntimeError(f"Groq API error on model {self.model_name}: {e}") from e

