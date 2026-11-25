import pytest
from unittest.mock import MagicMock
from app.routing.router import AdaptiveRouter
from app.models.local_model import LocalOllamaConnector, ModelOutput
from app.models.groq_models import GroqModelConnector
from app.schemas.request_response import (
    ClassificationResult,
    ComplexityLevel,
    ModelTier,
)


@pytest.fixture
def mock_connectors():
    local = MagicMock(spec=LocalOllamaConnector)
    local.model_name = "llama3.2:1b"
    local.provider = "ollama"

    groq_med = MagicMock(spec=GroqModelConnector)
    groq_med.model_name = "openai/gpt-oss-20b"
    groq_med.provider = "groq"

    groq_high = MagicMock(spec=GroqModelConnector)
    groq_high.model_name = "openai/gpt-oss-120b"
    groq_high.provider = "groq"

    return local, groq_med, groq_high


def test_route_low_to_ollama(mock_connectors):
    local, groq_med, groq_high = mock_connectors
    local.generate.return_value = ModelOutput(
        content="A variable is a symbolic name.",
        model_name="llama3.2:1b",
        provider="ollama",
        latency_seconds=0.45,
        input_tokens=25,
        output_tokens=30,
        total_tokens=55,
    )

    router = AdaptiveRouter(
        local_connector=local,
        groq_medium_connector=groq_med,
        groq_high_connector=groq_high,
    )

    classification = ClassificationResult(
        complexity=ComplexityLevel.LOW,
        reasoning_requirements=["Basic definition"],
        recommended_tier=ModelTier.LOW,
        recommended_model="llama3.2:1b",
        confidence=0.95,
        explanation="Simple question.",
    )

    result = router.route_and_generate("What is a Python variable?", classification)

    assert result.routing_info.selected_model == "llama3.2:1b"
    assert result.routing_info.actual_model_used == "llama3.2:1b"
    assert result.routing_info.provider == "ollama"
    assert result.routing_info.fallback_occurred is False
    assert result.model_output.content == "A variable is a symbolic name."
    local.generate.assert_called_once()
    groq_med.generate.assert_not_called()
    groq_high.generate.assert_not_called()


def test_route_medium_to_groq_20b(mock_connectors):
    local, groq_med, groq_high = mock_connectors
    groq_med.generate.return_value = ModelOutput(
        content="def find_duplicates(nums): ...",
        model_name="openai/gpt-oss-20b",
        provider="groq",
        latency_seconds=0.75,
        input_tokens=50,
        output_tokens=100,
        total_tokens=150,
    )

    router = AdaptiveRouter(
        local_connector=local,
        groq_medium_connector=groq_med,
        groq_high_connector=groq_high,
    )

    classification = ClassificationResult(
        complexity=ComplexityLevel.MEDIUM,
        reasoning_requirements=["Array scanning", "Hash table usage"],
        recommended_tier=ModelTier.MEDIUM,
        recommended_model="openai/gpt-oss-20b",
        confidence=0.92,
        explanation="Coding question with time complexity.",
    )

    result = router.route_and_generate("Write a duplicate finder", classification)

    assert result.routing_info.selected_model == "openai/gpt-oss-20b"
    assert result.routing_info.actual_model_used == "openai/gpt-oss-20b"
    assert result.routing_info.provider == "groq"
    assert result.routing_info.fallback_occurred is False
    groq_med.generate.assert_called_once()
    local.generate.assert_not_called()
    groq_high.generate.assert_not_called()


def test_route_high_to_groq_120b(mock_connectors):
    local, groq_med, groq_high = mock_connectors
    groq_high.generate.return_value = ModelOutput(
        content="System Architecture Design: ...",
        model_name="openai/gpt-oss-120b",
        provider="groq",
        latency_seconds=1.50,
        input_tokens=150,
        output_tokens=300,
        total_tokens=450,
    )

    router = AdaptiveRouter(
        local_connector=local,
        groq_medium_connector=groq_med,
        groq_high_connector=groq_high,
    )

    classification = ClassificationResult(
        complexity=ComplexityLevel.HIGH,
        reasoning_requirements=["Distributed systems", "Consensus algorithms"],
        recommended_tier=ModelTier.HIGH,
        recommended_model="openai/gpt-oss-120b",
        confidence=0.97,
        explanation="Complex architectural design.",
    )

    result = router.route_and_generate("Design a distributed scheduler", classification)

    assert result.routing_info.selected_model == "openai/gpt-oss-120b"
    assert result.routing_info.actual_model_used == "openai/gpt-oss-120b"
    assert result.routing_info.provider == "groq"
    assert result.routing_info.fallback_occurred is False
    groq_high.generate.assert_called_once()


def test_local_model_failure_fallback_to_groq_medium(mock_connectors):
    local, groq_med, groq_high = mock_connectors
    # Local fails with connection refused
    local.generate.side_effect = ConnectionError("Ollama daemon unreachable at localhost:11434")

    # Groq medium succeeds as fallback
    groq_med.generate.return_value = ModelOutput(
        content="Fallback response from Groq 20B",
        model_name="openai/gpt-oss-20b",
        provider="groq",
        latency_seconds=0.60,
        input_tokens=25,
        output_tokens=35,
        total_tokens=60,
    )

    router = AdaptiveRouter(
        local_connector=local,
        groq_medium_connector=groq_med,
        groq_high_connector=groq_high,
        max_retries=0,
    )

    classification = ClassificationResult(
        complexity=ComplexityLevel.LOW,
        reasoning_requirements=["Basic factual"],
        recommended_tier=ModelTier.LOW,
        recommended_model="llama3.2:1b",
        confidence=0.90,
        explanation="Simple question.",
    )

    result = router.route_and_generate("What is a variable?", classification)

    assert result.routing_info.selected_model == "llama3.2:1b"
    assert result.routing_info.actual_model_used == "openai/gpt-oss-20b"
    assert result.routing_info.provider == "groq"
    assert result.routing_info.fallback_occurred is True
    assert "Ollama unavailable" in result.routing_info.fallback_reason
    assert result.model_output.content == "Fallback response from Groq 20B"


def test_high_model_failure_fallback_to_groq_medium(mock_connectors):
    local, groq_med, groq_high = mock_connectors
    groq_high.generate.side_effect = RuntimeError("Groq Rate limit exceeded on 120B")

    groq_med.generate.return_value = ModelOutput(
        content="High-tier fallback response from Groq 20B",
        model_name="openai/gpt-oss-20b",
        provider="groq",
        latency_seconds=0.70,
        input_tokens=100,
        output_tokens=200,
        total_tokens=300,
    )

    router = AdaptiveRouter(
        local_connector=local,
        groq_medium_connector=groq_med,
        groq_high_connector=groq_high,
        max_retries=0,
    )

    classification = ClassificationResult(
        complexity=ComplexityLevel.HIGH,
        reasoning_requirements=["System architecture"],
        recommended_tier=ModelTier.HIGH,
        recommended_model="openai/gpt-oss-120b",
        confidence=0.95,
        explanation="Complex request.",
    )

    result = router.route_and_generate("High complexity task", classification)

    assert result.routing_info.selected_model == "openai/gpt-oss-120b"
    assert result.routing_info.actual_model_used == "openai/gpt-oss-20b"
    assert result.routing_info.provider == "groq"
    assert result.routing_info.fallback_occurred is True
    assert "High model error" in result.routing_info.fallback_reason

