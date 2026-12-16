"""Prometheus metrics. Labels are low-cardinality on purpose: team, model, outcome, stage."""
from prometheus_client import Counter, Gauge, Histogram

REQUESTS = Counter(
    "genai_requests_total",
    "Questions handled, by outcome (answered, no_context, blocked, budget_exceeded, model_error)",
    ["team", "outcome"],
)
TOKENS = Counter("genai_tokens_total", "Model tokens consumed", ["team", "model", "direction"])
COST = Counter("genai_cost_usd_total", "Notional model cost in USD at the configured chargeback rates", ["team", "model"])
LATENCY = Histogram(
    "genai_request_duration_seconds",
    "Time spent per request stage",
    ["stage"],
    buckets=(0.05, 0.1, 0.25, 0.5, 1, 2, 5, 10, 20, 30, 60, 120),
)
GUARDRAIL_EVENTS = Counter(
    "genai_guardrail_events_total", "Guardrail interventions (blocked input or redacted output)", ["team", "kind"]
)
RETRIEVAL_SCORE = Histogram(
    "genai_retrieval_top_score",
    "Similarity of the best retrieved passage; a falling median means questions the knowledge base can't answer",
    buckets=(0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0),
)
BUDGET_REMAINING = Gauge("genai_team_budget_remaining_tokens", "Tokens left in the team's daily budget", ["team"])
BUDGET_TOTAL = Gauge("genai_team_budget_tokens", "The team's daily token budget", ["team"])
KNOWLEDGE_CHUNKS = Gauge("genai_knowledge_chunks", "Chunks in the vector store")
