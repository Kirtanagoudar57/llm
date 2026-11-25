import logging
from typing import Optional, Any
from app.config.settings import get_settings
from app.schemas.request_response import (
    CostAnalysis,
    MetricsData,
    TokenBreakdown,
    MemoryMetrics,
)

logger = logging.getLogger(__name__)


class CostTracker:
    """Calculates latency, token breakdown, provider costs, and savings vs always-high baseline."""

    def __init__(self):
        self.settings = get_settings()

    def _get_model_rates(self, model_name: str, provider: str) -> tuple[float, float]:
        """Return (input_rate_per_m, output_rate_per_m) in USD for a given model."""
        if provider == "ollama":
            return (self.settings.LOCAL_INPUT_PER_M, self.settings.LOCAL_OUTPUT_PER_M)
        
        # Check Groq models
        if "120b" in model_name.lower():
            return (self.settings.GROQ_120B_INPUT_PER_M, self.settings.GROQ_120B_OUTPUT_PER_M)
        elif "20b" in model_name.lower():
            return (self.settings.GROQ_20B_INPUT_PER_M, self.settings.GROQ_20B_OUTPUT_PER_M)
        else:
            # Default to medium rates if unknown
            return (self.settings.GROQ_20B_INPUT_PER_M, self.settings.GROQ_20B_OUTPUT_PER_M)

    def calculate_cost(
        self,
        input_tokens: Optional[int],
        output_tokens: Optional[int],
        model_name: str,
        provider: str,
    ) -> float:
        """Calculate single-call API cost in USD."""
        if provider == "ollama":
            return 0.0
        
        in_tok = input_tokens or 0
        out_tok = output_tokens or 0
        in_rate, out_rate = self._get_model_rates(model_name, provider)

        cost = (in_tok / 1_000_000.0) * in_rate + (out_tok / 1_000_000.0) * out_rate
        return cost

    def compute_metrics(
        self,
        classification_latency: float,
        generation_latency: float,
        total_latency: float,
        classifier_tokens: Optional[TokenBreakdown],
        generation_tokens: Optional[TokenBreakdown],
        actual_model_used: str,
        provider: str,
        memory_context: Optional[Any] = None,
        summarizer_output: Optional[Any] = None,
    ) -> MetricsData:
        """
        Assemble comprehensive latency, token counts, and cost analysis.
        """
        # 1. Classifier API cost (runs on Groq classifier model)
        classifier_cost = 0.0
        if classifier_tokens and (classifier_tokens.input_tokens or classifier_tokens.output_tokens):
            classifier_cost = self.calculate_cost(
                input_tokens=classifier_tokens.input_tokens,
                output_tokens=classifier_tokens.output_tokens,
                model_name=self.settings.CLASSIFIER_MODEL,
                provider="groq",
            )

        # 2. Response generation API cost
        gen_in = generation_tokens.input_tokens if generation_tokens else None
        gen_out = generation_tokens.output_tokens if generation_tokens else None
        generation_cost = self.calculate_cost(
            input_tokens=gen_in,
            output_tokens=gen_out,
            model_name=actual_model_used,
            provider=provider,
        )

        # 3. Summarization API cost (if summarizer ran during this request)
        summarization_cost = 0.0
        if summarizer_output and (summarizer_output.input_tokens or summarizer_output.output_tokens):
            summarization_cost = self.calculate_cost(
                input_tokens=summarizer_output.input_tokens,
                output_tokens=summarizer_output.output_tokens,
                model_name=self.settings.SUMMARIZER_MODEL,
                provider="groq",
            )

        # 4. Adaptive total cost (includes classifier, model, and summarizer API cost)
        adaptive_cost = classifier_cost + generation_cost + summarization_cost

        # 5. Always-high-model baseline cost
        # The baseline scenario sends the user's prompt directly to the HIGH model (openai/gpt-oss-120b)
        high_in_rate = self.settings.GROQ_120B_INPUT_PER_M
        high_out_rate = self.settings.GROQ_120B_OUTPUT_PER_M
        
        base_in_tokens = gen_in if gen_in is not None else (classifier_tokens.input_tokens if classifier_tokens else 0)
        base_out_tokens = gen_out if gen_out is not None else 0

        baseline_cost = (
            (base_in_tokens / 1_000_000.0) * high_in_rate
            + (base_out_tokens / 1_000_000.0) * high_out_rate
        )

        # If baseline is extremely tiny (e.g. 0 tokens), keep baseline at least equal to adaptive for sanity
        if baseline_cost == 0.0 and adaptive_cost > 0.0:
            baseline_cost = adaptive_cost

        # 6. Calculate savings
        savings_amount = baseline_cost - adaptive_cost
        if baseline_cost > 0.0:
            savings_pct = (savings_amount / baseline_cost) * 100.0
        else:
            savings_pct = 0.0

        notes = (
            "Local Ollama API inference cost is recorded as $0.00; local hardware and electricity costs are not included. "
            "Adaptive cost includes classifier and summarizer API costs."
            if provider == "ollama"
            else "Adaptive cost includes classifier, generation, and summarizer API costs."
        )

        cost_analysis = CostAnalysis(
            adaptive_cost=round(adaptive_cost, 7),
            baseline_cost=round(baseline_cost, 7),
            savings_amount=round(savings_amount, 7),
            savings_percentage=round(savings_pct, 2),
            summarization_cost=round(summarization_cost, 7),
            currency="USD",
            notes=notes,
        )

        gen_total = None
        if gen_in is not None or gen_out is not None:
            gen_total = (gen_in or 0) + (gen_out or 0)

        # Assemble Memory Metrics if available
        mem_metrics = None
        if memory_context:
            mem_metrics = MemoryMetrics(
                original_conversation_tokens=memory_context.original_tokens,
                optimized_context_tokens=memory_context.optimized_tokens,
                tokens_saved=memory_context.tokens_saved,
                token_reduction_percentage=memory_context.reduction_percentage,
                summarization_latency=summarizer_output.latency_seconds if summarizer_output else 0.0,
                summarizer_input_tokens=summarizer_output.input_tokens if summarizer_output else 0,
                summarizer_output_tokens=summarizer_output.output_tokens if summarizer_output else 0,
                summarization_cost=round(summarization_cost, 7),
                summarization_triggered=bool(summarizer_output and (summarizer_output.input_tokens > 0 or summarizer_output.output_tokens > 0)),
            )

        return MetricsData(
            classification_latency=round(classification_latency, 4),
            generation_latency=round(generation_latency, 4),
            total_latency=round(total_latency, 4),
            input_tokens=gen_in,
            output_tokens=gen_out,
            total_tokens=gen_total,
            classifier_tokens=classifier_tokens,
            generation_tokens=generation_tokens,
            cost_analysis=cost_analysis,
            memory_metrics=mem_metrics,
        )

