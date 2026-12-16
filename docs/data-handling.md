# Data handling

## What is logged

The RAG API never logs question or answer text, because they can contain personal data. Each request is logged with the team, the outcome, the question length, a truncated SHA-256 hash of the question, token counts, cost, the best retrieval score and any redactions. The hash lets the same question be correlated across logs without revealing it.

## What is stored

PostgreSQL stores the knowledge base chunks and their embeddings, and each team's token usage per day. Questions and answers are not stored.

## Where data goes

All processing happens inside the cluster. The model server has no internet access, so questions and documents never leave the platform. When a managed model service is used instead, the same guardrails and redaction apply before and after the call.

## Retention

Token usage records are kept for chargeback. Application logs follow the cluster's log retention. Metrics are kept by Prometheus for 15 days by default.
