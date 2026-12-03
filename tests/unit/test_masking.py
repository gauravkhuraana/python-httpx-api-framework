"""Secrets must never reach logs or reports."""

from __future__ import annotations

import pytest

from framework.api import ApiKeyAuth, BasicAuth, BearerAuth, OAuth2ClientCredentialsAuth
from framework.utils import mask_headers, mask_text, mask_url


def test_sensitive_headers_are_masked() -> None:
    masked = mask_headers(
        {"Authorization": "Bearer abc", "X-API-Key": "k", "Accept": "application/json"}
    )

    assert masked == {"Authorization": "***", "X-API-Key": "***", "Accept": "application/json"}


def test_api_key_in_query_is_masked() -> None:
    assert mask_url("https://api.test/me?api_key=secret&page=2") == (
        "https://api.test/me?api_key=%2A%2A%2A&page=2"
    )


def test_url_without_query_is_unchanged() -> None:
    assert mask_url("https://api.test/me") == "https://api.test/me"


@pytest.mark.parametrize(
    ("body", "expected"),
    [
        ('{"password": "p@ss", "email": "a@b.c"}', '{"password": "***", "email": "a@b.c"}'),
        ('{"client_secret":"s"}', '{"client_secret":"***"}'),
        (
            "grant_type=client_credentials&client_secret=s3&client_id=demo",
            "grant_type=client_credentials&client_secret=***&client_id=demo",
        ),
        (
            '{"access_token": "abc", "expires_in": 3600}',
            '{"access_token": "***", "expires_in": 3600}',
        ),
    ],
    ids=["json-password", "json-compact", "form-body", "token-response"],
)
def test_sensitive_body_fields_are_masked(body: str, expected: str) -> None:
    assert mask_text(body) == expected


def test_similar_field_names_are_not_masked() -> None:
    body = '{"passwordHint": "pet name", "token_type": "Bearer"}'

    assert mask_text(body) == body


def test_auth_objects_do_not_print_secrets() -> None:
    printed = repr(
        [
            ApiKeyAuth("k-secret"),
            BearerAuth("t-secret"),
            BasicAuth("demo", "p-secret"),
            OAuth2ClientCredentialsAuth("id", "c-secret", access_token="a-secret"),
        ]
    )

    assert "-secret" not in printed, printed
