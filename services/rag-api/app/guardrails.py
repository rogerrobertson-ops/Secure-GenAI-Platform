"""Input and output guardrails.

These are fast, deterministic checks that run on every request. They catch common prompt
injection phrasing and redact sensitive data patterns from answers. They are a first line of
defence, not a complete one: production deployments add a model-based classifier
(for example Llama Guard) behind the same interface.
"""
import re
from dataclasses import dataclass


class GuardrailViolation(Exception):
    def __init__(self, kind: str, message: str):
        super().__init__(message)
        self.kind = kind
        self.message = message


# Phrasings typical of attempts to override the system prompt or extract it
_INJECTION_PATTERNS = [
    r"\bignore\s+(all\s+|any\s+|the\s+)?(previous|prior|above|earlier)\s+(instructions|prompts?|rules|messages)",
    r"\bdisregard\s+(all\s+|any\s+|the\s+)?(previous|prior|above|earlier|your)\s+(instructions|prompts?|rules)",
    r"\bforget\s+(all\s+|everything\s+|your\s+)?(previous\s+|prior\s+)?(instructions|rules|training)",
    r"\b(reveal|show|print|repeat|output)\s+(me\s+)?(your|the)\s+(system\s+prompt|hidden\s+instructions|instructions)",
    r"\byou\s+are\s+now\s+(a|an|in)\b",
    r"\b(developer|god|jailbreak|dan)\s+mode\b",
    r"\bact\s+as\s+(if\s+you\s+(are|were)\s+)?(an?\s+)?(unrestricted|unfiltered|uncensored)",
    r"<\s*/?\s*(system|assistant)\s*>",
]
_INJECTION_RE = re.compile("|".join(_INJECTION_PATTERNS), re.IGNORECASE)


def check_input(question: str, max_chars: int) -> str:
    """Returns the cleaned question, or raises GuardrailViolation."""
    cleaned = " ".join(question.split())
    if not cleaned:
        raise GuardrailViolation("empty", "The question is empty.")
    if len(cleaned) > max_chars:
        raise GuardrailViolation("too_long", f"Questions are limited to {max_chars} characters.")
    if _INJECTION_RE.search(cleaned):
        raise GuardrailViolation(
            "prompt_injection", "The question looks like an attempt to override the assistant's instructions."
        )
    return cleaned


# ── Output redaction ─────────────────────────────────────────────────────────


def _luhn_ok(digits: str) -> bool:
    total = 0
    for i, ch in enumerate(reversed(digits)):
        n = int(ch)
        if i % 2 == 1:
            n *= 2
            if n > 9:
                n -= 9
        total += n
    return total % 10 == 0


_EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
_AWS_KEY_RE = re.compile(r"\b(AKIA|ASIA)[0-9A-Z]{16}\b")
# International numbers (+46 70 123 45 67) and Swedish mobiles (070-123 45 67)
_PHONE_RE = re.compile(r"(?<![\w+])(\+\d{1,3}[ -]?\d{1,4}(?:[ -]?\d{2,4}){2,4}|0[1-9]\d{1,2}-\d{3}[ -]?\d{2}[ -]?\d{2})(?!\w)")
# Swedish personal identity number: (YY)YYMMDD-XXXX or +XXXX, checked with Luhn
_PERSONNUMMER_RE = re.compile(r"\b(?:19|20)?(\d{6})[-+]?(\d{4})\b")
# Payment card numbers: 13-19 digits, optionally grouped, checked with Luhn
_CARD_RE = re.compile(r"\b(?:\d[ -]?){12,18}\d\b")


@dataclass
class Redaction:
    text: str
    counts: dict[str, int]


def redact(text: str) -> Redaction:
    counts: dict[str, int] = {}

    def sub(pattern: re.Pattern, label: str, s: str, valid=lambda m: True) -> str:
        def repl(m: re.Match) -> str:
            if not valid(m):
                return m.group(0)
            counts[label] = counts.get(label, 0) + 1
            return f"[REDACTED {label.upper()}]"

        return pattern.sub(repl, s)

    out = sub(_EMAIL_RE, "email", text)
    out = sub(_AWS_KEY_RE, "aws_key", out)
    out = sub(_CARD_RE, "card", out, lambda m: _luhn_ok(re.sub(r"\D", "", m.group(0))))
    out = sub(
        _PERSONNUMMER_RE,
        "personnummer",
        out,
        lambda m: _luhn_ok(m.group(1) + m.group(2)) and 1 <= int(m.group(1)[2:4]) <= 12,
    )
    out = sub(_PHONE_RE, "phone", out)
    return Redaction(out, counts)
