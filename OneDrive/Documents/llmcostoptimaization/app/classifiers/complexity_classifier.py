import re
import json
import time
import logging
from dataclasses import dataclass
from typing import Optional, Tuple
from langchain_groq import ChatGroq
from langchain_core.messages import SystemMessage, HumanMessage

from app.config.settings import get_settings
from app.schemas.request_response import (
    ClassificationResult,
    ComplexityLevel,
    ModelTier,
    TokenBreakdown,
)

logger = logging.getLogger(__name__)

CLASSIFIER_SYSTEM_PROMPT = """You are an expert AI prompt complexity analyzer and LLM routing classifier.
Your job is to rigorously analyze the incoming user prompt across these dimensions:
1. Conceptual Complexity: Is the concept basic/factual, moderately technical, or advanced/system-level?
2. Reasoning Steps: Does answering require 1-step recall, a multi-step sequence, or deep iterative/architectural reasoning?
3. Domain Depth: Basic definitions/summaries (LOW), standard coding/data analysis/math (MEDIUM), or complex distributed architecture/formal logic/advanced debugging (HIGH)?
4. Capability Requirements: Can a small 1B parameter model answer it adequately, does it need a capable 20B model, or does it demand a 120B high-capacity frontier model?

IMPORTANT: Do not classify solely based on prompt length. A short question (e.g., "Prove P vs NP" or "Debug this race condition") can be HIGH complexity, while a long piece of text to format or summarize can be LOW complexity.

Tiers:
- LOW:
  Examples: Simple definitions, basic factual questions, short summaries, straightforward explanations, basic formatting.
  Recommended Tier: LOW
  Recommended Model: {local_model}

- MEDIUM:
  Examples: Moderate programming problems, SQL queries, data analysis explanations, multi-step math/logic, intermediate technical how-to.
  Recommended Tier: MEDIUM
  Recommended Model: {medium_model}

- HIGH:
  Examples: Complex algorithm design, distributed system architecture, advanced debugging, deep formal logical reasoning, multi-step technical problem solving, research synthesis.
  Recommended Tier: HIGH
  Recommended Model: {high_model}

You MUST return ONLY a valid JSON object matching this exact schema:
{{
  "complexity": "LOW" | "MEDIUM" | "HIGH",
  "reasoning_requirements": ["list of 1 to 4 concise reasoning requirements"],
  "recommended_tier": "LOW" | "MEDIUM" | "HIGH",
  "recommended_model": "{local_model}" | "{medium_model}" | "{high_model}",
  "confidence": 0.95,
  "explanation": "Concise, 1-2 sentence rationale for this classification decision."
}}
Do NOT output any markdown tags outside the JSON. Do not expose internal chain-of-thought."""


@dataclass
class ClassificationOutput:
    """Full bundle returned by the classifier."""
    result: ClassificationResult
    latency_seconds: float
    tokens: TokenBreakdown
    raw_response: str
    is_fallback: bool = False


