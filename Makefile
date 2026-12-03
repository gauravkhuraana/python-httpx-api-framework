# Shortcuts for common commands. Run `make help` to list them.
# On Windows use Git Bash, or copy the command after the target name into PowerShell.

APP_ENV ?= dev
export APP_ENV

OPENAPI_URL = https://gauravkhurana.com/practise-api/openapi.yaml
OPENAPI_FILE = specs/openapi.yaml

.PHONY: help install lint format typecheck test smoke unit report fetch-spec gen-models docker-test clean

help:
	@echo "install      Install dependencies"
	@echo "lint         ruff check + format check + mypy"
	@echo "format       Auto-fix lint issues and format code"
	@echo "typecheck    mypy --strict on src/"
	@echo "test         All tests in parallel        (APP_ENV=stage to change)"
	@echo "smoke        Smoke tests only"
	@echo "unit         Framework unit tests (no network)"
	@echo "report       Open the Allure report (needs the Allure CLI)"
	@echo "fetch-spec   Download the latest OpenAPI spec into specs/"
	@echo "gen-models   Regenerate Pydantic models from specs/openapi.yaml"
	@echo "docker-test  Run smoke tests inside Docker"
	@echo "clean        Delete reports and caches"

install:
	uv sync

lint:
	uv run ruff check .
	uv run ruff format --check .
	uv run mypy src

format:
	uv run ruff check --fix .
	uv run ruff format .

typecheck:
	uv run mypy src

test:
	uv run pytest -n auto

smoke:
	uv run pytest -m smoke -n auto

unit:
	uv run pytest tests/unit

report:
	allure serve reports/allure-results

fetch-spec:
	curl -fsSL $(OPENAPI_URL) -o $(OPENAPI_FILE)

gen-models:
	uv run datamodel-codegen \
		--input $(OPENAPI_FILE) \
		--input-file-type openapi \
		--output src/framework/api/models/_generated.py \
		--output-model-type pydantic_v2.BaseModel \
		--target-python-version 3.12 \
		--use-standard-collections \
		--use-union-operator \
		--use-schema-description \
		--field-constraints \
		--use-double-quotes

docker-test:
	docker compose -f docker/docker-compose.yml run --rm --build tests

clean:
	rm -rf reports .pytest_cache .mypy_cache .ruff_cache
