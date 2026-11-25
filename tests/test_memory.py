import pytest
from unittest.mock import MagicMock, patch
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.db.models import Base, Conversation, ConversationMessage, ConversationSummary
from app.memory.memory_manager import MemoryManager
from app.memory.summarizer import ConversationSummarizer, SummarizerOutput
from app.schemas.request_response import TokenBreakdown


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


def test_save_and_retrieve_empty_conversation(in_memory_db):
    memory_mgr = MemoryManager()
    context = memory_mgr.retrieve_memory(
        conversation_id="non-existent-conv-id",
        current_query="What is AI?",
        db=in_memory_db
    )
    assert context.conversation_id == "non-existent-conv-id"
    assert context.existing_summary == ""
    assert len(context.recent_messages) == 0
    assert "What is AI?" in context.augmented_prompt


def test_save_and_retrieve_messages(in_memory_db):
    memory_mgr = MemoryManager()
    conv_id = "test-session-123"

    saved_user, saved_asst = memory_mgr.save_messages(
        conversation_id=conv_id,
        user_prompt="Hello, my name is Alice.",
        assistant_response="Hello Alice! How can I help you?",
        db=in_memory_db,
    )
    assert saved_user.id is not None
    assert saved_asst.id is not None

    context = memory_mgr.retrieve_memory(
        conversation_id=conv_id,
        current_query="What is my name?",
        db=in_memory_db
    )
    assert context.conversation_id == conv_id
    assert len(context.recent_messages) == 2
    assert context.recent_messages[0]["role"] == "user"
    assert context.recent_messages[0]["content"] == "Hello, my name is Alice."
    assert context.recent_messages[1]["role"] == "assistant"
    assert "Alice" in context.augmented_prompt


def test_should_summarize_threshold(in_memory_db):
    memory_mgr = MemoryManager()
    conv_id = "threshold-test"

    # Threshold is 6 by default. Add 4 messages (2 turns)
    for i in range(2):
        memory_mgr.save_messages(
            conversation_id=conv_id,
            user_prompt=f"Query {i}",
            assistant_response=f"Answer {i}",
            db=in_memory_db,
        )
    assert memory_mgr.should_summarize(conv_id, in_memory_db) is False

    # Add 1 more turn -> 6 messages total
    memory_mgr.save_messages(
        conversation_id=conv_id,
        user_prompt="Query 3",
        assistant_response="Answer 3",
        db=in_memory_db,
    )
    assert memory_mgr.should_summarize(conv_id, in_memory_db) is True


def test_summarize_older_messages_with_mocked_llm(in_memory_db):
    memory_mgr = MemoryManager()
    conv_id = "summarize-test"

    # Populate 8 messages (4 turns)
    for i in range(4):
        memory_mgr.save_messages(
            conversation_id=conv_id,
            user_prompt=f"I am building project step {i}. My preferred framework is FastAPI.",
            assistant_response=f"Acknowledged step {i}.",
            db=in_memory_db,
        )

    mock_summary_output = SummarizerOutput(
        summary="User is building a project using FastAPI. Steps 0-1 covered.",
        latency_seconds=0.65,
        input_tokens=120,
        output_tokens=30,
        success=True,
    )

    with patch.object(memory_mgr.summarizer, "summarize", return_value=mock_summary_output):
        output = memory_mgr.summarize_older_messages(conv_id, in_memory_db)

        assert output is not None
        assert output.summary == "User is building a project using FastAPI. Steps 0-1 covered."

        # Verify summary persisted in DB
        db_summary = in_memory_db.query(ConversationSummary).filter_by(conversation_id=conv_id).first()
        assert db_summary is not None
        assert db_summary.summary == "User is building a project using FastAPI. Steps 0-1 covered."
        assert db_summary.messages_summarized == 4