class ComplexityClassifier:
    """Dedicated LLM prompt complexity analyzer with structured Pydantic validation."""

    def __init__(
        self,
        model_name: Optional[str] = None,
        api_key: Optional[str] = None,
        timeout: Optional[float] = None,
    ):
        settings = get_settings()
        self.model_name = model_name or settings.CLASSIFIER_MODEL
        self.api_key = settings.GROQ_API_KEY if api_key is None else api_key
        self.timeout = timeout or settings.CLASSIFIER_TIMEOUT_SECONDS
        self.local_model = settings.LOCAL_MODEL
        self.medium_model = settings.MEDIUM_MODEL
        self.high_model = settings.HIGH_MODEL

        if self.api_key:
            self._llm = ChatGroq(
                model_name=self.model_name,
                groq_api_key=self.api_key,
                timeout=self.timeout,
                temperature=0.0,
                model_kwargs={"response_format": {"type": "json_object"}},
            )
        else:
            self._llm = None

    def _build_system_prompt(self) -> str:
        return CLASSIFIER_SYSTEM_PROMPT.format(
            local_model=self.local_model,
            medium_model=self.medium_model,
            high_model=self.high_model,
        )

    @staticmethod
    def _clean_json_text(text: str) -> str:
        """Strip markdown code fences and extraneous whitespace."""
        text = text.strip()
        fence_match = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", text)
        if fence_match:
            text = fence_match.group(1).strip()
        return text

    def _fallback_classification(self, prompt: str, reason: str, latency: float) -> ClassificationOutput:
        """Provide a safe fallback classification if classifier execution fails."""
        logger.warning(f"Using fallback classification: {reason}")
        # Default safe routing tier is MEDIUM (or conservative fallback)
        fallback_result = ClassificationResult(
            complexity=ComplexityLevel.MEDIUM,
            reasoning_requirements=["Fallback heuristic: safe medium-tier routing"],
            recommended_tier=ModelTier.MEDIUM,
            recommended_model=self.medium_model,
            confidence=0.50,
            explanation=f"Safe fallback routing triggered: {reason}",
        )
        return ClassificationOutput(
            result=fallback_result,
            latency_seconds=round(latency, 4),
            tokens=TokenBreakdown(input_tokens=0, output_tokens=0, total_tokens=0),
            raw_response="{}",
            is_fallback=True,
        )

    def classify(self, prompt: str) -> ClassificationOutput:
        """Classify prompt complexity and return validated ClassificationOutput."""
        start_time = time.perf_counter()

        if not self.api_key:
            return self._fallback_classification(
                prompt=prompt,
                reason="GROQ_API_KEY is not configured.",
                latency=0.001,
            )

        messages = [
            SystemMessage(content=self._build_system_prompt()),
            HumanMessage(content=f"Prompt to analyze:\n'''\n{prompt}\n'''"),
        ]

        try:
            ai_message = self._llm.invoke(messages)
            elapsed = time.perf_counter() - start_time
            raw_content = str(ai_message.content)

            # Extract token usage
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

            tokens = TokenBreakdown(
                input_tokens=input_tokens or 0,
                output_tokens=output_tokens or 0,
                total_tokens=total_tokens or ((input_tokens or 0) + (output_tokens or 0)),
            )

            # Clean and parse JSON
            cleaned_json = self._clean_json_text(raw_content)
            data = json.loads(cleaned_json)

            # Ensure recommended model aligns with recommended tier
            tier = data.get("recommended_tier", data.get("complexity", "MEDIUM")).upper()
            if tier not in ["LOW", "MEDIUM", "HIGH"]:
                tier = "MEDIUM"

            data["complexity"] = tier
            data["recommended_tier"] = tier

            if tier == "LOW":
                data["recommended_model"] = self.local_model
            elif tier == "MEDIUM":
                data["recommended_model"] = self.medium_model
            else:
                data["recommended_model"] = self.high_model

            validated_result = ClassificationResult.model_validate(data)

            logger.info(
                f"Classification success: complexity={validated_result.complexity.value}, "
                f"tier={validated_result.recommended_tier.value}, latency={elapsed:.3f}s"
            )

            return ClassificationOutput(
                result=validated_result,
                latency_seconds=round(elapsed, 4),
                tokens=tokens,
                raw_response=raw_content,
                is_fallback=False,
            )

        except json.JSONDecodeError as e:
            elapsed = time.perf_counter() - start_time
            logger.error(f"Classifier returned malformed JSON: {e}")
            return self._fallback_classification(
                prompt=prompt,
                reason=f"Classifier produced invalid JSON: {e}",
                latency=elapsed,
            )
        except Exception as e:
            elapsed = time.perf_counter() - start_time
            logger.error(f"Classifier invocation failed: {e}")
            return self._fallback_classification(
                prompt=prompt,
                reason=f"Classifier service error: {e}",
                latency=elapsed,
            )
