#!/usr/bin/env bash
# Installs Argo CD, creates the platform's secrets (never stored in git) and hands over to GitOps:
# the root Application renders gitops/apps, which deploys monitoring, Kyverno, the policies and
# the GenAI workloads in that order.
#
#   REVISION      git revision Argo CD deploys (default: main)
#   PROFILE       k3d or production (default: k3d)
#   RAG_API_TAG   rag-api image tag to deploy (default: local)
#   REPO_URL      repository Argo CD syncs from

set -euo pipefail

REPO_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
# shellcheck source=../versions.env
source "$REPO_ROOT/versions.env"
REPO_URL="${REPO_URL:-https://github.com/rogerrobertson-ops/Secure-GenAI-Platform.git}"
REVISION="${REVISION:-main}"
PROFILE="${PROFILE:-k3d}"
RAG_API_TAG="${RAG_API_TAG:-local}"
KEYS_FILE="${KEYS_FILE:-$REPO_ROOT/.team-keys.env}"

# Teams and their daily token budgets. demo-limited is deliberately tiny to show budget enforcement.
TEAMS=(platform:200000 payments:50000 demo-limited:300)

random() { openssl rand -hex "${1:-24}"; }
exists() { kubectl -n "$1" get secret "$2" >/dev/null 2>&1; }

echo "== Argo CD"
helm repo add argo https://argoproj.github.io/argo-helm --force-update >/dev/null
helm upgrade --install argocd argo/argo-cd \
  --namespace argocd --create-namespace \
  --version "$ARGOCD_CHART_VERSION" \
  -f "$REPO_ROOT/gitops/values/argocd.yaml" \
  --wait --timeout 10m

echo "== Namespaces"
kubectl create namespace genai --dry-run=client -o yaml | kubectl apply -f -
kubectl create namespace monitoring --dry-run=client -o yaml | kubectl apply -f -

echo "== Secrets (created once, kept on re-runs)"
if ! exists monitoring grafana-admin; then
  kubectl -n monitoring create secret generic grafana-admin \
    --from-literal=admin-user=admin --from-literal=admin-password="$(random 16)"
fi

if ! exists genai postgres-credentials; then
  rag_password="$(random)"
  kubectl -n genai create secret generic postgres-credentials \
    --from-literal=postgres-password="$(random)" --from-literal=rag-password="$rag_password"
  kubectl -n genai create secret generic rag-api-db \
    --from-literal=url="postgresql://rag:${rag_password}@postgres:5432/rag" \
    --dry-run=client -o yaml | kubectl apply -f -
fi

# Each team gets a random key. Only its SHA-256 hash goes into the cluster;
# the keys themselves are written to a local, git-ignored file.
if ! exists genai rag-api-teams || [[ ! -f "$KEYS_FILE" ]]; then
  : > "$KEYS_FILE"
  chmod 600 "$KEYS_FILE"
  entries=()
  for team in "${TEAMS[@]}"; do
    name="${team%%:*}" budget="${team##*:}"
    key="sk-${name}-$(random)"
    hash="$(printf '%s' "$key" | sha256sum | cut -d' ' -f1)"
    var="TEAM_KEY_$(tr 'a-z-' 'A-Z_' <<< "$name")"
    echo "${var}=${key}" >> "$KEYS_FILE"
    entries+=("{\"name\":\"$name\",\"key_sha256\":\"$hash\",\"daily_token_budget\":$budget}")
  done
  teams_json="{\"teams\":[$(IFS=,; echo "${entries[*]}")]}"
  kubectl -n genai create secret generic rag-api-teams \
    --from-literal=teams.json="$teams_json" --dry-run=client -o yaml | kubectl apply -f -
  echo "Team API keys written to $KEYS_FILE"
fi

echo "== Root application (revision $REVISION, profile $PROFILE, rag-api:$RAG_API_TAG)"
kubectl apply -f - <<YAML
apiVersion: argoproj.io/v1alpha1
kind: Application
metadata:
  name: platform
  namespace: argocd
spec:
  project: default
  destination:
    server: https://kubernetes.default.svc
    namespace: argocd
  source:
    repoURL: $REPO_URL
    targetRevision: $REVISION
    path: gitops/apps
    helm:
      valuesObject:
        repoURL: $REPO_URL
        revision: $REVISION
        profile: $PROFILE
        ragApi:
          tag: "$RAG_API_TAG"
  syncPolicy:
    automated:
      prune: true
      selfHeal: true
YAML

echo "== Waiting for every layer to sync (models download on first run)"
# The root app and every child app must be Synced and Healthy with no sync still running;
# a child that has only just started syncing can briefly report Healthy.
expected=$(( $(find "$REPO_ROOT/gitops/apps/templates" -name '*.yaml' | wc -l) + 1 ))
all_synced() {
  kubectl -n argocd get applications -o json | jq -e --argjson n "$expected" '
    (.items | length) == $n and all(.items[];
      .status.sync.status == "Synced" and .status.health.status == "Healthy"
      and (.status.operationState.phase // "") == "Succeeded")' >/dev/null
}
deadline=$((SECONDS + ${SYNC_TIMEOUT:-1800}))
until all_synced; do
  if [[ $SECONDS -ge $deadline ]]; then
    kubectl -n argocd get applications
    kubectl -n argocd get applications -o json | jq -r '.items[] | .metadata.name as $app
      | (.status.resources // [])[] | select(.status != "Synced" or ((.health.status // "Healthy") != "Healthy"))
      | "  \($app): \(.kind)/\(.name) \(.status) \(.health.status // "") \(.health.message // "")"'
    echo "Timed out waiting for the platform to become healthy" >&2
    exit 1
  fi
  sleep 20
  kubectl -n argocd get applications --no-headers \
    -o custom-columns='A:.metadata.name,S:.status.sync.status,H:.status.health.status,P:.status.operationState.phase,M:.status.operationState.message' 2>/dev/null \
    | awk '{printf "  %-22s %-10s %-12s %-10s", $1, $2, $3, $4; $1=$2=$3=$4=""; print substr($0, 1, 90)}'
  echo
done
kubectl -n argocd get applications
echo "Platform synced and healthy in ${SECONDS}s"
