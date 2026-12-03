# Use this framework for your own API

The framework ships wired to the **Bill Payment practice API** so it runs out of the box.
This guide shows what to **keep**, what to **delete** and what to **change** to point it at
your own REST API. It takes about 30–60 minutes for a first service and a few tests.

- [1. What is generic and what is sample code](#1-what-is-generic-and-what-is-sample-code)
- [2. Get a copy](#2-get-a-copy)
- [3. Point it at your API](#3-point-it-at-your-api)
- [4. Set up authentication](#4-set-up-authentication)
- [5. Response models from your OpenAPI spec](#5-response-models-from-your-openapi-spec)
- [6. Remove the sample code](#6-remove-the-sample-code)
- [7. Add your first service and test](#7-add-your-first-service-and-test)
- [8. Match your API's error format](#8-match-your-apis-error-format)
- [9. CI and secrets](#9-ci-and-secrets)
- [10. Checklist](#10-checklist)

## 1. What is generic and what is sample code

| Keep as is (generic) | Replace (Bill Payment sample) |
| --- | --- |
| `src/framework/api/client.py` (retries, logging, masking) | `src/framework/api/services/*_service.py` |
| `src/framework/api/auth.py` | `src/framework/api/models/_generated.py` and `specs/openapi.yaml` |
| `src/framework/api/base_service.py` | `src/framework/data/factories.py` |
| `src/framework/utils/` (assertions, masking, timing) | `tests/api/` (all test files and `conftest.py`) |
| `src/framework/config/settings.py` (only defaults change) | Service fixtures in the root `conftest.py` |
| `src/framework/secrets/` | URLs and demo credentials in `config/*.yaml` and `settings.py` |
| `tests/unit/` (tests of the framework itself) | `OPENAPI_URL` in `Makefile` |
| CI, Docker, Makefile, pre-commit | |

Rule of thumb: anything that mentions billers, bills, users, payments, files or `/simulate`
is sample code.

## 2. Get a copy

```bash
git clone https://github.com/gauravkhuraana/python-httpx-api-framework my-api-tests
cd my-api-tests
rm -rf .git && git init          # start your own history
uv sync
uv run pytest tests/unit         # framework works on your machine (no network needed)
```

Optional: rename the project in `pyproject.toml` (`name = "..."`). The Python package can stay
`framework`; renaming it means updating every `from framework...` import.

## 3. Point it at your API

Edit `config/dev.yaml` (and `stage.yaml`, `prod.yaml` if you have those environments):

```yaml
api_base_url: https://api.your-company.com
max_response_time_ms: 2000
auth_method: bearer          # api_key | bearer | basic | oauth2
api_key_header: X-API-Key    # only for api_key auth
oauth_token_url: /oauth/token  # only for oauth2 auth; can be a full URL
retry:
  max_attempts: 3
  retry_on_status: [429, 502, 503, 504]
```

Then in `src/framework/config/settings.py` change the default `api_base_url` to your URL and
**replace the demo credentials with empty strings** (`api_key: str = ""` and so on). Real
credentials never go in code or YAML: see the next step.

## 4. Set up authentication

Put credentials in a `.env` file (copy `.env.example`; `.env` is git-ignored) or in
environment variables:

```bash
AUTH_METHOD=oauth2
OAUTH_CLIENT_ID=my-client
OAUTH_CLIENT_SECRET=...
```

| Your API uses | Set | Notes |
| --- | --- | --- |
| API key in a header | `AUTH_METHOD=api_key`, `API_KEY`, `API_KEY_HEADER` | e.g. `API_KEY_HEADER=Ocp-Apim-Subscription-Key` |
| Fixed bearer token / JWT | `AUTH_METHOD=bearer`, `BEARER_TOKEN` | |
| Username + password | `AUTH_METHOD=basic`, `BASIC_AUTH_USERNAME`, `BASIC_AUTH_PASSWORD` | |
| OAuth2 client credentials | `AUTH_METHOD=oauth2`, `OAUTH_CLIENT_ID`, `OAUTH_CLIENT_SECRET`, `OAUTH_TOKEN_URL` | Token is cached and refreshed |
| Something else (e.g. signed requests, a token from a login call) | Write a new class in `api/auth.py` | See below |

A custom auth strategy is any class with an `apply` method. Mark secret fields
`field(repr=False)` so they never show up in logs or reports:

```python
@dataclass
class TenantTokenAuth:
    tenant_id: str
    token: str = field(repr=False)

    async def apply(self, request: httpx.Request, client: httpx.AsyncClient) -> None:
        request.headers["Authorization"] = f"Bearer {self.token}"
        request.headers["X-Tenant-Id"] = self.tenant_id
```

Then return it from the `auth` fixture in the root `conftest.py`.

If your API uses other secret header or field names, add them to `SENSITIVE_NAMES` in
`src/framework/utils/masking.py` so they are masked as `***` in the Allure report.

## 5. Response models from your OpenAPI spec

If your API has an OpenAPI (Swagger) spec, set `OPENAPI_URL` in the `Makefile`, then:

```bash
make fetch-spec    # saves it to specs/openapi.yaml
make gen-models    # writes src/framework/api/models/_generated.py
```

Check which models you got with `grep "^class " src/framework/api/models/_generated.py`.
If your spec is a local file, copy it to `specs/openapi.yaml` and run only `make gen-models`.
For a JSON spec, change `OPENAPI_FILE` to `specs/openapi.json`.

**No spec?** Delete `_generated.py` and `specs/`, and write the models you need by hand in
`src/framework/api/models/__init__.py`:

```python
from pydantic import BaseModel


class Order(BaseModel):
    id: str
    status: str
    total: float


class OrderResponse(BaseModel):
    data: Order
```

## 6. Remove the sample code

Delete the Bill Payment services, data and tests:

```bash
rm src/framework/api/services/{billers,bills,payments,payment_methods,files,users,simulate}_service.py
rm tests/api/test_*.py
```

Keep `health_service.py` and `auth_service.py` only if your API has `/health` or
`/oauth/token`; otherwise delete them too.

Then tidy the files that referred to them:

| File | What to change |
| --- | --- |
| `src/framework/api/services/__init__.py` | Remove the deleted imports and their names in `__all__` |
| `conftest.py` (root) | Remove the fixtures for deleted services (`billers_service`, ...) and their imports |
| `tests/api/conftest.py` | Remove `created_user`, `created_biller`, `created_bill`, `created_upi_method`; keep the file for your own data fixtures |
| `src/framework/data/factories.py` + `data/__init__.py` | Replace the factories with ones for your request bodies. Change `Faker("en_IN")` to your locale |
| `README.md` | Update the first paragraph, the test examples and the project layout |

Check nothing still points at deleted code:

```bash
uv run ruff check . && uv run mypy src && uv run pytest tests/unit
```

## 7. Add your first service and test

**Service**: one class per API resource, in `src/framework/api/services/orders_service.py`:

```python
from typing import Any

import httpx

from ..base_service import BaseService


class OrdersService(BaseService):
    base_path = "/v1/orders"

    async def list(self, **filters: Any) -> httpx.Response:
        return await self._client.get(self.base_path, params=self._drop_none(**filters))

    async def get(self, order_id: str) -> httpx.Response:
        return await self._client.get(f"{self.base_path}/{order_id}")

    async def create(self, payload: dict[str, Any]) -> httpx.Response:
        return await self._client.post(self.base_path, json=payload)

    async def delete(self, order_id: str) -> httpx.Response:
        return await self._client.delete(f"{self.base_path}/{order_id}")
```

Export it in `services/__init__.py` and add a fixture in the root `conftest.py`:

```python
@pytest.fixture
def orders_service(api_client: AsyncApiClient) -> OrdersService:
    return OrdersService(api_client)
```

**Data fixture** that cleans up after itself, in `tests/api/conftest.py`:

```python
@pytest.fixture
async def created_order(orders_service: OrdersService) -> AsyncIterator[dict[str, Any]]:
    resp = await orders_service.create(OrderFactory.build())
    assert_status(resp, 201)
    order = resp.json()["data"]
    yield order
    await orders_service.delete(order["id"])  # runs even if the test fails
```

**Test**, in `tests/api/test_orders.py`:

```python
import pytest

from framework.api.models import OrderResponse
from framework.utils import assert_matches_model, assert_status


@pytest.mark.smoke
async def test_get_order(orders_service, created_order):
    resp = await orders_service.get(created_order["id"])

    assert_status(resp, 200)
    assert_matches_model(resp, OrderResponse)
```

Run it: `uv run pytest tests/api -k orders`.

## 8. Match your API's error format

`assert_error` in `src/framework/utils/assertions.py` expects the practice API's error body:

```json
{ "success": false, "error": { "code": "NOT_FOUND", "message": "..." } }
```

If your API returns something else, change the two lines that read the body. For example,
for [RFC 9457 problem details](https://www.rfc-editor.org/rfc/rfc9457)
(`{"type": ..., "title": ..., "status": 404}`):

```python
    body = resp.json()
    error: dict[str, Any] = body
    if code is not None:
        assert error.get("title") == code, f"{_describe(resp)}: expected {code}, got {error}"
```

Then update the matching cases in `tests/unit/test_assertions.py`.

Also check these practice-API habits in your own tests: responses wrapped in `{"data": ...}`,
pagination in `meta.pagination`, and money as `{"value", "currency"}`. If your API differs,
read `resp.json()` accordingly.

## 9. CI and secrets

`.github/workflows/ci.yml` works as is. For real credentials, add them as
**repository secrets** (Settings → Secrets and variables → Actions) and pass them to the
"Run API tests" step:

```yaml
      - name: Run API tests
        env:
          AUTH_METHOD: oauth2
          OAUTH_CLIENT_ID: ${{ vars.OAUTH_CLIENT_ID }}
          OAUTH_CLIENT_SECRET: ${{ secrets.OAUTH_CLIENT_SECRET }}
        run: uv run pytest tests/api -m "$MARKERS" -n auto --reruns 1
```

Or use Azure Key Vault: see [Configuration](../README.md#configuration) in the README.

If your API is not reachable from GitHub's hosted runners (internal network), run the job on a
self-hosted runner (`runs-on: self-hosted`). The `publish-allure.yml` workflow is optional;
delete it if you don't want the report on GitHub Pages.

## 10. Checklist

- [ ] `config/*.yaml`: your `api_base_url`, `auth_method`, timeouts
- [ ] `settings.py`: your default URL; demo credentials replaced with empty strings
- [ ] `.env` (local) and repository secrets (CI) hold the real credentials
- [ ] `Makefile`: your `OPENAPI_URL`; models regenerated, or written by hand
- [ ] Sample services, factories and tests deleted; imports and fixtures tidied
- [ ] `assert_error` matches your error body
- [ ] Extra secret names added to `SENSITIVE_NAMES`
- [ ] `uv run ruff check . && uv run mypy src && uv run pytest -n auto` passes
- [ ] README updated for your project
