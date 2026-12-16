# Onboarding a team

## Getting an API key

Each team gets its own API key and daily token budget. The platform team adds the team to the `rag-api-teams` Secret with a SHA-256 hash of a newly generated key and the agreed budget, then shares the key with the team through the organisation's secrets manager. The platform never stores the plain key.

## Calling the API

Send questions to `POST /v1/ask` with the key in the `Authorization: Bearer` header and a JSON body such as `{"question": "How do I rotate my API key?"}`. The response contains the answer, the cited sources, the tokens used, the notional cost and the budget remaining for the day. `GET /v1/usage` shows the team's usage so far today.

## Calling from a team namespace

The RAG API only accepts traffic from namespaces that have been granted access. Label your namespace with `platform.genai/api-access: "true"` to allow your workloads to reach the API. If your namespace also has `platform.genai/policy: enforced`, your workloads must meet the platform's admission policies, including the team and cost-center labels.

## Rotating a key

Ask the platform team to generate a new key. Both the old and new key hashes can be listed for the same team during the changeover; the old one is removed once your services use the new key.
