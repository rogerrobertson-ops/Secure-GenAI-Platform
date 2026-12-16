# Running in production on AWS

The repository runs end to end on a local K3s cluster. The same design maps onto AWS as follows.

## Kubernetes

Amazon EKS with Karpenter for node provisioning: a general node pool for the API, monitoring and policy engine, and a GPU node pool (for example g6 instances) for the model server, scaled to zero when idle. EKS Pod Identity gives each workload its own IAM role without stored keys.

## Model serving

vLLM on the GPU nodes, serving open-weight models through the same OpenAI-compatible API the RAG API already uses, so no code changes are needed. Alternatively, a model gateway can route to a managed service such as Amazon Bedrock while keeping guardrails, budgets and chargeback in the platform.

## Data

Amazon RDS or Aurora PostgreSQL with the pgvector extension replaces the in-cluster database, with encryption at rest, automated backups and Multi-AZ. Knowledge documents come from S3.

## Secrets and access

AWS Secrets Manager holds database credentials and team key hashes, synced into the cluster by the External Secrets Operator. The API is exposed through an Application Load Balancer with TLS, behind AWS WAF.

## Observability

The same Prometheus metrics and dashboards, with long-term storage in Amazon Managed Service for Prometheus or Grafana Mimir.
