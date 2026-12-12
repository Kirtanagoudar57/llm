import pytest
from unittest.mock import patch, MagicMock
from fastapi.testclient import TestClient

from app.main import app
from app.schemas.request_response import (
    ClassificationResult,
    ComplexityLevel,
    ModelTier,
    TokenBreakdown,
)
from app.classifiers.complexity_classifier import ClassificationOutput
from app.routing.router import RoutedGenerationOutput, RoutingInfo
from app.models.local_model import ModelOutput


@pytest.fixture
def client():
    return TestClient(app)


def test_get_root(client):
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert "app_name" in data
    assert "endpoints" in data
    assert "configured_models" in data


def test_get_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert "status" in data
    assert "ollama" in data
    assert "groq" in data


def test_ui_serves_built_react_app(client):
    import re
    response = client.get("/ui")
    assert response.status_code == 200
    assert '<div id="root"></div>' in response.text
    asset_match = re.search(r'src="(/assets/[^"]+)"', response.text)
    assert asset_match is not None
    asset_res = client.get(asset_match.group(1))
    assert asset_res.status_code == 200


def test_chat_empty_prompt_returns_400(client):
    response = client.post("/api/chat", json={"prompt": "   "})
    assert response.status_code == 400
    assert "empty" in response.json()["detail"].lower()


def test_chat_full_flow_low_tier(client):
    mock_classification = ClassificationOutput(
        result=ClassificationResult(
            complexity=ComplexityLevel.LOW,
            reasoning_requirements=["Basic definition recall"],
            recommended_tier=ModelTier.LOW,
            recommended_model="llama3.2:1b",
            confidence=0.95,
            explanation="Straightforward factual question.",
        ),
        latency_seconds=0.35,
        tokens=TokenBreakdown(input_tokens=100, output_tokens=40, total_tokens=140),
        raw_response="{}",
        is_fallback=False,
    )

    mock_routed = RoutedGenerationOutput(
        routing_info=RoutingInfo(
            selected_model="llama3.2:1b",
            actual_model_used="llama3.2:1b",
            provider="ollama",
            fallback_occurred=False,
            fallback_reason=None,
        ),
        model_output=ModelOutput(
            content="A Python variable is a reserved memory location to store values.",
            model_name="llama3.2:1b",
            provider="ollama",
            latency_seconds=0.72,
            input_tokens=25,
            output_tokens=30,
            total_tokens=55,
        ),
    )

    with patch("app.api.endpoints.classifier.classify", return_value=mock_classification), \
         patch("app.api.endpoints.router_engine.route_and_generate", return_value=mock_routed):

        response = client.post("/api/chat", json={"prompt": "What is a Python variable?"})
        assert response.status_code == 200
        data = response.json()

        assert data["prompt"] == "What is a Python variable?"
        assert data["classification"]["complexity"] == "LOW"
        assert data["classification"]["recommended_tier"] == "LOW"
        assert data["routing"]["selected_model"] == "llama3.2:1b"
        assert data["routing"]["actual_model_used"] == "llama3.2:1b"
        assert data["routing"]["provider"] == "ollama"
        assert "reserved memory location" in data["result"]["response"]
        assert data["metrics"]["classification_latency"] == 0.35
        assert data["metrics"]["generation_latency"] == 0.72
        assert data["metrics"]["cost_analysis"]["savings_amount"] > 0
        assert data["status"] == "success"

        # Verify no sensitive API keys are leaked anywhere in JSON
        raw_text = response.text
        assert "gsk_" not in raw_text


