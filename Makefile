# Every directory in services/ is a service whose Dockerfile has lint, test and runtime stages.
# Limit a target to some services with: make test SERVICES=epoch-service
SERVICES ?= $(notdir $(wildcard services/*))
TAG      ?= sha-$(shell git rev-parse --short HEAD 2>/dev/null || echo dev)

# The integration tests use their own project and random host ports,
# so they can run while the "make up" environment is running.
TEST_COMPOSE = EPOCH_PORT=0 NOW_PORT=0 docker compose -p integration-test --profile test

.DEFAULT_GOAL := help
.PHONY: help up down logs lint format test build integration-test publish ci

help: ## Show this help
	@grep -E '^[a-z-]+:.*##' $(MAKEFILE_LIST) | awk -F ':.*## ' '{printf "%-18s %s\n", $$1, $$2}'

up: ## Build and start both services, and wait until they are healthy
	docker compose up --build --detach --wait
	@echo "Ready. Try: curl http://localhost:8080/now"

down: ## Stop the services
	docker compose down

logs: ## Follow the logs of the services
	docker compose logs --follow

lint: ## Verify formatting
	@set -e; for s in $(SERVICES); do docker build --progress=plain --target lint services/$$s; done

format: ## Fix formatting
	docker run --rm -v "$(CURDIR)":/repo -w /repo ghcr.io/astral-sh/ruff:0.17.8 format services/epoch-service tests/integration
	docker run --rm -u "$$(id -u):$$(id -g)" -e GRADLE_USER_HOME=/tmp/gradle \
		-v "$(CURDIR)/services/now-time-service":/src -w /src eclipse-temurin:21-jdk ./gradlew --no-daemon spotlessApply

test: ## Run unit tests
	@set -e; for s in $(SERVICES); do docker build --progress=plain --target test services/$$s; done

build: ## Build the Docker images
	@set -e; for s in $(SERVICES); do docker build --target runtime --tag $$s:$(TAG) services/$$s; done

integration-test: ## Start both services, test them together, and clean up
	@$(TEST_COMPOSE) build && $(TEST_COMPOSE) run --rm integration-tests; status=$$?; \
	[ $$status -eq 0 ] || $(TEST_COMPOSE) logs; \
	$(TEST_COMPOSE) down; exit $$status

publish: build ## Simulate publishing: push the images to a temporary local registry
	@./scripts/publish.sh $(TAG) $(SERVICES)

ci: lint test build integration-test ## Run everything the pull request pipeline runs
