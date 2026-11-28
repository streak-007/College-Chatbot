"""Thin httpx REST client for Supabase PostgREST and RPC endpoints."""

from __future__ import annotations

import logging
import random
import time
from collections.abc import Callable, Mapping
from typing import Any

import httpx

logger = logging.getLogger(__name__)

_NON_BROWSER_UA = "jcet-faq-chatbot/1.0 httpx"
_MAX_TIMEOUT_S = 8.0
_MAX_RETRIES = 2
_HTTP_BAD_REQUEST = 400
_HTTP_TOO_MANY = 429
_HTTP_SERVER_ERROR = 500
_RETRY_STATUSES = frozenset({429, 500, 502, 503, 504})


class SupabaseError(RuntimeError):
    """Base typed error for Supabase REST operations (never includes API keys)."""


class AuthError(SupabaseError):
    """Raised on 401/403 authentication or authorization failures."""


class QuotaError(SupabaseError):
    """Raised on 429 rate-limit/quota exhaustion."""


class UnavailableError(SupabaseError):
    """Raised on 5xx, timeout, or network connectivity failures."""


class BadRequestError(SupabaseError):
    """Raised on 4xx client/constraint/schema errors."""


def _map_status_error(status_code: int) -> SupabaseError:
    if status_code in (401, 403):
        return AuthError(f"Supabase auth error (HTTP {status_code})")
    if status_code == _HTTP_TOO_MANY:
        return QuotaError("Supabase rate limit exceeded (HTTP 429)")
    if status_code >= _HTTP_SERVER_ERROR:
        return UnavailableError(f"Supabase unavailable (HTTP {status_code})")
    return BadRequestError(f"Supabase request rejected (HTTP {status_code})")


class SupabaseRestClient:
    """Thin httpx wrapper sending keys exclusively via the `apikey` header."""

    def __init__(
        self,
        base_url: str,
        api_key: str,
        *,
        timeout: float = 8.0,
        transport: httpx.BaseTransport | None = None,
        sleep_fn: Callable[[float], None] | None = None,
    ) -> None:
        if not base_url:
            raise ValueError("base_url must not be empty")
        if not api_key:
            raise ValueError("api_key must not be empty")
        self._base_url = base_url.rstrip("/")
        self._api_key = api_key
        self._timeout = min(timeout, _MAX_TIMEOUT_S)
        self._max_retries = _MAX_RETRIES
        self._sleep = sleep_fn or time.sleep
        self._client = httpx.Client(
            base_url=self._base_url,
            timeout=self._timeout,
            transport=transport,
            headers={
                "apikey": self._api_key,
                "User-Agent": _NON_BROWSER_UA,
                "Accept": "application/json",
            },
        )

    def close(self) -> None:
        """Close the underlying httpx client."""
        self._client.close()

    def _request(
        self,
        method: str,
        path: str,
        *,
        params: Mapping[str, str] | None = None,
        json_body: Any = None,
        extra_headers: Mapping[str, str] | None = None,
    ) -> Any:
        headers = dict(extra_headers) if extra_headers else {}
        last_exc: SupabaseError | None = None

        for attempt in range(self._max_retries + 1):
            try:
                resp = self._client.request(
                    method,
                    path,
                    params=params,
                    json=json_body,
                    headers=headers,
                )
            except httpx.HTTPError as exc:
                last_exc = UnavailableError(f"Supabase transport error: {type(exc).__name__}")
                if attempt < self._max_retries:
                    self._backoff(attempt)
                    continue
                raise last_exc from exc

            if resp.status_code < _HTTP_BAD_REQUEST:
                if not resp.content:
                    return None
                return resp.json()

            err = _map_status_error(resp.status_code)
            if resp.status_code in _RETRY_STATUSES and attempt < self._max_retries:
                last_exc = err
                self._backoff(attempt)
                continue
            raise err

        if last_exc is not None:
            raise last_exc
        raise UnavailableError("Supabase request failed")

    def _backoff(self, attempt: int) -> None:
        base = 0.1 * (2**attempt)
        jitter = random.uniform(0.0, 0.05)  # noqa: S311
        self._sleep(base + jitter)

    def select(
        self,
        table: str,
        *,
        params: Mapping[str, str] | None = None,
        extra_headers: Mapping[str, str] | None = None,
    ) -> list[dict[str, Any]]:
        """Query rows from a PostgREST table using parameterized filters."""
        data = self._request("GET", f"/rest/v1/{table}", params=params, extra_headers=extra_headers)
        return list(data) if isinstance(data, list) else []

    def insert(
        self,
        table: str,
        rows: dict[str, Any] | list[dict[str, Any]],
        *,
        prefer: str = "return=representation",
    ) -> list[dict[str, Any]]:
        """Insert one or more rows into a PostgREST table."""
        data = self._request(
            "POST",
            f"/rest/v1/{table}",
            json_body=rows,
            extra_headers={"Prefer": prefer},
        )
        return list(data) if isinstance(data, list) else []

    def upsert(
        self,
        table: str,
        rows: dict[str, Any] | list[dict[str, Any]],
        *,
        on_conflict: str,
    ) -> list[dict[str, Any]]:
        """Upsert rows into a PostgREST table by conflict column."""
        data = self._request(
            "POST",
            f"/rest/v1/{table}",
            params={"on_conflict": on_conflict},
            json_body=rows,
            extra_headers={"Prefer": "resolution=merge-duplicates,return=representation"},
        )
        return list(data) if isinstance(data, list) else []

    def patch(
        self,
        table: str,
        values: dict[str, Any],
        *,
        params: Mapping[str, str],
    ) -> list[dict[str, Any]]:
        """Update rows matching PostgREST filter params."""
        data = self._request(
            "PATCH",
            f"/rest/v1/{table}",
            params=params,
            json_body=values,
            extra_headers={"Prefer": "return=representation"},
        )
        return list(data) if isinstance(data, list) else []

    def delete(
        self,
        table: str,
        *,
        params: Mapping[str, str],
    ) -> list[dict[str, Any]]:
        """Delete rows matching PostgREST filter params."""
        data = self._request(
            "DELETE",
            f"/rest/v1/{table}",
            params=params,
            extra_headers={"Prefer": "return=representation"},
        )
        return list(data) if isinstance(data, list) else []

    def rpc(self, fn_name: str, args: Mapping[str, Any] | None = None) -> Any:
        """Invoke a Supabase Postgres RPC function."""
        return self._request("POST", f"/rest/v1/rpc/{fn_name}", json_body=dict(args or {}))