def test_chat_full_flow_high_tier(client):
    mock_classification = ClassificationOutput(
        result=ClassificationResult(
            complexity=ComplexityLevel.HIGH,
            reasoning_requirements=["Distributed systems", "Fault tolerance", "Consensus"],
            recommended_tier=ModelTier.HIGH,
            recommended_model="openai/gpt-oss-120b",
            confidence=0.98,
            explanation="Requires comprehensive distributed architectural design.",
        ),
        latency_seconds=0.45,
        tokens=TokenBreakdown(input_tokens=150, output_tokens=55, total_tokens=205),
        raw_response="{}",
        is_fallback=False,
    )

    mock_routed = RoutedGenerationOutput(
        routing_info=RoutingInfo(
            selected_model="openai/gpt-oss-120b",
            actual_model_used="openai/gpt-oss-120b",
            provider="groq",
            fallback_occurred=False,
            fallback_reason=None,
        ),
        model_output=ModelOutput(
            content="1. Architecture: Leader-worker distributed cluster with Raft consensus...",
            model_name="openai/gpt-oss-120b",
            provider="groq",
            latency_seconds=1.85,
            input_tokens=120,
            output_tokens=350,
            total_tokens=470,
        ),
    )

    with patch("app.api.endpoints.classifier.classify", return_value=mock_classification), \
         patch("app.api.endpoints.router_engine.route_and_generate", return_value=mock_routed):

        response = client.post(
            "/api/chat",
            json={"prompt": "Design a scalable distributed task scheduling system with fault tolerance."}
        )
        assert response.status_code == 200
        data = response.json()

        assert data["classification"]["complexity"] == "HIGH"
        assert data["routing"]["selected_model"] == "openai/gpt-oss-120b"
        assert data["routing"]["actual_model_used"] == "openai/gpt-oss-120b"
        assert data["routing"]["provider"] == "groq"
        assert "Raft consensus" in data["result"]["response"]
        assert data["metrics"]["cost_analysis"]["adaptive_cost"] > 0


def test_chat_multi_turn_with_memory_summarization(client):
    import uuid
    from app.memory.summarizer import SummarizerOutput

    conv_id = f"test-multi-turn-{uuid.uuid4().hex[:8]}"
    mock_classification = ClassificationOutput(
        result=ClassificationResult(
            complexity=ComplexityLevel.LOW,
            reasoning_requirements=["General inquiry"],
            recommended_tier=ModelTier.LOW,
            recommended_model="llama3.2:1b",
            confidence=0.95,
            explanation="Basic request.",
        ),
        latency_seconds=0.1,
        tokens=TokenBreakdown(input_tokens=20, output_tokens=10, total_tokens=30),
        raw_response="{}",
        is_fallback=False,
    )

    mock_routed = RoutedGenerationOutput(
        routing_info=RoutingInfo(
            selected_model="llama3.2:1b",
            actual_model_used="llama3.2:1b",
            provider="ollama",
            fallback_occurred=False,
            fallback_reason=None,
        ),
        model_output=ModelOutput(
            content="I remember our context.",
            model_name="llama3.2:1b",
            provider="ollama",
            latency_seconds=0.2,
            input_tokens=15,
            output_tokens=10,
            total_tokens=25,
        ),
    )

    mock_summary = SummarizerOutput(
        summary="User is setting up a project using Python and PostgreSQL.",
        latency_seconds=0.3,
        input_tokens=80,
        output_tokens=20,
        success=True,
    )

    with patch("app.api.endpoints.classifier.classify", return_value=mock_classification), \
         patch("app.api.endpoints.router_engine.route_and_generate", return_value=mock_routed), \
         patch("app.api.endpoints.memory_manager.summarizer.summarize", return_value=mock_summary):

        # Turn 1
        res1 = client.post("/api/chat", json={"prompt": "Turn 1: My name is Jordan.", "conversation_id": conv_id})
        assert res1.status_code == 200
        d1 = res1.json()
        assert d1["conversation_id"] == conv_id
        assert d1["metrics"]["memory_metrics"]["summarization_triggered"] is False

        # Turn 2
        res2 = client.post("/api/chat", json={"prompt": "Turn 2: I use PostgreSQL.", "conversation_id": conv_id})
        assert res2.status_code == 200
        d2 = res2.json()
        assert d2["metrics"]["memory_metrics"]["summarization_triggered"] is False

        # Turn 3 -> 6 messages in history -> hits threshold (>=6) -> summarization triggers!
        res3 = client.post("/api/chat", json={"prompt": "Turn 3: What stack am I using?", "conversation_id": conv_id})
        assert res3.status_code == 200
        d3 = res3.json()
        assert d3["metrics"]["memory_metrics"]["summarization_triggered"] is True
        assert "User is setting up a project" in d3["conversation_summary"]
        assert d3["metrics"]["memory_metrics"]["tokens_saved"] >= 0

        # Verify conversation retrieval endpoint
        get_conv = client.get(f"/api/conversations/{conv_id}")
        assert get_conv.status_code == 200
        conv_info = get_conv.json()
        assert conv_info["conversation_id"] == conv_id
        assert len(conv_info["messages"]) == 6
        assert "User is setting up a project" in conv_info["summary"]


