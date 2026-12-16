#!/usr/bin/env bash
# Builds the RAG API image (with the docs baked in as its knowledge base)
# and loads it into the k3d cluster, so no registry is needed.
# Usage: scripts/build-image.sh [tag]

set -euo pipefail

REPO_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
CLUSTER="${CLUSTER_NAME:-genai-platform}"
TAG="${1:-${RAG_API_TAG:-local}}"

docker build -f "$REPO_ROOT/services/rag-api/Dockerfile" -t "rag-api:$TAG" "$REPO_ROOT"
k3d image import "rag-api:$TAG" --cluster "$CLUSTER"
echo "Loaded rag-api:$TAG into k3d-$CLUSTER"
