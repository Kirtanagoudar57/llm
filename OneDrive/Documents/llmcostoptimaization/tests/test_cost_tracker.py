from app.metrics.cost_tracker import CostTracker
from app.schemas.request_response import TokenBreakdown


def test_cost_tracker_low_tier_ollama():
    tracker = CostTracker()
    classifier_tokens = TokenBreakdown(input_tokens=100, output_tokens=50, total_tokens=150)
    generation_tokens = TokenBreakdown(input_tokens=30, output_tokens=60, total_tokens=90)

    metrics = tracker.compute_metrics(
        classification_latency=0.35,
        generation_latency=0.85,
        total_latency=1.22,
        classifier_tokens=classifier_tokens,
        generation_tokens=generation_tokens,
        actual_model_used="llama3.2:1b",
        provider="ollama",
    )

    cost = metrics.cost_analysis
    # Ollama generation cost is 0.00
    # Classifier cost: 100 * 0.05/1M + 50 * 0.20/1M = 0.000005 + 0.00001 = 0.000015
    assert cost.adaptive_cost == 0.000015
    # Baseline cost (120B on gen tokens): 30 * 0.59/1M + 60 * 0.79/1M = 0.0000177 + 0.0000474 = 0.0000651
    assert cost.baseline_cost > cost.adaptive_cost
    assert cost.savings_amount > 0
    assert cost.savings_percentage > 0
    assert "Ollama API inference cost is recorded as $0.00" in cost.notes


def test_cost_tracker_medium_tier_groq():
    tracker = CostTracker()
    classifier_tokens = TokenBreakdown(input_tokens=100, output_tokens=40, total_tokens=140)
    generation_tokens = TokenBreakdown(input_tokens=80, output_tokens=150, total_tokens=230)

    metrics = tracker.compute_metrics(
        classification_latency=0.40,
        generation_latency=1.10,
        total_latency=1.55,
        classifier_tokens=classifier_tokens,
        generation_tokens=generation_tokens,
        actual_model_used="openai/gpt-oss-20b",
        provider="groq",
    )

    cost = metrics.cost_analysis
    # 20B rates: input 0.05/1M, output 0.20/1M
    # 120B rates: input 0.59/1M, output 0.79/1M
    assert cost.adaptive_cost < cost.baseline_cost
    assert cost.savings_percentage > 50.0  # Big savings using 20B over 120B

