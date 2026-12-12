import json
import time
import logging
from datetime import datetime, timedelta, timezone
from typing import Optional
from fastapi import APIRouter, HTTPException, Query, status, Depends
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
from app.db.models import Conversation, ConversationMessage, ConversationSummary, RequestLog, User
from app.memory.memory_manager import MemoryManager
from app.workflows.memory_workflow import create_memory_chat_graph
from app.api.deps import get_current_user, get_current_user_optional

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
            if user_id is not None and existing_conv.user_id != user_id:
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

    # Persist latest classification, routing, and metrics metadata on conversation, assistant message, and RequestLog
    try:
        meta_payload = json.dumps({
            "prompt": clean_prompt,
            "classification": classification_result.model_dump(),
            "routing": routing_info.model_dump(),
            "metrics": metrics.model_dump(),
        })
        conv_row = session.query(Conversation).filter(Conversation.id == conversation_id).first()
        if conv_row:
            conv_row.last_response_metadata = meta_payload

        latest_asst_msg = (
            session.query(ConversationMessage)
            .filter(
                ConversationMessage.conversation_id == conversation_id,
                ConversationMessage.role == "assistant",
            )
            .order_by(ConversationMessage.id.desc())
            .first()
        )
        if latest_asst_msg:
            latest_asst_msg.metadata_json = meta_payload

        req_log = RequestLog(
            user_id=user_id,
            conversation_id=conversation_id,
            complexity=classification_result.complexity.value,
            selected_model=routing_info.selected_model,
            actual_model_used=routing_info.actual_model_used,
            provider=routing_info.provider,
            fallback_occurred=routing_info.fallback_occurred,
            classification_latency=metrics.classification_latency,
            generation_latency=metrics.generation_latency,
            total_latency=metrics.total_latency,
            input_tokens=metrics.input_tokens,
            output_tokens=metrics.output_tokens,
            total_tokens=metrics.total_tokens,
            adaptive_cost=metrics.cost_analysis.adaptive_cost,
            baseline_cost=metrics.cost_analysis.baseline_cost,
            savings_amount=metrics.cost_analysis.savings_amount,
            summarization_cost=metrics.cost_analysis.summarization_cost,
            tokens_saved=memory_context.tokens_saved if memory_context else 0,
        )
        session.add(req_log)
        session.commit()
    except Exception as meta_err:
        logger.warning(f"Could not save response metadata/log for {conversation_id}: {meta_err}")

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


