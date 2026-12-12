import pytest
from unittest.mock import MagicMock, patch
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.db.models import Base
from app.workflows.memory_workflow import create_memory_chat_graph, ChatWorkflowState
from app.schemas.request_response import (
    ClassificationResult,
    ComplexityLevel,
    ModelTier,
    TokenBreakdown,
)
from app.classifiers.complexity_classifier import ClassificationOutput
from app.routing.router import RoutedGenerationOutput, RoutingInfo
from app.models.local_model import ModelOutput
from app.memory.summarizer import SummarizerOutput
from app.memory.memory_manager import MemoryManager


@pytest.fixture
def in_memory_db():
    engine = create_engine("sqlite:///:memory:", echo=False)
    Base.metadata.create_all(bind=engine)
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


def test_langgraph_workflow_execution_without_summarization(in_memory_db):
    memory_mgr = MemoryManager()
    mock_classifier = MagicMock()
    mock_router = MagicMock()

    mock_classification = ClassificationOutput(
        result=ClassificationResult(
            complexity=ComplexityLevel.LOW,
            reasoning_requirements=["Simple greeting"],
            recommended_tier=ModelTier.LOW,
            recommended_model="llama3.2:1b",
            confidence=0.99,
            explanation="Trivial inquiry.",
        ),
        latency_seconds=0.2,
        tokens=TokenBreakdown(input_tokens=15, output_tokens=10, total_tokens=25),
        raw_response="{}",
        is_fallback=False,
    )
    mock_classifier.classify.return_value = mock_classification

    mock_routed = RoutedGenerationOutput(
        routing_info=RoutingInfo(
            selected_model="llama3.2:1b",
            actual_model_used="llama3.2:1b",
            provider="ollama",
            fallback_occurred=False,
            fallback_reason=None,
        ),
        model_output=ModelOutput(
            content="Hello there!",
            model_name="llama3.2:1b",
            provider="ollama",
            latency_seconds=0.3,
            input_tokens=10,
            output_tokens=5,
            total_tokens=15,
        ),
    )
    mock_router.route_and_generate.return_value = mock_routed

    graph = create_memory_chat_graph(
        memory_manager=memory_mgr,
        classifier=mock_classifier,
        router_engine=mock_router,
    )

    initial_state: ChatWorkflowState = {
        "conversation_id": "test-langgraph-session",
        "prompt": "Hello!",
        "db": in_memory_db,
    }

    final_state = graph.invoke(initial_state)

    assert final_state["conversation_id"] == "test-langgraph-session"
    assert final_state["classification_output"].result.recommended_tier == ModelTier.LOW
    assert final_state["routed_result"].model_output.content == "Hello there!"
    assert final_state["memory_context"] is not None
    # Since this is the first turn (2 messages), threshold (6) is not reached -> no summarization
    assert final_state.get("summarizer_output") is None


