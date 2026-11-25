import time
import logging
from typing import Optional
from fastapi import APIRouter, HTTPException, status, Depends
from sqlalchemy.orm import Session
from app.config.settings import get_settings
from app.schemas.request_response import (
    ChatRequest,
    ChatResponse,
    HealthResponse,
    GenerationResult,
    TokenBreakdown,
)
from app.classifiers.complexity_classifier import ComplexityClassifier
from app.routing.router import AdaptiveRouter
from app.models.local_model import LocalOllamaConnector
from app.models.groq_models import GroqModelConnector
from app.metrics.cost_tracker import CostTracker
from app.db.database import get_db, SessionLocal, init_db
from app.db.models import Conversation, ConversationMessage, ConversationSummary, User
from app.memory.memory_manager import MemoryManager
from app.workflows.memory_workflow import create_memory_chat_graph
from app.api.deps import get_current_user_optional

logger = logging.getLogger(__name__)

router = APIRouter()

# Initialize DB tables
init_db()

# Singletons for services
settings = get_settings()
local_connector = LocalOllamaConnector()
groq_medium_connector = GroqModelConnector.get_medium_model()
groq_high_connector = GroqModelConnector.get_high_model()

classifier = ComplexityClassifier()
router_engine = AdaptiveRouter(
    local_connector=local_connector,
    groq_medium_connector=groq_medium_connector,
    groq_high_connector=groq_high_connector,
)
cost_tracker = CostTracker()
memory_manager = MemoryManager()

# LangGraph Memory Chat Workflow
memory_workflow = create_memory_chat_graph(
    memory_manager=memory_manager,
    classifier=classifier,
    router_engine=router_engine,
)


@router.get("/", tags=["Info"])
def get_root():
    """Return general application details and available routes."""
    return {
        "app_name": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "description": "Dynamic LLM model routing and cost optimization system based on prompt complexity.",
        "endpoints": {
            "health": "/health",
            "chat": "/api/chat",
            "docs": "/docs",
            "ui": "/ui"
        },
        "configured_models": {
            "local_tier_low": settings.LOCAL_MODEL,
            "cloud_classifier": settings.CLASSIFIER_MODEL,
            "cloud_tier_medium": settings.MEDIUM_MODEL,
            "cloud_tier_high": settings.HIGH_MODEL,
        }
    }


@router.get("/health", response_model=HealthResponse, tags=["Health"])
def get_health():
    """Check connectivity to Ollama and configuration of Groq models."""
    ollama_status = local_connector.is_available()
    groq_status = GroqModelConnector.check_configuration()

    overall_status = "healthy" if (groq_status.get("configured") and ollama_status.get("online")) else "degraded"

    return HealthResponse(
        status=overall_status,
        app_name=settings.APP_NAME,
        version=settings.APP_VERSION,
        ollama=ollama_status,
        groq=groq_status,
    )


@router.post("/api/chat", response_model=ChatResponse, tags=["Chat & Routing"])
@router.post("/chat", response_model=ChatResponse, include_in_schema=False)
def process_chat(
    request: ChatRequest,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user_optional),
):
    """
    Core pipeline integrated with LangGraph Memory Optimization & User Authentication:
    1. Retrieve previous conversation memory (summary + recent messages).
    2. Enforce user-level isolation on conversation history.
    3. Analyze complexity via ComplexityClassifier.
    4. Dynamically route request to selected tier (LOW -> Ollama, MEDIUM -> Groq 20B, HIGH -> Groq 120B).
    5. Selected LLM generates response using optimized contextual prompt.
    6. Save conversation messages to PostgreSQL.
    7. Evaluate memory threshold via conditional LangGraph edge.
    8. Progressively summarize older messages if threshold reached & update PostgreSQL.
    9. Calculate performance and memory cost metrics.
    """
    total_start = time.perf_counter()
    clean_prompt = request.prompt.strip()
    if not clean_prompt:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Prompt cannot be empty or whitespace only.",
        )

    # Fallback to local session if called directly outside FastAPI dependency injection
    session = db if db is not None else SessionLocal()

    # User isolation: verify access if existing conversation is requested
    user_id = current_user.id if current_user else None
    if request.conversation_id:
        existing_conv = session.query(Conversation).filter(Conversation.id == request.conversation_id).first()
        if existing_conv:
            if existing_conv.user_id is not None and user_id is not None and existing_conv.user_id != user_id:
                if db is None and session:
                    session.close()
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Access denied: this conversation belongs to another user.",
                )
            elif existing_conv.user_id is not None and user_id is None:
                if db is None and session:
                    session.close()
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Authentication required: this conversation belongs to a registered user.",
                )
            elif existing_conv.user_id is None and user_id is not None:
                # Safe migration: associate legacy unowned conversation with the authenticated user
                existing_conv.user_id = user_id
                session.commit()

    # Ensure conversation ID exists in PostgreSQL with user association
    conversation_id = memory_manager.ensure_conversation(request.conversation_id, session, user_id=user_id)

    print(f"\n[ROUTER EVENT] Received prompt: '{clean_prompt[:70]}...' (Conv ID: {conversation_id[:8]})")
    logger.info(f"Incoming prompt: '{clean_prompt[:60]}...' (Conv ID: {conversation_id}, User ID: {user_id})")

    # Execute LangGraph Memory Chat Workflow
    try:
        workflow_state = {
            "conversation_id": conversation_id,
            "user_id": user_id,
            "prompt": clean_prompt,
            "db": session,
        }
        final_state = memory_workflow.invoke(workflow_state)
    except Exception as e:
        logger.error(f"LangGraph memory chat workflow execution failed: {e}")
        if db is None and session:
            session.close()
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Generation failed: {str(e)}",
        )

    routed_result = final_state["routed_result"]
    classification_output = final_state["classification_output"]
    memory_context = final_state.get("memory_context")
    summarizer_output = final_state.get("summarizer_output")

    classification_result = classification_output.result
    classifier_latency = classification_output.latency_seconds
    classifier_tokens = classification_output.tokens

    model_output = routed_result.model_output
    routing_info = routed_result.routing_info
    generation_latency = model_output.latency_seconds

    # Token counts for generation
    generation_tokens = TokenBreakdown(
        input_tokens=model_output.input_tokens,
        output_tokens=model_output.output_tokens,
        total_tokens=model_output.total_tokens,
    )

    # Compute Performance, Cost, and Memory Metrics
    total_latency = time.perf_counter() - total_start

    metrics = cost_tracker.compute_metrics(
        classification_latency=classifier_latency,
        generation_latency=generation_latency,
        total_latency=total_latency,
        classifier_tokens=classifier_tokens,
        generation_tokens=generation_tokens,
        actual_model_used=routing_info.actual_model_used,
        provider=routing_info.provider,
        memory_context=memory_context,
        summarizer_output=summarizer_output,
    )

    # Determine latest conversation summary
    active_summary = None
    if summarizer_output and summarizer_output.summary:
        active_summary = summarizer_output.summary
    elif memory_context and memory_context.existing_summary:
        active_summary = memory_context.existing_summary

    print(
        f"[ROUTER EVENT] Done -> Tier: {classification_result.complexity.value} | "
        f"Model: {routing_info.actual_model_used} | Total Latency: {total_latency:.2f}s | "
        f"Savings: {metrics.cost_analysis.savings_percentage:.1f}% | "
        f"Memory Tokens Saved: {memory_context.tokens_saved if memory_context else 0}\n"
    )

    if db is None and session:
        session.close()

    return ChatResponse(
        prompt=clean_prompt,
        conversation_id=conversation_id,
        conversation_summary=active_summary,
        classification=classification_result,
        routing=routing_info,
        result=GenerationResult(response=model_output.content),
        metrics=metrics,
        status="success",
    )


