# Cost and token budgets

## Daily token budgets

Every team has a daily token budget, counted as input tokens plus output tokens. Budgets reset at midnight UTC. When a team has used its budget, further requests are refused with HTTP 429 and the error `daily_token_budget_exceeded` until the next day. Questions that are blocked by a guardrail, or that find nothing relevant in the knowledge base, use no tokens.

The platform raises an alert, GenAITeamBudgetNearlyUsed, when a team has used 90% of its daily budget. To raise a team's budget, the platform team updates the team's entry in the `rag-api-teams` Secret.

## Chargeback

Self-hosted models have no per-token bill, but the platform prices every request at internal chargeback rates so teams can compare usage with managed model services. The default rates are 0.0005 USD per 1,000 input tokens and 0.0015 USD per 1,000 output tokens, set by `PRICE_INPUT_PER_1K` and `PRICE_OUTPUT_PER_1K`. The notional cost is returned with every answer and recorded in the `genai_cost_usd_total` metric, labelled by team and model.

## Cost-allocation labels

Every workload must carry `platform.genai/team` and `platform.genai/cost-center` labels, enforced by policy, so cluster resources can be attributed to the team that runs them.

## Keeping costs down

Answering from retrieved passages keeps prompts short. Questions with no relevant documentation are answered without calling the model. Answers are capped at 300 tokens. The model server keeps models loaded in memory for 24 hours so they are not reloaded for every request.
