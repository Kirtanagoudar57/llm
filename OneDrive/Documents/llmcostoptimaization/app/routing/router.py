import time
import logging
from dataclasses import dataclass
from typing import Optional
from app.config.settings import get_settings
from app.schemas.request_response import (
    ClassificationResult,
    ModelTier,
    RoutingInfo,
)
from app.models.local_model import LocalOllamaConnector, ModelOutput
from app.models.groq_models import GroqModelConnector

logger = logging.getLogger(__name__)


@dataclass
class RoutedGenerationOutput:
    """Contains both the routing metadata and the actual generation output."""
    routing_info: RoutingInfo
    model_output: ModelOutput


class AdaptiveRouter:
    """Adaptive model routing engine that dynamically dispatches prompts to local or cloud models."""

    def __init__(
        self,
        local_connector: Optional[LocalOllamaConnector] = None,
        groq_medium_connector: Optional[GroqModelConnector] = None,
        groq_high_connector: Optional[GroqModelConnector] = None,
        max_retries: int = 1,
    ):
        settings = get_settings()
        self.settings = settings
        self.local_connector = local_connector or LocalOllamaConnector()
        self.groq_medium_connector = groq_medium_connector or GroqModelConnector.get_medium_model()
        self.groq_high_connector = groq_high_connector or GroqModelConnector.get_high_model()
        self.max_retries = max_retries

    def _execute_with_retry(self, connector, prompt: str) -> ModelOutput:
        """Execute generation with retry policy for transient errors."""
        last_error = None
        for attempt in range(self.max_retries + 1):
            try:
                return connector.generate(prompt=prompt)
            except Exception as e:
                last_error = e
                logger.warning(
                    f"Attempt {attempt + 1}/{self.max_retries + 1} failed for {connector.model_name}: {e}"
                )
                if attempt < self.max_retries:
                    time.sleep(1.0)
        raise last_error

    def route_and_generate(
        self,
        prompt: str,
        classification: ClassificationResult,
    ) -> RoutedGenerationOutput:
        """
        Select model according to classified tier and generate response.
        If the primary provider fails, execute safe fallback while accurately recording
        both selected_model and actual_model_used.
        """
        tier = classification.recommended_tier
        selected_model = classification.recommended_model

        # 1. Tier LOW: Local Ollama (Llama 3.2 1B)
        if tier == ModelTier.LOW:
            try:
                output = self._execute_with_retry(self.local_connector, prompt)
                routing_info = RoutingInfo(
                    selected_model=self.local_connector.model_name,
                    actual_model_used=output.model_name,
                    provider=self.local_connector.provider,
                    fallback_occurred=False,
                    fallback_reason=None,
                )
                return RoutedGenerationOutput(routing_info=routing_info, model_output=output)
            except Exception as e:
                logger.error(
                    f"Primary local model ({self.local_connector.model_name}) failed: {e}. "
                    f"Executing fallback to Groq medium model."
                )
                # Fallback to Groq Medium model
                fallback_output = self._execute_with_retry(self.groq_medium_connector, prompt)
                routing_info = RoutingInfo(
                    selected_model=self.local_connector.model_name,
                    actual_model_used=fallback_output.model_name,
                    provider=self.groq_medium_connector.provider,
                    fallback_occurred=True,
                    fallback_reason=f"Local Ollama unavailable ({e}). Routed to fallback cloud model.",
                )
                return RoutedGenerationOutput(routing_info=routing_info, model_output=fallback_output)

        # 2. Tier MEDIUM: Groq GPT-OSS 20B
        elif tier == ModelTier.MEDIUM:
            try:
                output = self._execute_with_retry(self.groq_medium_connector, prompt)
                routing_info = RoutingInfo(
                    selected_model=self.groq_medium_connector.model_name,
                    actual_model_used=output.model_name,
                    provider=self.groq_medium_connector.provider,
                    fallback_occurred=False,
                    fallback_reason=None,
                )
                return RoutedGenerationOutput(routing_info=routing_info, model_output=output)
            except Exception as e:
                logger.error(f"Medium tier model failed: {e}. Trying local fallback if available.")
                # Attempt local fallback or re-raise
                try:
                    fallback_output = self._execute_with_retry(self.local_connector, prompt)
                    routing_info = RoutingInfo(
                        selected_model=self.groq_medium_connector.model_name,
                        actual_model_used=fallback_output.model_name,
                        provider=self.local_connector.provider,
                        fallback_occurred=True,
                        fallback_reason=f"Groq medium model error ({e}). Routed to local fallback.",
                    )
                    return RoutedGenerationOutput(routing_info=routing_info, model_output=fallback_output)
                except Exception:
                    raise RuntimeError(f"Medium model generation failed: {e}") from e

        # 3. Tier HIGH: Groq GPT-OSS 120B
        elif tier == ModelTier.HIGH:
            try:
                output = self._execute_with_retry(self.groq_high_connector, prompt)
                routing_info = RoutingInfo(
                    selected_model=self.groq_high_connector.model_name,
                    actual_model_used=output.model_name,
                    provider=self.groq_high_connector.provider,
                    fallback_occurred=False,
                    fallback_reason=None,
                )
                return RoutedGenerationOutput(routing_info=routing_info, model_output=output)
            except Exception as e:
                logger.error(
                    f"High tier model ({self.groq_high_connector.model_name}) failed: {e}. "
                    f"Executing fallback to medium tier model."
                )
                fallback_output = self._execute_with_retry(self.groq_medium_connector, prompt)
                routing_info = RoutingInfo(
                    selected_model=self.groq_high_connector.model_name,
                    actual_model_used=fallback_output.model_name,
                    provider=self.groq_medium_connector.provider,
                    fallback_occurred=True,
                    fallback_reason=f"High model error ({e}). Routed to medium cloud model.",
                )
                return RoutedGenerationOutput(routing_info=routing_info, model_output=fallback_output)

        else:
            raise ValueError(f"Unknown tier: {tier}")
