# Local workflow: make up  (cluster + image + platform), then make verify and make evals.
SHELL := /bin/bash
TAG ?= local
export RAG_API_TAG := $(TAG)

.PHONY: help test policy-test lint cluster image bootstrap up verify evals forward clean

help: ## Show targets
	@grep -E '^[a-z-]+:.*## ' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  %-12s %s\n", $$1, $$2}'

test: ## Unit tests for the RAG API
	cd services/rag-api && python -m pytest -q

policy-test: ## Test the Kyverno policies with the Kyverno CLI
	kyverno test policy-tests/

lint: ## yamllint and shellcheck
	yamllint . && shellcheck -x scripts/*.sh

cluster: ## Create the k3d cluster
	./scripts/create-cluster.sh

image: ## Build the RAG API image and load it into k3d
	./scripts/build-image.sh $(TAG)

bootstrap: ## Install Argo CD, create secrets, deploy the platform (REVISION=main)
	./scripts/bootstrap.sh

up: cluster image bootstrap ## Cluster, image and platform in one go

verify: ## End-to-end checks against the running platform
	./scripts/verify.sh

evals: ## Run the evaluation set (needs: kubectl -n genai port-forward svc/rag-api 18080:8080)
	python3 scripts/run-evals.py

forward: ## Port-forward the API (8080), Grafana (3000) and Argo CD (8081)
	kubectl -n genai port-forward svc/rag-api 8080:8080 & \
	kubectl -n monitoring port-forward svc/kps-grafana 3000:80 & \
	kubectl -n argocd port-forward svc/argocd-server 8081:80 & \
	wait

clean: ## Delete the k3d cluster
	k3d cluster delete genai-platform
