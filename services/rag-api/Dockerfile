# Build from the repository root: docker build -f services/rag-api/Dockerfile .
# The docs folder is baked in as the knowledge base, so each image version carries the
# documentation it answers from.
FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    KNOWLEDGE_DIR=/app/knowledge

WORKDIR /app
COPY services/rag-api/requirements.txt .
RUN pip install -r requirements.txt

COPY services/rag-api/app ./app
COPY docs ./knowledge
RUN python -m compileall -q app

# Non-root, and runs with a read-only root filesystem in the cluster
USER 10001:10001
EXPOSE 8080
CMD ["uvicorn", "app.main:build_production_app", "--factory", "--host", "0.0.0.0", "--port", "8080", "--no-access-log"]
