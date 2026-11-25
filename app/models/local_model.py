import time
import logging
from dataclasses import dataclass, field
from typing import Optional, Dict, Any
import httpx
from langchain_ollama import ChatOllama
from langchain_core.messages import HumanMessage, SystemMessage

from app.config.settings import get_settings

logger = logging.getLogger(__name__)


@dataclass
class ModelOutput:
    """Standardized output container for any model connector."""
    content: str
    model_name: str
    provider: str
    latency_seconds: float
    input_tokens: Optional[int] = None
    output_tokens: Optional[int] = None
    total_tokens: Optional[int] = None
    raw_metadata: Dict[str, Any] = field(default_factory=dict)


class LocalOllamaConnector:
    """Independent connector for local Ollama models using LangChain."""

    def __init__(
        self,
        base_url: Optional[str] = None,
        model_name: Optional[str] = None,
        timeout: Optional[float] = None,
    ):
        settings = get_settings()
        self.base_url = (base_url or settings.OLLAMA_BASE_URL).rstrip("/")
        self.model_name = model_name or settings.LOCAL_MODEL
        self.timeout = timeout or settings.GENERATION_TIMEOUT_SECONDS
        self.provider = "ollama"

        self._llm = ChatOllama(
            base_url=self.base_url,
            model=self.model_name,
            timeout=self.timeout,
            temperature=0.7,
        )

    def is_available(self) -> Dict[str, Any]:
        """Check Ollama service status and verify if configured model exists."""
        try:
            with httpx.Client(timeout=3.0) as client:
                res = client.get(f"{self.base_url}/api/tags")
                if res.status_code == 200:
                    data = res.json()
                    models = [m.get("name") for m in data.get("models", [])]
                    model_found = any(self.model_name in m for m in models)
                    return {
                        "online": True,
                        "model_present": model_found,
                        "available_models": models,
                        "error": None if model_found else f"Model '{self.model_name}' not downloaded in Ollama",
                    }
                return {
                    "online": False,
                    "model_present": False,
                    "available_models": [],
                    "error": f"Ollama returned HTTP {res.status_code}",
                }
        except Exception as e:
            logger.warning(f"Ollama connectivity check failed: {e}")
            return {
                "online": False,
                "model_present": False,
                "available_models": [],
                "error": str(e),
            }

    def generate(self, prompt: str, system_prompt: Optional[str] = None) -> ModelOutput:
        """Generate response using the local Ollama model."""
        start_time = time.perf_counter()
        messages = []
        if system_prompt:
            messages.append(SystemMessage(content=system_prompt))
        messages.append(HumanMessage(content=prompt))

        try:
            ai_message = self._llm.invoke(messages)
            elapsed = time.perf_counter() - start_time

            # Extract token metadata from usage_metadata or response_metadata
            input_tokens = None
            output_tokens = None
            total_tokens = None

            usage = getattr(ai_message, "usage_metadata", None)
            if usage and isinstance(usage, dict):
                input_tokens = usage.get("input_tokens")
                output_tokens = usage.get("output_tokens")
                total_tokens = usage.get("total_tokens")

            resp_meta = getattr(ai_message, "response_metadata", {}) or {}
            if input_tokens is None and "prompt_eval_count" in resp_meta:
                input_tokens = resp_meta.get("prompt_eval_count")
            if output_tokens is None and "eval_count" in resp_meta:
                output_tokens = resp_meta.get("eval_count")
            if total_tokens is None and input_tokens is not None and output_tokens is not None:
                total_tokens = input_tokens + output_tokens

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
            logger.error(f"Local Ollama generation failed after {elapsed:.2f}s: {e}")
            raise RuntimeError(f"Ollama local model ({self.model_name}) error: {e}") from e

