# Model catalogue

## Approved models

Only reviewed models may be configured or downloaded. Each has been checked for licence, size, safety behaviour and data handling.

| Model | Use | Notes |
|-------|-----|-------|
| qwen2.5:0.5b | Chat (default) | Small and fast enough for CPU nodes |
| qwen2.5:1.5b | Chat | Better answers, needs more memory |
| llama3.2:1b | Chat | Alternative small model |
| llama3.2:3b | Chat | Needs a larger node or a GPU |
| all-minilm | Embeddings (default) | 384 dimensions |
| nomic-embed-text | Embeddings | 768 dimensions; changing it needs re-ingestion |

## Requesting a new model

Open a pull request that adds the model to the approved list in `platform/policies/approved-models.yaml` and to the model loader's `MODELS` list, with a note on its licence and intended use. Once merged, Argo CD syncs the change and the model loader downloads it. Until a model is on the list, Kyverno refuses any workload that configures it.

## Changing the default chat model

Change `CHAT_MODEL` in `platform/genai/rag-api.yaml` to another approved model and merge. Argo CD rolls out the RAG API with zero downtime. Changing the embedding model also requires changing `EMBED_DIM` and re-running the knowledge ingest, because stored vectors have a fixed dimension.