def test_langgraph_workflow_triggers_summarization_at_threshold(in_memory_db):
    memory_mgr = MemoryManager()
    conv_id = "test-summarize-graph"

    # Pre-populate 4 messages in DB
    for i in range(2):
        memory_mgr.save_messages(
            conversation_id=conv_id,
            user_prompt=f"Setup requirement {i}",
            assistant_response=f"Configured {i}",
            db=in_memory_db,
        )
    # Total messages so far: 4

    mock_classifier = MagicMock()
    mock_router = MagicMock()

    mock_classification = ClassificationOutput(
        result=ClassificationResult(
            complexity=ComplexityLevel.MEDIUM,
            reasoning_requirements=["System configuration"],
            recommended_tier=ModelTier.MEDIUM,
            recommended_model="openai/gpt-oss-20b",
            confidence=0.92,
            explanation="Requires moderate setup logic.",
        ),
        latency_seconds=0.25,
        tokens=TokenBreakdown(input_tokens=50, output_tokens=20, total_tokens=70),
        raw_response="{}",
        is_fallback=False,
    )
    mock_classifier.classify.return_value = mock_classification

    mock_routed = RoutedGenerationOutput(
        routing_info=RoutingInfo(
            selected_model="openai/gpt-oss-20b",
            actual_model_used="openai/gpt-oss-20b",
            provider="groq",
            fallback_occurred=False,
            fallback_reason=None,
        ),
        model_output=ModelOutput(
            content="Finalizing setup.",
            model_name="openai/gpt-oss-20b",
            provider="groq",
            latency_seconds=0.5,
            input_tokens=30,
            output_tokens=10,
            total_tokens=40,
        ),
    )
    mock_router.route_and_generate.return_value = mock_routed

    mock_summary = SummarizerOutput(
        summary="User configured requirements 0 and 1, then finalized setup.",
        latency_seconds=0.4,
        input_tokens=100,
        output_tokens=25,
        success=True,
    )

    graph = create_memory_chat_graph(
        memory_manager=memory_mgr,
        classifier=mock_classifier,
        router_engine=mock_router,
    )

    # In this turn, 1 user + 1 assistant message is added -> total becomes 6 -> reaches threshold (6)!
    initial_state: ChatWorkflowState = {
        "conversation_id": conv_id,
        "prompt": "Finalize my setup.",
        "db": in_memory_db,
    }

    with patch.object(memory_mgr.summarizer, "summarize", return_value=mock_summary):
        final_state = graph.invoke(initial_state)

        assert final_state["summarizer_output"] is not None
        assert "Finalizing setup." in final_state["routed_result"].model_output.content
        assert final_state["summarizer_output"].summary == "User configured requirements 0 and 1, then finalized setup."


def test_langgraph_workflow_isolates_memory_between_conversations(in_memory_db):
    memory_mgr = MemoryManager()
    conv_a = "user-a-thread-1"
    conv_b = "user-b-thread-2"

    # Seed Thread A with a summary and messages
    memory_mgr.save_messages(
        conversation_id=conv_a,
        user_prompt="My secret project is Apollo.",
        assistant_response="Got it, tracking project Apollo.",
        db=in_memory_db,
    )

    mock_classifier = MagicMock()
    mock_classifier.classify.return_value = ClassificationOutput(
        result=ClassificationResult(
            complexity=ComplexityLevel.LOW,
            reasoning_requirements=["Simple inquiry"],
            recommended_tier=ModelTier.LOW,
            recommended_model="llama3.2:1b",
            confidence=0.95,
            explanation="Basic inquiry.",
        ),
        latency_seconds=0.1,
        tokens=TokenBreakdown(input_tokens=10, output_tokens=5, total_tokens=15),
        raw_response="{}",
        is_fallback=False,
    )

    captured_prompts = []

    def fake_route_and_generate(prompt, classification):
        captured_prompts.append(prompt)
        return RoutedGenerationOutput(
            routing_info=RoutingInfo(
                selected_model="llama3.2:1b",
                actual_model_used="llama3.2:1b",
                provider="ollama",
                fallback_occurred=False,
                fallback_reason=None,
            ),
            model_output=ModelOutput(
                content="Fresh response for Thread B.",
                model_name="llama3.2:1b",
                provider="ollama",
                latency_seconds=0.2,
                input_tokens=8,
                output_tokens=6,
                total_tokens=14,
            ),
        )

    mock_router = MagicMock()
    mock_router.route_and_generate.side_effect = fake_route_and_generate

    graph = create_memory_chat_graph(
        memory_manager=memory_mgr,
        classifier=mock_classifier,
        router_engine=mock_router,
    )

    # Execute Thread B -> must have zero memory from Thread A
    state_b = graph.invoke({
        "conversation_id": conv_b,
        "user_id": 2,
        "prompt": "Hello fresh chat!",
        "db": in_memory_db,
    })

    assert len(captured_prompts) == 1
    assert "Apollo" not in captured_prompts[0]
    assert state_b["memory_context"].existing_summary == ""
    assert state_b["memory_context"].recent_messages == []
    assert state_b["routed_result"].model_output.content == "Fresh response for Thread B."

