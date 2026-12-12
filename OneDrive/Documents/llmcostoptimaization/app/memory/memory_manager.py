import logging
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import List, Dict, Optional, Tuple
from sqlalchemy.orm import Session
from app.config.settings import get_settings
from app.db.models import Conversation, ConversationMessage, ConversationSummary
from app.memory.summarizer import ConversationSummarizer, SummarizerOutput

logger = logging.getLogger(__name__)


def approximate_tokens(text: str) -> int:
    """Fast approximation of token count (~4 characters per token)."""
    if not text:
        return 0
    return max(1, len(text) // 4)


@dataclass
class MemoryContext:
    """Context assembled from previous memory."""
    conversation_id: str
    existing_summary: str
    recent_messages: List[Dict[str, str]] = field(default_factory=list)
    augmented_prompt: str = ""
    original_tokens: int = 0
    optimized_tokens: int = 0
    tokens_saved: int = 0
    reduction_percentage: float = 0.0


class MemoryManager:
    """Manages message logging, windowed context retrieval, and progressive summarization."""

    def __init__(self, summarizer: Optional[ConversationSummarizer] = None):
        self.settings = get_settings()
        self.summarizer = summarizer or ConversationSummarizer()
        self.threshold = self.settings.MEMORY_THRESHOLD_MESSAGES
        self.window_size = self.settings.MEMORY_WINDOW_SIZE

    def ensure_conversation(self, conversation_id: Optional[str], db: Session, user_id: Optional[int] = None) -> str:
        """Create conversation record if it does not already exist, associating with user_id."""
        cid = conversation_id or str(uuid.uuid4())
        conv = db.query(Conversation).filter(Conversation.id == cid).first()
        if not conv:
            conv = Conversation(id=cid, user_id=user_id)
            db.add(conv)
            db.commit()
            db.refresh(conv)
        return cid

    def retrieve_memory(self, conversation_id: str, current_query: str, db: Session, user_id: Optional[int] = None) -> MemoryContext:
        """
        Retrieve existing summary and recent windowed messages to build an optimized context.
        """
        self.ensure_conversation(conversation_id, db, user_id=user_id)

        # 1. Fetch summary
        summary_record = db.query(ConversationSummary).filter(
            ConversationSummary.conversation_id == conversation_id
        ).first()
        summary_text = summary_record.summary if summary_record and summary_record.summary else ""

        # 2. Fetch all historical messages
        all_messages = (
            db.query(ConversationMessage)
            .filter(ConversationMessage.conversation_id == conversation_id)
            .order_by(ConversationMessage.id.asc())
            .all()
        )

        # Calculate original full history tokens (as if full raw history was injected)
        raw_history_tokens = sum(msg.token_count or approximate_tokens(msg.content) for msg in all_messages)
        query_tokens = approximate_tokens(current_query)
        original_tokens = raw_history_tokens + query_tokens

        # 3. Take only the most recent N messages for the active context window
        recent_msgs = all_messages[-self.window_size:] if all_messages else []
        recent_dicts = [{"role": m.role, "content": m.content} for m in recent_msgs]

        # 4. Construct augmented prompt with memory injected
        context_parts = []
        if summary_text:
            context_parts.append(f"[Previous Conversation Summary & Key Facts]:\n{summary_text}")
        
        if recent_dicts:
            recent_str = "\n".join(f"{'User' if m['role']=='user' else 'Assistant'}: {m['content']}" for m in recent_dicts)
            context_parts.append(f"[Recent Messages]:\n{recent_str}")

        context_parts.append(f"Current Request:\n{current_query}")
        augmented_prompt = "\n\n".join(context_parts) if (summary_text or recent_dicts) else current_query

        optimized_tokens = approximate_tokens(augmented_prompt)
        tokens_saved = max(0, original_tokens - optimized_tokens)
        reduction_pct = (tokens_saved / original_tokens * 100.0) if original_tokens > 0 else 0.0

        return MemoryContext(
            conversation_id=conversation_id,
            existing_summary=summary_text,
            recent_messages=recent_dicts,
            augmented_prompt=augmented_prompt,
            original_tokens=original_tokens,
            optimized_tokens=optimized_tokens,
            tokens_saved=tokens_saved,
            reduction_percentage=round(reduction_pct, 2),
        )

    def save_messages(
        self,
        conversation_id: str,
        user_prompt: str,
        assistant_response: str,
        db: Session,
    ) -> Tuple[ConversationMessage, ConversationMessage]:
        """Save user query and assistant response to database."""
        user_msg = ConversationMessage(
            conversation_id=conversation_id,
            role="user",
            content=user_prompt,
            token_count=approximate_tokens(user_prompt),
        )
        assistant_msg = ConversationMessage(
            conversation_id=conversation_id,
            role="assistant",
            content=assistant_response,
            token_count=approximate_tokens(assistant_response),
        )
        db.add(user_msg)
        db.add(assistant_msg)

        # Update conversation timestamp
        conv = db.query(Conversation).filter(Conversation.id == conversation_id).first()
        if conv:
            conv.updated_at = datetime.now(timezone.utc)

        db.commit()
        db.refresh(user_msg)
        db.refresh(assistant_msg)
        return user_msg, assistant_msg

    def should_summarize(self, conversation_id: str, db: Session) -> bool:
        """Check if message count exceeds threshold for summarization."""
        count = db.query(ConversationMessage).filter(
            ConversationMessage.conversation_id == conversation_id
        ).count()
        return count >= self.threshold

    def summarize_older_messages(self, conversation_id: str, db: Session) -> SummarizerOutput:
        """
        Summarize older messages outside the recent window and update PostgreSQL.
        """
        all_messages = (
            db.query(ConversationMessage)
            .filter(ConversationMessage.conversation_id == conversation_id)
            .order_by(ConversationMessage.id.asc())
            .all()
        )

        # Messages to summarize: all except the most recent window
        if len(all_messages) <= self.window_size:
            return SummarizerOutput(
                summary="",
                latency_seconds=0.0,
                input_tokens=0,
                output_tokens=0,
                success=True,
            )

        older_messages = all_messages[:-self.window_size]
        new_msgs_to_summarize = [{"role": m.role, "content": m.content} for m in older_messages]

        summary_record = db.query(ConversationSummary).filter(
            ConversationSummary.conversation_id == conversation_id
        ).first()
        existing_summary = summary_record.summary if summary_record else ""

        # Call summarizer
        result = self.summarizer.summarize(
            new_messages=new_msgs_to_summarize,
            existing_summary=existing_summary,
        )

        if result.success and result.summary:
            if not summary_record:
                summary_record = ConversationSummary(
                    conversation_id=conversation_id,
                    summary=result.summary,
                    messages_summarized=len(older_messages),
                    summarizer_input_tokens=result.input_tokens,
                    summarizer_output_tokens=result.output_tokens,
                    last_latency=result.latency_seconds,
                )
                db.add(summary_record)
            else:
                summary_record.summary = result.summary
                summary_record.messages_summarized = len(older_messages)
                summary_record.summarizer_input_tokens += result.input_tokens
                summary_record.summarizer_output_tokens += result.output_tokens
                summary_record.last_latency = result.latency_seconds
                summary_record.updated_at = datetime.now(timezone.utc)

            db.commit()

        return result

    def get_memory_analytics(self, conversation_id: str, db: Session) -> Dict:
        """Compute accurate, non-fabricated memory optimization metrics for a conversation."""
        from app.metrics.cost_tracker import CostTracker

        all_messages = (
            db.query(ConversationMessage)
            .filter(ConversationMessage.conversation_id == conversation_id)
            .order_by(ConversationMessage.id.asc())
            .all()
        )
        summary_record = (
            db.query(ConversationSummary)
            .filter(ConversationSummary.conversation_id == conversation_id)
            .first()
        )

        total_messages = len(all_messages)
        full_history_tokens = (
            sum(m.token_count or approximate_tokens(m.content) for m in all_messages)
            if total_messages > 0
            else None
        )

        summary_text = summary_record.summary if (summary_record and summary_record.summary) else ""
        recent_msgs = all_messages[-self.window_size:] if all_messages else []

        compressed_context_tokens = None
        tokens_saved = None
        context_reduction_percentage = None

        if total_messages > 0:
            context_parts = []
            if summary_text:
                context_parts.append(f"[Previous Conversation Summary & Key Facts]:\n{summary_text}")
            if recent_msgs:
                recent_str = "\n".join(
                    f"{'User' if m.role == 'user' else 'Assistant'}: {m.content}"
                    for m in recent_msgs
                )
                context_parts.append(f"[Recent Messages]:\n{recent_str}")
            combined = "\n\n".join(context_parts)
            compressed_context_tokens = approximate_tokens(combined) if combined else 0

            if full_history_tokens and full_history_tokens > 0:
                tokens_saved = max(0, full_history_tokens - compressed_context_tokens)
                context_reduction_percentage = round((tokens_saved / full_history_tokens) * 100.0, 2)
            else:
                tokens_saved = 0
                context_reduction_percentage = None

        summarizer_in = summary_record.summarizer_input_tokens if summary_record else None
        summarizer_out = summary_record.summarizer_output_tokens if summary_record else None
        summarizer_cost = None
        if summary_record and ((summarizer_in or 0) > 0 or (summarizer_out or 0) > 0):
            tracker = CostTracker()
            summarizer_cost = round(
                tracker.calculate_cost(
                    input_tokens=summarizer_in,
                    output_tokens=summarizer_out,
                    model_name=self.settings.SUMMARIZER_MODEL,
                    provider="groq",
                ),
                7,
            )

        if summary_text:
            memory_status = "Summarized"
        elif total_messages > 0:
            memory_status = "Window Active"
        else:
            memory_status = "Empty"

        return {
            "conversation_id": conversation_id,
            "total_messages": total_messages,
            "window_size": self.window_size,
            "threshold_messages": self.threshold,
            "full_history_tokens": full_history_tokens,
            "compressed_context_tokens": compressed_context_tokens,
            "tokens_saved": tokens_saved,
            "context_reduction_percentage": context_reduction_percentage,
            "messages_summarized": summary_record.messages_summarized if summary_record else 0,
            "summarizer_model": self.settings.SUMMARIZER_MODEL,
            "summarization_latency": summary_record.last_latency if summary_record else None,
            "summarizer_input_tokens": summarizer_in,
            "summarizer_output_tokens": summarizer_out,
            "summarization_cost": summarizer_cost,
            "summary": summary_text or None,
            "summary_updated_at": summary_record.updated_at if summary_record else None,
            "memory_status": memory_status,
        }
