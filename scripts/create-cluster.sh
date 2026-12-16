#!/usr/bin/env bash
# Creates a disposable K3s cluster in Docker with k3d: one server, two agents.
# K3s enforces NetworkPolicy out of the box, so the platform's isolation is real here too.

set -euo pipefail

REPO_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
# shellcheck source=../versions.env
source "$REPO_ROOT/versions.env"
CLUSTER="${CLUSTER_NAME:-genai-platform}"

if k3d cluster list "$CLUSTER" >/dev/null 2>&1; then
  echo "Cluster $CLUSTER already exists"
else
  # k3s image tags use '-' where releases use '+'
  k3d cluster create "$CLUSTER" \
    --image "rancher/k3s:${K3S_VERSION//+/-}" \
    --servers 1 --agents 2 \
    --k3s-arg "--disable=traefik@server:0" \
    --k3s-arg "--secrets-encryption@server:0" \
    --wait --timeout 180s
fi

kubectl config use-context "k3d-$CLUSTER" >/dev/null
kubectl wait --for=condition=Ready node --all --timeout=180s
kubectl get nodes -o wide
