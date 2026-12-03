# Python httpx API Test Framework

A small, readable framework for **API test automation** in Python, run with **pytest**.
It tests the [Bill Payment practice API](https://gauravkhurana.com/practise-api/) out of
the box, and works for any REST API once you change the config.

> **Using it for your own API?** Follow
> **[docs/USING-FOR-YOUR-API.md](docs/USING-FOR-YOUR-API.md)**: what to keep, what to delete,
> what to change, and a checklist.

| What | Tool |
| --- | --- |
| HTTP client | [httpx](https://www.python-httpx.org/) (async, HTTP/2) + tenacity (retries) |
| Test runner | pytest, pytest-asyncio, pytest-xdist (parallel), pytest-rerunfailures |
| Response models | Pydantic v2, generated from the OpenAPI spec |
| Config | pydantic-settings: YAML per environment + `.env` + env vars |
| Test data | Faker |
| Reports | pytest-html, Allure |
| Quality | ruff (lint + format), mypy `--strict`, pre-commit |
| Package manager | [uv](https://docs.astral.sh/uv/) |

## Quick start

```bash
# 1. Install uv (once):  winget install --id astral-sh.uv   |   brew install uv
# 2. Install dependencies
uv sync
# 3. Run the tests in parallel
uv run pytest -n auto
```

Results: open `reports/pytest-report.html`. No `.env` is needed to start: the defaults point
at the public practice API and its demo credentials. Copy `.env.example` to `.env` when you
want to change something.

## Use it for your own API

The Bill Payment services, models, test data and tests are **sample code**. The client, auth,
assertions, config, CI and Docker are **generic** and stay as they are. In short:

1. Set your `api_base_url` and `auth_method` in `config/*.yaml`, and put real credentials
   in `.env` or environment variables (never in code).
2. Generate models from your OpenAPI spec (`make fetch-spec gen-models`), or write them by hand.
3. Delete the sample services in `api/services/`, the tests in `tests/api/`, and their fixtures.
4. Add one service class per resource, a data fixture that cleans up, and your tests.
5. Adjust `assert_error` if your API's error body looks different.

The full step-by-step guide, with the exact files and code, is in
**[docs/USING-FOR-YOUR-API.md](docs/USING-FOR-YOUR-API.md)**.

## Running a subset

```bash
uv run pytest -m smoke                 # critical checks (run on every PR)
uv run pytest tests/unit               # framework unit tests, no network (-m unit)
uv run pytest tests/api -n auto        # tests against the real API (-m api)
uv run pytest -m contract              # response shape vs. OpenAPI models
uv run pytest -m negative              # invalid input, auth, not-found
uv run pytest -m "not slow"            # skip long-running tests
uv run pytest -k billers               # by test name
uv run pytest --reruns 2               # retry failed tests
AUTH_METHOD=basic uv run pytest -m smoke   # run with another auth method
```

| Marker | Meaning |
| --- | --- |
| `smoke` | Critical checks, run on every PR |
| `regression` | Create/update/delete flows, run nightly |
| `contract` | Response validated against the generated Pydantic models |
| `negative` | Invalid input, missing auth, unknown IDs |
| `resilience` | Retries, timeouts, flaky and malformed responses |
| `slow` | Long-running tests |
| `api` / `unit` | Added automatically from the folder name |

## Project layout

```
config/                     dev.yaml, stage.yaml, prod.yaml
specs/openapi.yaml          the API contract the models are generated from
src/framework/
  config/settings.py        all settings in one typed class
  api/client.py             AsyncApiClient: auth, retries, request IDs, Allure logging
  api/auth.py               ApiKeyAuth, BearerAuth, BasicAuth, OAuth2ClientCredentialsAuth
  api/base_service.py       BaseService
  api/services/             one class per API resource (billers, users, bills, ...)
  api/models/               Pydantic models generated from the OpenAPI spec
  data/factories.py         Faker-based request bodies
  utils/assertions.py       assert_status, assert_error, assert_matches_model, assert_response_time
  utils/masking.py          hides secrets in logs and reports
  secrets/                  optional Azure Key Vault lookup
tests/
  api/                      tests against the real API (+ data fixtures in conftest.py)
  unit/                     tests of the framework itself, using httpx.MockTransport
conftest.py                 shared fixtures: settings, auth, api_client, *_service
```

How a test flows:

```
test -> fixture (billers_service) -> BillersService -> AsyncApiClient -> httpx -> API
```

## Writing tests

Ask for a service fixture, call it, and check the response with the helpers:

```python
from framework.api.models import BillersListResponse
from framework.utils import assert_matches_model, assert_status


async def test_list_billers(billers_service):
    resp = await billers_service.list(limit=5)

    assert_status(resp, 200)
    body = assert_matches_model(resp, BillersListResponse)  # fails if the shape is wrong
    assert len(body.data) <= 5
```

Tests are plain `async def`; no decorator is needed (`asyncio_mode = "auto"`).

| Helper | Checks |
| --- | --- |
| `assert_status(resp, 200)` | Status code; the message shows method, path and body |
| `assert_error(resp, 404, "NOT_FOUND")` | Status, `success: false` and `error.code`; returns the error |
| `assert_matches_model(resp, Model)` | Body matches a Pydantic model; returns the parsed model |
| `assert_response_time(resp, 2000)` | Response arrived within the limit (ms) |

**Test data that cleans up after itself**: use `created_user`, `created_biller`,
`created_bill` or `created_upi_method` from `tests/api/conftest.py`. Each one creates a
record before the test and deletes it afterwards, even when the test fails. Every test makes
its own data, so the suite is safe to run in parallel.

**Client options**: `api_client` (and every `get`/`post`/... call on it) accepts these
on top of the normal httpx arguments:

```python
await client.get("/v1/simulate/status/503", retry=False)  # no retries
await client.get("/v1/billers", expected_status=200)  # raise if not 200
await client.get("/v1/simulate/delay/3000", timeout=1.0)  # per-request timeout
```

**New API resource**: add a class in `api/services/` that extends `BaseService`, export it
in `services/__init__.py`, and add a fixture in `conftest.py`.

## Authentication

The `api_client` fixture uses the method in `AUTH_METHOD` (`api_key` by default):

| `AUTH_METHOD` | Class | Sends |
| --- | --- | --- |
| `api_key` | `ApiKeyAuth` | `X-API-Key: <key>` |
| `bearer` | `BearerAuth` | `Authorization: Bearer <token>` |
| `basic` | `BasicAuth` | `Authorization: Basic <base64>` |
| `oauth2` | `OAuth2ClientCredentialsAuth` | Fetches a token once, reuses it, refreshes before it expires |

Use `anonymous_client` for tests that must run without credentials.
Secrets are masked (`***`) in logs and in the Allure report: `Authorization`, `X-API-Key`,
cookies, and `password` / `token` / `client_secret` fields in bodies and query strings.

## Configuration

`APP_ENV` picks the YAML file (default `dev`). A value is taken from the first place that
has it:

1. Environment variable, e.g. `API_TIMEOUT_S=60`
2. `.env` file
3. `config/<APP_ENV>.yaml`
4. Default in `src/framework/config/settings.py`

```bash
APP_ENV=stage uv run pytest -m smoke
```

**Azure Key Vault (optional)**: run `uv sync --extra keyvault`, then set `USE_KEYVAULT=true`
and `KEYVAULT_NAME`. Secrets are read as `<env>-<name>`, e.g. `dev-api-key`, using
`az login` locally or GitHub OIDC in CI. If Key Vault is off or a secret is missing, the
value from settings is used.

## API models

`src/framework/api/models/_generated.py` is generated from `specs/openapi.yaml`.
When the API changes:

```bash
make fetch-spec   # download the latest spec
make gen-models   # regenerate the models
```

Commit both files: the diff of `specs/openapi.yaml` shows exactly what changed in the API.

## Reports

- **pytest-html**: `reports/pytest-report.html`, created on every run.
- **Allure**: results go to `reports/allure-results`. View them with
  `allure serve reports/allure-results` (needs the [Allure CLI](https://allurereport.org/docs/install/)),
  or with Docker: `docker compose -f docker/docker-compose.yml up allure` and open
  http://localhost:5050. Each API call is attached with headers, body and time taken.

## Code quality

```bash
uv run ruff check .          # lint
uv run ruff format .         # format
uv run mypy src              # strict type check
uv run pre-commit install    # run ruff on every commit
```

`make help` lists shortcuts for all of these.

## Docker

```bash
docker compose -f docker/docker-compose.yml run --rm --build tests
```

Runs the smoke tests in a small `python:3.12-slim` image. Reports land in `reports/`.

## CI (GitHub Actions)

- `.github/workflows/ci.yml`: lint + type check and offline unit tests, then API tests.
  Runs on push and PR (smoke), nightly (all tests) and manually (choose markers and
  environment). Uploads the Allure results and HTML report as artifacts.
- `.github/workflows/publish-allure.yml`: after CI on `main`, publishes the Allure report
  to GitHub Pages. Enable it in **Settings > Pages > Source: gh-pages branch**.

To use Key Vault in CI, set repo variables `AZURE_CLIENT_ID`, `AZURE_TENANT_ID`,
`AZURE_SUBSCRIPTION_ID` and `KEYVAULT_NAME`.

## How this was built

The framework was generated with an AI coding agent from the prompt in
[`PROMPT.md`](PROMPT.md), then reviewed and run. Reuse the prompt for your own API.
