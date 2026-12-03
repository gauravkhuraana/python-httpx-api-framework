# Prompt: Python API Automation Framework (httpx + pytest)

Paste the prompt below into Claude Code, GitHub Copilot (agent mode) or any coding agent,
inside an empty repository.

```
You are a senior SDET. Create a modern, readable, production-ready API automation framework
in Python, in this empty repository. API testing only: no UI, no browser, no Playwright.

Target API (sample under test): the Bill Payment practice API
https://gauravkhurana.com/practise-api/ (use its OpenAPI spec and demo credentials).
Keep the API base URL and credentials in config, so the framework works for any REST API.

✅ Tech stack
• Python 3.12+, managed with uv (pyproject.toml + uv.lock), src/ layout
• pytest as the runner, with pytest-asyncio (asyncio_mode = "auto"), pytest-xdist (parallel),
  pytest-rerunfailures
• httpx (AsyncClient, HTTP/2) for every HTTP call, tenacity for retries
• Pydantic v2 for request/response models; pydantic-settings for config
• Faker for test data
• Reports: pytest-html (self-contained) and Allure
• Quality: ruff (lint + format), mypy --strict on src/, pre-commit

✅ Core API layer (src/framework/api/)
• AsyncApiClient wrapping httpx.AsyncClient:
  - base URL, timeout and default headers from settings
  - an X-Request-Id header on every request
  - retries on network errors and on configurable status codes (e.g. 429, 502, 503, 504)
    with exponential backoff; when retries run out, return the real last response
  - optional expected_status argument that fails with method, URL, status and the
    first 500 chars of the body
  - logs every call and attaches request + response to Allure (mask Authorization,
    API keys, passwords and tokens in logs and reports)
  - async context manager; get/post/put/patch/delete/head helpers
• Pluggable auth strategies: ApiKeyAuth, BearerAuth, BasicAuth, and
  OAuth2ClientCredentialsAuth that caches the token and refreshes it on expiry
• BaseService + one service class per API resource (Service Object pattern). Tests never
  build URLs; they call service methods.
• Pydantic response models generated from the OpenAPI spec with datamodel-code-generator,
  with a make/uv command to regenerate them

✅ Configuration
• config/dev.yaml, stage.yaml, prod.yaml selected by APP_ENV (default dev)
• Precedence: environment variable > .env > YAML > code default
• .env.example with every setting documented; never commit .env or real secrets
• Optional secrets provider (e.g. Azure Key Vault) switched on by a setting, falling back to config

✅ Fixtures (conftest.py)
• settings, api_client (one per test, closed after), one fixture per service
• Data fixtures that create a resource and always delete it afterwards (yield + cleanup),
  even when the test fails
• Markers: smoke, regression, contract, negative, slow; --strict-markers on

✅ Tests to include (tests/)
• Health check (smoke)
• Auth: valid credentials, missing/invalid key or token returns 401/403
• Full CRUD for one resource: create → get → update → list contains it → delete → get returns 404
• Schema/contract check: validate responses against the Pydantic models
• Negative tests: missing required fields, wrong types, boundary values → 400/422 with a
  useful error body
• Pagination and filtering for a list endpoint
• Response time assertion with a threshold from config
• Data-driven test with pytest.mark.parametrize
• Unit tests for the client itself using httpx.MockTransport (retry, expected_status, masking)
  so they run without the network
• Every test is independent and safe to run in parallel (-n auto)

✅ CI/CD and tooling
• GitHub Actions: lint + type check job, then API tests; runs on push, PR, nightly
  (smoke + regression) and manual dispatch with marker and environment inputs
• Upload Allure results and the HTML report as artifacts; optional workflow to publish the
  Allure report to GitHub Pages
• Use current major versions of every action (Node 24 based, e.g. actions/checkout@v5+,
  astral-sh/setup-uv)
• Dockerfile (python slim + uv) and docker-compose with a tests service and an Allure service
• Makefile shortcuts: install, test, smoke, lint, format, typecheck, report, gen-models
• .gitignore, .dockerignore, .python-version, .pre-commit-config.yaml

✅ Documentation
README.md with: quick start in 3 commands, project layout tree, how a test flows
(test → fixture → service → client → API), how to add a new resource/service and a new test,
running subsets by marker/keyword, config precedence, reports, Docker, CI, code quality.

✅ Rules
• Keep it small and readable: no abstraction that one test file cannot explain
• Type hints everywhere; short docstrings on public classes
• No sleeps; no hard-coded URLs, credentials or IDs in tests
• Do not invent endpoints: read the OpenAPI spec first and only use endpoints it defines

✅ Definition of done (run these and show me the output)
1. uv sync
2. uv run ruff check . && uv run ruff format --check . && uv run mypy src
3. uv run pytest -m smoke -n auto        (all pass)
4. uv run pytest -n auto                 (all pass, or failures explained)
5. reports/pytest-report.html and reports/allure-results/ exist

Work in small steps: first show me the folder structure and the list of tests you will
write, then build it.
```
