import logging
from typing import TypedDict, Optional, Any, Dict
from langgraph.graph import StateGraph, START, END

from app.memory.memory_manager import MemoryManager, MemoryContext
from app.memory.summarizer import SummarizerOutput
from app.classifiers.complexity_classifier import ComplexityClassifier, ClassificationOutput
from app.routing.router import AdaptiveRouter, RoutedGenerationOutput

logger = logging.getLogger(__name__)


class ChatWorkflowState(TypedDict, total=False):
    """Execution state passed through the LangGraph pipeline."""
    conversation_id: str
    user_id: Optional[int]
    prompt: str
    db: Any
    # Node outputs
    memory_context: MemoryContext
    classification_output: ClassificationOutput
    routed_result: RoutedGenerationOutput
    should_summarize_flag: bool
    summarizer_output: Optional[SummarizerOutput]
    error: Optional[str]


def create_memory_chat_graph(
    memory_manager: Optional[MemoryManager] = None,
    classifier: Optional[ComplexityClassifier] = None,
    router_engine: Optional[AdaptiveRouter] = None,
) -> Any:
    """
    Constructs the LangGraph StateGraph orchestrating memory retrieval,
    complexity classification, adaptive model routing, message persistence,
    and conditional threshold-based summarization.
    """
    if memory_manager is None:
        from app.memory.memory_manager import memory_manager as default_mem_mgr
        memory_manager = default_mem_mgr
    if classifier is None:
        from app.classifiers.complexity_classifier import ComplexityClassifier
        classifier = ComplexityClassifier()
    if router_engine is None:
        from app.routing.router import AdaptiveRouter
        router_engine = AdaptiveRouter()

    # --- Node 1: Retrieve Memory ---
    def node_retrieve_memory(state: ChatWorkflowState) -> Dict[str, Any]:
        cid = state["conversation_id"]
        uid = state.get("user_id")
        prompt = state["prompt"]
        db = state["db"]
        try:
            mem_ctx = memory_manager.retrieve_memory(
                conversation_id=cid,
                current_query=prompt,
                db=db,
                user_id=uid,
            )
            return {"memory_context": mem_ctx}
        except Exception as e:
            logger.error(f"Memory retrieval error: {e}")
            empty_ctx = MemoryContext(
                conversation_id=cid,
                existing_summary="",
                recent_messages=[],
                augmented_prompt=prompt,
            )
            return {"memory_context": empty_ctx, "error": str(e)}

    # --- Node 2: Complexity Classifier ---
    def node_classify(state: ChatWorkflowState) -> Dict[str, Any]:
        prompt = state["prompt"]
        # Use existing classifier
        clf_out = classifier.classify(prompt)
        return {"classification_output": clf_out}

    # --- Node 3: Adaptive Router & Generation ---
    def node_route_and_generate(state: ChatWorkflowState) -> Dict[str, Any]:
        mem_ctx = state.get("memory_context")
        # Use augmented prompt containing memory summary & recent dialogue
        prompt_with_context = mem_ctx.augmented_prompt if (mem_ctx and mem_ctx.augmented_prompt) else state["prompt"]
        classification_result = state["classification_output"].result

        # Invoke existing adaptive router
        routed = router_engine.route_and_generate(
            prompt=prompt_with_context,
            classification=classification_result,
        )
        return {"routed_result": routed}

    # --- Node 4: Save Conversation Messages ---
    def node_save_messages(state: ChatWorkflowState) -> Dict[str, Any]:
        cid = state["conversation_id"]
        prompt = state["prompt"]
        db = state["db"]
        response_text = state["routed_result"].model_output.content
        try:
            memory_manager.save_messages(
                conversation_id=cid,
                user_prompt=prompt,
                assistant_response=response_text,
                db=db,
            )
            needs_summary = memory_manager.should_summarize(cid, db)
            return {"should_summarize_flag": needs_summary}
        except Exception as e:
            logger.error(f"Failed to persist conversation messages: {e}")
            return {"should_summarize_flag": False}

    # --- Conditional Edge Decision ---
    def decide_summarization(state: ChatWorkflowState) -> str:
        if state.get("should_summarize_flag"):
            return "summarize_node"
        return "end"

    # --- Node 5: Summarize Older Messages (Conditional) ---
    def node_summarize(state: ChatWorkflowState) -> Dict[str, Any]:
        cid = state["conversation_id"]
        db = state["db"]
        try:
            summary_output = memory_manager.summarize_older_messages(cid, db)
            return {"summarizer_output": summary_output}
        except Exception as e:
            logger.error(f"Summarization node error: {e}")
            return {
                "summarizer_output": SummarizerOutput(
                    summary="",
                    latency_seconds=0.0,
                    input_tokens=0,
                    output_tokens=0,
                    success=False,
                    error=str(e),
                )
            }

    # Build StateGraph
    workflow = StateGraph(ChatWorkflowState)

    workflow.add_node("retrieve_memory", node_retrieve_memory)
    workflow.add_node("classify", node_classify)
    workflow.add_node("route_and_generate", node_route_and_generate)
    workflow.add_node("save_messages", node_save_messages)
    workflow.add_node("summarize_node", node_summarize)

    # Wire Edges
    workflow.add_edge(START, "retrieve_memory")
    workflow.add_edge("retrieve_memory", "classify")
    workflow.add_edge("classify", "route_and_generate")
    workflow.add_edge("route_and_generate", "save_messages")

    # Conditional branch after save_messages
    workflow.add_conditional_edges(
        "save_messages",
        decide_summarization,
        {
            "summarize_node": "summarize_node",
            "end": END,
        },
    )
    workflow.add_edge("summarize_node", END)

    return workflow.compile()