@router.post("/api/conversations/new", tags=["Memory"])
@router.post("/api/conversations", tags=["Memory"])
def create_new_conversation(
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user_optional),
):
    """
    Generate and persist a brand-new unique conversation in PostgreSQL,
    associating it with the authenticated user.
    """
    import uuid
    user_id = current_user.id if current_user else None
    conv_id = f"conv-{uuid.uuid4().hex[:12]}"
    new_conv = Conversation(id=conv_id, user_id=user_id)
    db.add(new_conv)
    db.commit()
    db.refresh(new_conv)
    logger.info(f"Created new conversation: id='{new_conv.id}', user_id={new_conv.user_id}")
    return {
        "conversation_id": new_conv.id,
        "user_id": new_conv.user_id,
        "created_at": new_conv.created_at,
        "status": "created",
    }


@router.get("/api/conversations/{conversation_id}", tags=["Memory"])
def get_conversation_history(
    conversation_id: str,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user_optional),
):
    """Fetch stored messages and latest consolidated summary for a conversation, isolated by user."""
    if conversation_id == "latest":
        query = db.query(Conversation)
        if current_user:
            query = query.filter(Conversation.user_id == current_user.id)
        else:
            query = query.filter(Conversation.user_id.is_(None))
        conv = query.order_by(Conversation.updated_at.desc()).first()
        if not conv:
            return {
                "conversation_id": None,
                "created_at": None,
                "updated_at": None,
                "summary": None,
                "messages_summarized": 0,
                "messages": [],
            }
        conversation_id = conv.id
    else:
        conv = db.query(Conversation).filter(Conversation.id == conversation_id).first()
        if not conv:
            raise HTTPException(status_code=404, detail="Conversation not found")
        # Enforce user boundary: prevent user from accessing another user's conversation
        if conv.user_id is not None:
            if current_user is None:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Authentication required to access this conversation.",
                )
            if conv.user_id != current_user.id:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Access denied: this conversation belongs to another user.",
                )
        elif current_user:
            # Safe claim for legacy unowned conversation
            conv.user_id = current_user.id
            db.commit()

    summary_record = (
        db.query(ConversationSummary)
        .filter(ConversationSummary.conversation_id == conversation_id)
        .first()
    )
    messages = (
        db.query(ConversationMessage)
        .filter(ConversationMessage.conversation_id == conversation_id)
        .order_by(ConversationMessage.id.asc())
        .all()
    )

    return {
        "conversation_id": conversation_id,
        "created_at": conv.created_at,
        "updated_at": conv.updated_at,
        "summary": summary_record.summary if summary_record else None,
        "messages_summarized": summary_record.messages_summarized if summary_record else 0,
        "messages": [
            {
                "id": m.id,
                "role": m.role,
                "content": m.content,
                "token_count": m.token_count,
                "created_at": m.created_at,
            }
            for m in messages
        ],
    }

