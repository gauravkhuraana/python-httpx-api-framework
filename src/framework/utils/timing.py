"""Response timing that also works for responses from ``httpx.MockTransport``."""

from __future__ import annotations

import httpx


def elapsed_ms(response: httpx.Response) -> float:
    """Milliseconds from sending the request to receiving the response.

    Returns 0 when httpx has no timing, e.g. for responses built by ``httpx.MockTransport``.
    """
    try:
        return response.elapsed.total_seconds() * 1000
    except RuntimeError:
        return 0.0