@router.get("/api/conversations", tags=["Memory"])
def list_user_conversations(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """List conversations strictly belonging to the currently authenticated user."""
    convs = (
        db.query(Conversation)
        .filter(Conversation.user_id == current_user.id)
        .order_by(Conversation.updated_at.desc())
        .limit(30)
        .all()
    )
    items = []
    for c in convs:
        first_user_msg = (
            db.query(ConversationMessage)
            .filter(
                ConversationMessage.conversation_id == c.id,
                ConversationMessage.role == "user",
            )
            .order_by(ConversationMessage.id.asc())
            .first()
        )
        msg_count = (
            db.query(ConversationMessage)
            .filter(ConversationMessage.conversation_id == c.id)
            .count()
        )
        title = "New Chat"
        if first_user_msg and first_user_msg.content:
            raw = first_user_msg.content.strip().replace("\n", " ")
            title = raw[:42] + ("..." if len(raw) > 42 else "")
        items.append({
            "conversation_id": c.id,
            "title": title,
            "message_count": msg_count,
            "created_at": c.created_at,
            "updated_at": c.updated_at,
        })
    return {"conversations": items}


@router.post("/api/conversations/new", tags=["Memory"])
@router.post("/api/conversations", tags=["Memory"])
def create_new_conversation(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Generate and persist a brand-new unique conversation in PostgreSQL,
    associating it strictly with the authenticated user.
    """
    import uuid
    conv_id = f"conv-{uuid.uuid4().hex[:12]}"
    new_conv = Conversation(id=conv_id, user_id=current_user.id)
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
        if not current_user:
            return {
                "conversation_id": None,
                "created_at": None,
                "updated_at": None,
                "summary": None,
                "messages_summarized": 0,
                "messages": [],
                "last_response_metadata": None,
            }
        conv = (
            db.query(Conversation)
            .filter(Conversation.user_id == current_user.id)
            .order_by(Conversation.updated_at.desc())
            .first()
        )
        if not conv:
            return {
                "conversation_id": None,
                "created_at": None,
                "updated_at": None,
                "summary": None,
                "messages_summarized": 0,
                "messages": [],
                "last_response_metadata": None,
            }
        conversation_id = conv.id
    else:
        conv = db.query(Conversation).filter(Conversation.id == conversation_id).first()
        if not conv:
            raise HTTPException(status_code=404, detail="Conversation not found")
        # Enforce user boundary: prevent user from accessing another user's or unowned conversation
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
        elif current_user is not None:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied: this conversation does not belong to your account.",
            )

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

    last_meta = None
    if getattr(conv, "last_response_metadata", None):
        try:
            last_meta = json.loads(conv.last_response_metadata)
        except Exception:
            last_meta = None

    return {
        "conversation_id": conversation_id,
        "created_at": conv.created_at,
        "updated_at": conv.updated_at,
        "summary": summary_record.summary if summary_record else None,
        "messages_summarized": summary_record.messages_summarized if summary_record else 0,
        "last_response_metadata": last_meta,
        "messages": [
            {
                "id": m.id,
                "role": m.role,
                "content": m.content,
                "token_count": m.token_count,
                "metadata": json.loads(m.metadata_json) if getattr(m, "metadata_json", None) else None,
                "created_at": m.created_at,
            }
            for m in messages
        ],
    }


@router.get("/api/analytics", tags=["Analytics"])
def get_user_analytics(
    range: str = Query(default="all", pattern="^(today|7d|30d|all)$"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Return aggregated cost optimization and performance telemetry strictly scoped
    to the authenticated user and selected time range.
    """
    query = db.query(RequestLog).filter(RequestLog.user_id == current_user.id)

    now = datetime.now(timezone.utc)
    if range == "today":
        start_dt = now.replace(hour=0, minute=0, second=0, microsecond=0)
        query = query.filter(RequestLog.created_at >= start_dt)
    elif range == "7d":
        query = query.filter(RequestLog.created_at >= now - timedelta(days=7))
    elif range == "30d":
        query = query.filter(RequestLog.created_at >= now - timedelta(days=30))

    logs = query.order_by(RequestLog.created_at.asc()).all()
    total_requests = len(logs)

    if total_requests == 0:
        return {
            "range": range,
            "total_requests": 0,
            "cost_summary": {
                "adaptive_cost": None,
                "baseline_cost": None,
                "savings_amount": None,
                "savings_percentage": None,
                "summarization_cost": None,
            },
            "performance_summary": {
                "avg_classification_latency": None,
                "avg_generation_latency": None,
                "avg_total_latency": None,
                "total_input_tokens": None,
                "total_output_tokens": None,
                "total_tokens": None,
            },
            "trends": [],
            "model_breakdown": [],
            "complexity_distribution": [],
            "recent_requests": [],
        }

    total_adaptive = sum(l.adaptive_cost or 0.0 for l in logs)
    total_baseline = sum(l.baseline_cost or 0.0 for l in logs)
    total_savings = total_baseline - total_adaptive
    savings_pct = (
        round((total_savings / total_baseline) * 100.0, 2)
        if total_baseline > 0.0
        else None
    )
    total_sum_cost = sum(l.summarization_cost or 0.0 for l in logs)

    avg_clf_lat = round(sum(l.classification_latency or 0.0 for l in logs) / total_requests, 4)
    avg_gen_lat = round(sum(l.generation_latency or 0.0 for l in logs) / total_requests, 4)
    avg_tot_lat = round(sum(l.total_latency or 0.0 for l in logs) / total_requests, 4)

    in_vals = [l.input_tokens for l in logs if l.input_tokens is not None]
    out_vals = [l.output_tokens for l in logs if l.output_tokens is not None]
    tot_vals = [l.total_tokens for l in logs if l.total_tokens is not None]

    # Daily / chronological trends
    trend_map = {}
    model_map = {}
    tier_map = {"LOW": 0, "MEDIUM": 0, "HIGH": 0}

    for l in logs:
        day_key = l.created_at.astimezone(timezone.utc).strftime("%Y-%m-%d") if l.created_at else "unknown"
        if day_key not in trend_map:
            trend_map[day_key] = {
                "date": day_key,
                "requests": 0,
                "adaptive_cost": 0.0,
                "baseline_cost": 0.0,
                "savings_amount": 0.0,
                "input_tokens": 0,
                "output_tokens": 0,
                "total_tokens": 0,
                "avg_latency": 0.0,
                "_lat_sum": 0.0,
            }
        t = trend_map[day_key]
        t["requests"] += 1
        t["adaptive_cost"] += l.adaptive_cost or 0.0
        t["baseline_cost"] += l.baseline_cost or 0.0
        t["savings_amount"] += (l.baseline_cost or 0.0) - (l.adaptive_cost or 0.0)
        t["input_tokens"] += l.input_tokens or 0
        t["output_tokens"] += l.output_tokens or 0
        t["total_tokens"] += l.total_tokens or 0
        t["_lat_sum"] += l.total_latency or 0.0

        m_key = f"{l.actual_model_used}::{l.provider}"
        if m_key not in model_map:
            model_map[m_key] = {
                "model": l.actual_model_used,
                "provider": l.provider,
                "requests": 0,
                "adaptive_cost": 0.0,
                "total_tokens": 0,
                "_lat_sum": 0.0,
            }
        mm = model_map[m_key]
        mm["requests"] += 1
        mm["adaptive_cost"] += l.adaptive_cost or 0.0
        mm["total_tokens"] += l.total_tokens or 0
        mm["_lat_sum"] += l.generation_latency or 0.0

        c_tier = (l.complexity or "").upper()
        if c_tier in tier_map:
            tier_map[c_tier] += 1
        else:
            tier_map[c_tier] = tier_map.get(c_tier, 0) + 1

    trends = []
    for day_key in sorted(trend_map.keys()):
        t = trend_map[day_key]
        trends.append({
            "date": t["date"],
            "requests": t["requests"],
            "adaptive_cost": round(t["adaptive_cost"], 7),
            "baseline_cost": round(t["baseline_cost"], 7),
            "savings_amount": round(t["savings_amount"], 7),
            "input_tokens": t["input_tokens"],
            "output_tokens": t["output_tokens"],
            "total_tokens": t["total_tokens"],
            "avg_latency": round(t["_lat_sum"] / t["requests"], 4),
        })

    model_breakdown = []
    for mm in sorted(model_map.values(), key=lambda x: x["requests"], reverse=True):
        model_breakdown.append({
            "model": mm["model"],
            "provider": mm["provider"],
            "requests": mm["requests"],
            "adaptive_cost": round(mm["adaptive_cost"], 7),
            "total_tokens": mm["total_tokens"],
            "avg_generation_latency": round(mm["_lat_sum"] / mm["requests"], 4),
        })

    complexity_distribution = [
        {"tier": k, "count": v, "percentage": round((v / total_requests) * 100.0, 1)}
        for k, v in tier_map.items()
        if v > 0 or k in ("LOW", "MEDIUM", "HIGH")
    ]

    recent_requests = [
        {
            "id": l.id,
            "conversation_id": l.conversation_id,
            "complexity": l.complexity,
            "actual_model_used": l.actual_model_used,
            "provider": l.provider,
            "fallback_occurred": bool(l.fallback_occurred),
            "classification_latency": l.classification_latency,
            "generation_latency": l.generation_latency,
            "total_latency": l.total_latency,
            "input_tokens": l.input_tokens,
            "output_tokens": l.output_tokens,
            "total_tokens": l.total_tokens,
            "adaptive_cost": l.adaptive_cost,
            "baseline_cost": l.baseline_cost,
            "savings_amount": l.savings_amount,
            "created_at": l.created_at,
        }
        for l in reversed(logs[-25:])
    ]

    return {
        "range": range,
        "total_requests": total_requests,
        "cost_summary": {
            "adaptive_cost": round(total_adaptive, 7),
            "baseline_cost": round(total_baseline, 7),
            "savings_amount": round(total_savings, 7),
            "savings_percentage": savings_pct,
            "summarization_cost": round(total_sum_cost, 7),
        },
        "performance_summary": {
            "avg_classification_latency": avg_clf_lat,
            "avg_generation_latency": avg_gen_lat,
            "avg_total_latency": avg_tot_lat,
            "total_input_tokens": sum(in_vals) if in_vals else None,
            "total_output_tokens": sum(out_vals) if out_vals else None,
            "total_tokens": sum(tot_vals) if tot_vals else None,
        },
        "trends": trends,
        "model_breakdown": model_breakdown,
        "complexity_distribution": complexity_distribution,
        "recent_requests": recent_requests,
    }


@router.get("/api/memory", tags=["Memory"])
def get_user_memory_overview(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Return memory optimization metrics across all conversations owned by the authenticated user."""
    convs = (
        db.query(Conversation)
        .filter(Conversation.user_id == current_user.id)
        .order_by(Conversation.updated_at.desc())
        .limit(30)
        .all()
    )
    items = [memory_manager.get_memory_analytics(c.id, db) for c in convs]
    return {"conversations": items}


@router.get("/api/memory/{conversation_id}", tags=["Memory"])
def get_conversation_memory_analytics(
    conversation_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Return detailed LangGraph memory optimization metrics and summary for an owned conversation."""
    conv = db.query(Conversation).filter(Conversation.id == conversation_id).first()
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")
    if conv.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: this conversation belongs to another user.",
        )
    return memory_manager.get_memory_analytics(conversation_id, db)

