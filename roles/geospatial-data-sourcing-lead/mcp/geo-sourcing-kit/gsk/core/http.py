"""Tiny HTTP layer. Every network function in gsk takes an injectable `fetch`
so tests never touch the network.

fetch(url) -> (status_code, text). It must not raise on HTTP error statuses;
it may raise on network failure.
"""
from __future__ import annotations

import json
import urllib.error
import urllib.request
from typing import Callable

USER_AGENT = "geo-sourcing-kit/0.1"
TIMEOUT_S = 30

Fetch = Callable[[str], "tuple[int, str]"]


def default_fetch(url: str) -> tuple[int, str]:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT,
                                               "Accept": "application/json, text/html;q=0.9, */*;q=0.5"})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT_S) as resp:
            charset = resp.headers.get_content_charset() or "utf-8"
            return resp.status, resp.read().decode(charset, errors="replace")
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace") if e.fp else ""
        return e.code, body


class FetchError(Exception):
    pass


def call(url: str, fetch: Fetch | None = None) -> tuple[int, str]:
    """Run fetch; turn network failures (DNS, timeout, reset) into FetchError."""
    try:
        return (fetch or default_fetch)(url)
    except FetchError:
        raise
    except Exception as e:  # urllib.error.URLError, TimeoutError, http.client errors
        raise FetchError(f"network error for {url}: {e}") from e


def get_json(url: str, fetch: Fetch | None = None):
    status, text = call(url, fetch)
    if status >= 400:
        raise FetchError(f"HTTP {status} for {url}: {text[:200]}")
    try:
        return json.loads(text) if text.strip() else None
    except json.JSONDecodeError as e:
        raise FetchError(f"not JSON from {url}: {e}") from e
