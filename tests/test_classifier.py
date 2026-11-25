import json
import pytest
from unittest.mock import MagicMock
from langchain_core.messages import AIMessage

from app.classifiers.complexity_classifier import ComplexityClassifier, ClassificationOutput
from app.schemas.request_response import ComplexityLevel, ModelTier


@pytest.fixture
def classifier():
    clf = ComplexityClassifier(api_key="mock_groq_api_key")
    clf._llm = MagicMock()
    return clf


def test_classifier_valid_low(classifier):
    """Test valid LOW classification output parsing and validation."""
    mock_response_json = json.dumps({
        "complexity": "LOW",
        "reasoning_requirements": ["Basic definition recall"],
        "recommended_tier": "LOW",
        "recommended_model": "llama3.2:1b",
        "confidence": 0.95,
        "explanation": "A straightforward conceptual question."
    })
    
    classifier._llm.invoke.return_value = AIMessage(
        content=mock_response_json,
        usage_metadata={"input_tokens": 120, "output_tokens": 45, "total_tokens": 165}
    )

    output = classifier.classify("What is a Python variable?")

    assert isinstance(output, ClassificationOutput)
    assert output.result.complexity == ComplexityLevel.LOW
    assert output.result.recommended_tier == ModelTier.LOW
    assert output.result.recommended_model == "llama3.2:1b"
    assert output.result.confidence == 0.95
    assert output.tokens.input_tokens == 120
    assert output.tokens.output_tokens == 45
    assert output.is_fallback is False


def test_classifier_valid_high(classifier):
    """Test valid HIGH classification output parsing."""
    mock_response_json = json.dumps({
        "complexity": "HIGH",
        "reasoning_requirements": ["Distributed consensus", "Failure recovery", "Load balancing"],
        "recommended_tier": "HIGH",
        "recommended_model": "openai/gpt-oss-120b",
        "confidence": 0.98,
        "explanation": "Requires multi-component architectural design and failure analysis."
    })
    
    classifier._llm.invoke.return_value = AIMessage(
        content=mock_response_json,
        usage_metadata={"input_tokens": 180, "output_tokens": 60, "total_tokens": 240}
    )

    output = classifier.classify("Design a scalable distributed task scheduling system.")

    assert output.result.complexity == ComplexityLevel.HIGH
    assert output.result.recommended_tier == ModelTier.HIGH
    assert output.result.recommended_model == "openai/gpt-oss-120b"
    assert len(output.result.reasoning_requirements) == 3
    assert output.is_fallback is False


def test_classifier_markdown_json_wrapping(classifier):
    """Test handling of markdown json code fences (```json ... ```)."""
    wrapped_json = "```json\n" + json.dumps({
        "complexity": "MEDIUM",
        "reasoning_requirements": ["Algorithm implementation", "Time complexity analysis"],
        "recommended_tier": "MEDIUM",
        "recommended_model": "openai/gpt-oss-20b",
        "confidence": 0.90,
        "explanation": "Intermediate programming problem."
    }) + "\n```"

    classifier._llm.invoke.return_value = AIMessage(content=wrapped_json)

    output = classifier.classify("Write a Python function to find duplicates in a list.")
    assert output.result.complexity == ComplexityLevel.MEDIUM
    assert output.is_fallback is False


def test_classifier_malformed_json_triggers_safe_fallback(classifier):
    """Test malformed JSON response safely falls back without crashing."""
    classifier._llm.invoke.return_value = AIMessage(content="Not a valid JSON response at all.")

    output = classifier.classify("Some prompt")
    assert output.is_fallback is True
    assert output.result.complexity == ComplexityLevel.MEDIUM
    assert "fallback" in output.result.explanation.lower()


def test_classifier_api_exception_triggers_safe_fallback(classifier):
    """Test classifier API connection error or timeout gracefully falls back."""
    classifier._llm.invoke.side_effect = Exception("Connection timed out")

    output = classifier.classify("Some prompt")
    assert output.is_fallback is True
    assert output.result.complexity == ComplexityLevel.MEDIUM
    assert "fallback" in output.result.explanation.lower()


def test_classifier_missing_api_key_falls_back():
    """Test classifier initialized without API key falls back immediately."""
    classifier_no_key = ComplexityClassifier(api_key="")
    output = classifier_no_key.classify("Test prompt")
    assert output.is_fallback is True
    assert output.result.complexity == ComplexityLevel.MEDIUM
