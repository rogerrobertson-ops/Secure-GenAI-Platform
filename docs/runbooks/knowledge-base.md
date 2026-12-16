# Runbook: knowledge base

## Updating the knowledge base

The knowledge base is the platform's documentation folder, built into the RAG API image. Edit the documents, merge, and the next Argo CD sync runs the knowledge-ingest job. Ingestion is idempotent: unchanged chunks are skipped, changed ones re-embedded, and chunks from deleted text removed.

## Many questions go unanswered (GenAIKnowledgeGap)

The alert fires when more than 30% of questions in an hour find no relevant passage. It usually means people are asking about something the documentation does not cover. Look at the "Retrieval quality" panel; a falling median similarity confirms it. Add or improve the documentation rather than lowering the relevance threshold, which would let the model answer from unrelated text.

## Re-running ingestion

To reload the knowledge base without a code change, trigger a sync of the genai application in Argo CD, or delete the knowledge-ingest job so Argo CD recreates it.

## Checking answer quality

The evaluation set in `evals/golden.yaml` lists questions with the document that should answer them. CI runs it on every change and fails if retrieval finds the right document for fewer than 80% of the questions.
