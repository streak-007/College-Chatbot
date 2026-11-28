"""Post-deploy and local smoke test for / and /api/health."""

from __future__ import annotations

import argparse
import json
import sys
import urllib.error
import urllib.request

_HTTP_OK = 200
REQUIRED_HEALTH_KEYS = frozenset({"status", "version", "db", "llm"})
REQUIRED_HEADERS = (
    "Content-Security-Policy",
    "X-Content-Type-Options",
    "Referrer-Policy",
    "Permissions-Policy",
    "X-Frame-Options",
)


def _fetch(url: str) -> tuple[int, dict[str, str], str]:
    if not url.startswith(("http://", "https://")):
        raise ValueError(f"Unsupported URL scheme: {url}")
    req = urllib.request.Request(url, method="GET")  # noqa: S310
    with urllib.request.urlopen(req, timeout=10) as resp:  # noqa: S310
        headers = {k.lower(): v for k, v in resp.headers.items()}
        body = resp.read().decode("utf-8")
        return resp.status, headers, body


def _check_headers(endpoint: str, headers: dict[str, str], failures: list[str]) -> None:
    for header in REQUIRED_HEADERS:
        if header.lower() not in headers:
            failures.append(f"{endpoint} missing header {header}")


def run_smoke(base_url: str) -> list[str]:
    """Run smoke checks against base_url and return any failure messages."""
    base = base_url.rstrip("/")
    failures: list[str] = []

    try:
        status, headers, body = _fetch(f"{base}/api/health")
    except (urllib.error.URLError, ValueError, OSError) as exc:
        return [f"GET /api/health failed: {exc}"]

    if status != _HTTP_OK:
        failures.append(f"GET /api/health expected {_HTTP_OK}, got {status}")
    try:
        payload = json.loads(body)
        if set(payload.keys()) != REQUIRED_HEALTH_KEYS:
            failures.append(f"/api/health keys mismatch: {sorted(payload.keys())}")
    except json.JSONDecodeError as exc:
        failures.append(f"/api/health invalid JSON: {exc}")
    _check_headers("/api/health", headers, failures)

    try:
        root_status, root_headers, _ = _fetch(f"{base}/")
    except (urllib.error.URLError, ValueError, OSError) as exc:
        failures.append(f"GET / failed: {exc}")
        return failures

    if root_status != _HTTP_OK:
        failures.append(f"GET / expected {_HTTP_OK}, got {root_status}")
    _check_headers("/", root_headers, failures)

    return failures


def main(argv: list[str] | None = None) -> int:
    """CLI entrypoint for smoke checks."""
    parser = argparse.ArgumentParser(
        description="Run smoke checks against a deployed or local URL."
    )
    parser.add_argument("--base-url", required=True, help="Base URL, e.g. http://127.0.0.1:5000")
    args = parser.parse_args(argv)

    failures = run_smoke(args.base_url)
    if failures:
        for item in failures:
            print(f"SMOKE FAIL: {item}", file=sys.stderr)
        return 1
    print(f"smoke: PASS ({args.base_url})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
