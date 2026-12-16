# Platform architecture

The Secure GenAI Platform is a Kubernetes platform for running retrieval-augmented generation (RAG) assistants that answer from an organisation's own documents. It is deployed and kept in its declared state by Argo CD, and every workload is checked by Kyverno policies before it runs.

## Components

- **RAG API** (`rag-api`): the only entry point for teams. It authenticates the team, applies guardrails, enforces the team's token budget, retrieves relevant passages and asks the model to answer from them.
- **Model server** (`ollama`): serves the chat model (qwen2.5:0.5b) and the embedding model (all-minilm) through an OpenAI-compatible API. It has no internet access.
- **Model loader** (`model-loader` job): the only workload allowed to download models, and only models on the approved list.
- **Vector store** (`postgres`): PostgreSQL with the pgvector extension. It stores document chunks with their embeddings, and each team's daily token usage.
- **Knowledge ingest** (`knowledge-ingest` job): splits the documentation into chunks, embeds them and loads them into the vector store.
- **Monitoring**: Prometheus scrapes the RAG API's metrics; Grafana shows usage, cost, latency and guardrail activity; Alertmanager routes alerts.
- **Policy engine**: Kyverno admission policies decide which workloads may run.

## How a question is answered

1. The team calls `POST /v1/ask` with its API key in the `Authorization: Bearer` header.
2. Input guardrails reject empty, over-long and prompt-injection questions before any tokens are spent.
3. The API checks the team's remaining daily token budget and refuses with HTTP 429 if it is used up.
4. The question is embedded and the four most similar passages are retrieved from pgvector.
5. If no passage reaches the relevance threshold (cosine similarity 0.35), the API answers that the knowledge base has no information, without calling the chat model.
6. Otherwise the model answers using only the retrieved passages, citing them as [1], [2] and so on.
7. Output guardrails redact sensitive data from the answer, and the tokens used are recorded against the team's budget and priced for chargeback.

## Deployment order

Argo CD deploys the platform in waves so each layer is healthy before the next starts: monitoring first, then Kyverno, then the policies, then the GenAI workloads. Inside the GenAI layer, PostgreSQL and the model server start first, then the model loader downloads the models, then the ingest job loads the knowledge base, and the RAG API starts last.
