# Security controls

The platform treats the model, the documents and the API as sensitive. Controls are layered so that no single failure exposes data.

## Guardrails on every request

Input guardrails block questions that try to override the assistant's instructions (prompt injection), such as "ignore previous instructions" or "reveal your system prompt". Blocked requests return HTTP 400, cost no tokens, and are counted in the `genai_guardrail_events_total` metric.

Retrieved passages are passed to the model inside delimiters and marked as reference material, not instructions. This reduces indirect prompt injection, where malicious text hidden in a document tries to take over the model.

Output guardrails redact email addresses, phone numbers, payment card numbers (checked with the Luhn algorithm), Swedish personal identity numbers (personnummer) and AWS access keys from every answer before it is returned.

These checks are fast and deterministic. They are a first line of defence; a model-based safety classifier such as Llama Guard can be added behind the same interface.

## Network isolation

Every pod in the genai namespace starts from a default-deny network policy, for traffic in and out. Only the RAG API and the ingest job may reach the model server, and only they may reach PostgreSQL. The model server has no internet egress at all: it cannot download a model that was not approved, and it cannot send data out. Only the model loader may reach the internet, and only over HTTPS.

## Admission policies

Kyverno policies are enforced on the genai namespace and on any team namespace labelled `platform.genai/policy: enforced`. A workload is refused unless:

- it carries the `platform.genai/team` and `platform.genai/cost-center` labels
- every container has CPU and memory requests and a memory limit
- it runs as non-root, with a read-only root filesystem, no privilege escalation and all capabilities dropped
- its images come from an approved source and use an explicit tag, never `latest`
- any model it configures or downloads is on the approved model list

The same policies run in CI with the Kyverno CLI, so violations are caught in the pull request, before anything reaches a cluster. The namespace also enforces the Kubernetes restricted Pod Security Standard.

## Secrets

Team API keys are stored only as SHA-256 hashes, so the Kubernetes Secret holding them contains no usable credential. Keys are compared in constant time. Database passwords are generated when the platform is bootstrapped and never stored in git. In AWS, secrets come from AWS Secrets Manager through the External Secrets Operator.

## Responding to repeated prompt injection (GenAIPromptInjectionSpike)

The alert fires when one team's requests trigger more than five prompt-injection blocks in ten minutes. The alert names the team; the "Guardrail events by kind" panel on the GenAI Platform dashboard shows when the attempts happened. Repeated attempts usually mean a user is probing the assistant or the team's API key has leaked. Contact the team, and if the key may be compromised, rotate it as described in onboarding-a-team.md. Blocked requests use no tokens, so there is no cost impact while you investigate.
