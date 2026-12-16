# Runbook: model serving

## Answers are slow (GenAISlowAnswers)

The alert fires when the 95th percentile answer time is above 30 seconds for 10 minutes. Check the "Answer time by stage" panel on the GenAI Platform dashboard. If generation is slow, the model server is short of CPU: check `kubectl -n genai top pod -l app.kubernetes.io/name=ollama` and raise its CPU request, or move to a smaller approved model. If retrieval is slow, check PostgreSQL.

## The model service is failing (GenAIModelErrors)

The RAG API returns HTTP 503 when it cannot reach the model server. Check that the ollama pod is running and ready with `kubectl -n genai get pods`. If it restarts with OOMKilled, the model needs more memory than the 4 GiB limit: raise the limit or use a smaller model.

## A model is not loaded

The RAG API reports not ready, with "models not loaded", when a configured model is missing from the model server. Check the model loader job's logs with `kubectl -n genai logs job/model-loader`. The loader is the only workload allowed to reach the internet; if it cannot download, check the model-loader-egress network policy and that the model is on the approved list.

## The RAG API is down (RagApiDown)

Check `kubectl -n genai get pods -l app.kubernetes.io/name=rag-api` and the pod events. The API is only ready when the database is reachable, the knowledge base is loaded and both models are available, so its readiness problems point at the dependency that failed: `kubectl -n genai exec deploy/rag-api -- python -c "import urllib.request; print(urllib.request.urlopen('http://localhost:8080/readyz').read())"`.
