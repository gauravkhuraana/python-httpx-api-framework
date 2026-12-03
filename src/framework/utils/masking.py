"""Hide secrets before anything is written to logs or the Allure report."""

from __future__ import annotations

import re
from collections.abc import Mapping

import httpx

MASK = "***"

#: Header, query and JSON field names whose values are always hidden (case-insensitive).
SENSITIVE_NAMES = frozenset(
    {
        "authorization",
        "proxy-authorization",
        "cookie",
        "set-cookie",
        "x-api-key",
        "api_key",
        "apikey",
        "password",
        "client_secret",
        "access_token",
        "refresh_token",
        "token",
        "secret",
        "cvv",
        "cardnumber",
    }
)

_NAMES = "|".join(re.escape(n) for n in sorted(SENSITIVE_NAMES, key=len, reverse=True))
# "password": "abc"  -> "password": "***"
_JSON_FIELD = re.compile(rf'("(?:{_NAMES})"\s*:\s*)"[^"]*"', re.IGNORECASE)
# password=abc&x=1   -> password=***&x=1   (form bodies)
_FORM_FIELD = re.compile(rf"(?<![\w-])((?:{_NAMES})=)[^&\s]*", re.IGNORECASE)


def mask_headers(headers: Mapping[str, str]) -> dict[str, str]:
    """Copy of ``headers`` with sensitive values replaced by ``***``."""
    return {k: (MASK if k.lower() in SENSITIVE_NAMES else v) for k, v in headers.items()}


def mask_url(url: httpx.URL | str) -> str:
    """URL with sensitive query parameters (e.g. ``api_key``) hidden."""
    url = httpx.URL(str(url))
    if not url.query:
        return str(url)
    params = [(k, MASK if k.lower() in SENSITIVE_NAMES else v) for k, v in url.params.multi_items()]
    return str(url.copy_with(params=params))


def mask_text(text: str) -> str:
    """Hide sensitive fields in a JSON or form-encoded body."""
    return _FORM_FIELD.sub(rf"\1{MASK}", _JSON_FIELD.sub(rf'\1"{MASK}"', text))
