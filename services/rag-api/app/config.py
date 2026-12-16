"""Settings, read once from the environment."""
import os
from dataclasses import dataclass, field


def _env(name: str, default: str) -> str:
    return os.environ.get(name, default)


@dataclass(frozen=True)
class Settings:
    # OpenAI-compatible model endpoint: Ollama locally, vLLM or a managed gateway in production
    model_api_url: str = field(default_factory=lambda: _env("MODEL_API_URL", "http://ollama:11434/v1"))
    chat_model: str = field(default_factory=lambda: _env("CHAT_MODEL", "qwen2.5:0.5b"))
    embed_model: str = field(default_factory=lambda: _env("EMBED_MODEL", "all-minilm"))
    embed_dim: int = field(default_factory=lambda: int(_env("EMBED_DIM", "384")))

    database_url: str = field(default_factory=lambda: _env("DATABASE_URL", "postgresql://rag@localhost:5432/rag"))
    teams_file: str = field(default_factory=lambda: _env("TEAMS_FILE", "/etc/rag-api/teams.json"))
    knowledge_dir: str = field(default_factory=lambda: _env("KNOWLEDGE_DIR", "/app/knowledge"))

    # Retrieval
    top_k: int = field(default_factory=lambda: int(_env("TOP_K", "4")))
    # Below this cosine similarity, the knowledge base is treated as having no answer
    # and the model is never called: no hallucinated answers, no wasted tokens.
    min_relevance: float = field(default_factory=lambda: float(_env("MIN_RELEVANCE", "0.35")))

    # Generation
    max_answer_tokens: int = field(default_factory=lambda: int(_env("MAX_ANSWER_TOKENS", "300")))
    temperature: float = field(default_factory=lambda: float(_env("TEMPERATURE", "0.1")))
    request_timeout_s: float = field(default_factory=lambda: float(_env("REQUEST_TIMEOUT_SECONDS", "120")))

    # Guardrails
    max_question_chars: int = field(default_factory=lambda: int(_env("MAX_QUESTION_CHARS", "1000")))

    # Internal chargeback rates (USD per 1,000 tokens). Self-hosted models have no per-token
    # bill, but pricing tokens makes team usage comparable with managed model services.
    price_input_per_1k: float = field(default_factory=lambda: float(_env("PRICE_INPUT_PER_1K", "0.0005")))
    price_output_per_1k: float = field(default_factory=lambda: float(_env("PRICE_OUTPUT_PER_1K", "0.0015")))

    def cost_usd(self, input_tokens: int, output_tokens: int) -> float:
        return round(
            input_tokens / 1000 * self.price_input_per_1k + output_tokens / 1000 * self.price_output_per_1k, 8
        )
