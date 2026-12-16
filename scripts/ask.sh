#!/usr/bin/env bash
# Asks the platform a question as a team. Needs a port-forward to the API:
#   kubectl -n genai port-forward svc/rag-api 8080:8080
# Usage: scripts/ask.sh "How do I request a new model?" [platform|payments|demo-limited]

set -euo pipefail

REPO_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
# shellcheck source=/dev/null
source "${KEYS_FILE:-$REPO_ROOT/.team-keys.env}"
QUESTION="${1:?usage: ask.sh \"question\" [team]}"
TEAM="${2:-platform}"
var="TEAM_KEY_$(tr 'a-z-' 'A-Z_' <<< "$TEAM")"
KEY="${!var:?no key for team $TEAM}"

jq -n --arg q "$QUESTION" '{question: $q}' \
  | curl -sS "${RAG_API_URL:-http://localhost:8080}/v1/ask" \
      -H "Authorization: Bearer $KEY" -H 'Content-Type: application/json' -d @- \
  | jq .
