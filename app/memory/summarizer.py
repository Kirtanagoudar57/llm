import time
import logging
from dataclasses import dataclass
from typing import List, Dict, Optional
from langchain_groq import ChatGroq
from langchain_core.messages import SystemMessage, HumanMessage
from app.config.settings import get_settings

logger = logging.getLogger(__name__)

SUMMARIZER_SYSTEM_PROMPT = """You are an expert conversation memory synthesizer and state summarizer.
Your goal is to progressively compress conversation history into a dense, accurate, high-fidelity summary.

GUIDELINES:
1. Preserve all key facts, explicit user preferences, technical constraints, project requirements, architectural choices, and final decisions.
2. If an existing summary is provided, integrate the new conversation dialogue seamlessly into it.
3. Remove conversational filler, greetings, and repetitive clarifications.
4. Keep the summary dense, organized, and factual (bullet points or organized paragraphs).
5. Never invent or hallucinate facts that were not stated in the dialogue."""


@dataclass
class SummarizerOutput:
    """Output container for conversation summarization call."""
    summary: str
    latency_seconds: float
    input_tokens: int
    output_tokens: int
    success: bool
    error: Optional[str] = None


class ConversationSummarizer:
    """Uses Groq frontier model (openai/gpt-oss-120b) to synthesize conversational context."""

    def __init__(
        self,
        model_name: Optional[str] = None,
        api_key: Optional[str] = None,
        timeout: Optional[float] = None,
    ):
        settings = get_settings()
        self.model_name = model_name or settings.SUMMARIZER_MODEL
        self.api_key = settings.GROQ_API_KEY if api_key is None else api_key
        self.timeout = timeout or settings.SUMMARIZER_TIMEOUT_SECONDS

        if self.api_key:
            self._llm = ChatGroq(
                model_name=self.model_name,
                groq_api_key=self.api_key,
                timeout=self.timeout,
                temperature=0.2,
            )
        else:
            self._llm = None

    def summarize(
        self,
        new_messages: List[Dict[str, str]],
        existing_summary: Optional[str] = None,
    ) -> SummarizerOutput:
        """
        Synthesize older conversation messages and merge with existing summary.
        """
        start_time = time.perf_counter()

        if not self.api_key or self._llm is None:
            logger.warning("GROQ_API_KEY missing; cannot run conversation summarizer.")
            return SummarizerOutput(
                summary=existing_summary or "",
                latency_seconds=0.0,
                input_tokens=0,
                output_tokens=0,
                success=False,
                error="GROQ_API_KEY not configured",
            )

        # Format dialogue transcript
        transcript_lines = []
        for msg in new_messages:
            role = "User" if msg.get("role") == "user" else "Assistant"
            transcript_lines.append(f"{role}: {msg.get('content', '')}")
        dialogue_text = "\n\n".join(transcript_lines)

        user_content = ""
        if existing_summary and existing_summary.strip():
            user_content += f"Existing Summary:\n{existing_summary.strip()}\n\n"
        user_content += f"New Conversation Messages to Absorb into Summary:\n{dialogue_text}\n\nProduce the updated consolidated summary:"

        messages = [
            SystemMessage(content=SUMMARIZER_SYSTEM_PROMPT),
            HumanMessage(content=user_content),
        ]

        try:
            ai_msg = self._llm.invoke(messages)
            elapsed = time.perf_counter() - start_time

            input_tokens = 0
            output_tokens = 0
            usage = getattr(ai_msg, "usage_metadata", None)
            if usage and isinstance(usage, dict):
                input_tokens = usage.get("input_tokens", 0)
                output_tokens = usage.get("output_tokens", 0)
            else:
                resp_meta = getattr(ai_msg, "response_metadata", {}) or {}
                token_usage = resp_meta.get("token_usage", {})
                input_tokens = token_usage.get("prompt_tokens", 0)
                output_tokens = token_usage.get("completion_tokens", 0)

            new_summary = str(ai_msg.content).strip()
            logger.info(f"Summarization succeeded: {len(new_messages)} messages summarized in {elapsed:.3f}s")

            return SummarizerOutput(
                summary=new_summary,
                latency_seconds=round(elapsed, 4),
                input_tokens=input_tokens,
                output_tokens=output_tokens,
                success=True,
            )

        except Exception as e:
            elapsed = time.perf_counter() - start_time
            logger.error(f"Conversation summarization failed: {e}")
            return SummarizerOutput(
                summary=existing_summary or "",
                latency_seconds=round(elapsed, 4),
                input_tokens=0,
                output_tokens=0,
                success=False,
                error=str(e),
            )
