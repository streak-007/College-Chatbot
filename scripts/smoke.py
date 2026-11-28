"""Post-deploy and local smoke test for JCET Hubballi FAQ Chatbot (Stage 9)."""

from __future__ import annotations

import argparse
import json
import sys
import time
import urllib.error
import urllib.request
from typing import Any

_HTTP_OK = 200
_HTTP_UNAUTHORIZED = 401
_MAX_P95_MS = 1500.0
_SEQ_REQUESTS = 20
_VERIFIED_PHONE = "0836-2002117"

REQUIRED_HEALTH_KEYS = frozenset({"status", "version", "db", "llm"})
REQUIRED_HEADERS = (
    "Content-Security-Policy",
    "X-Content-Type-Options",
    "Referrer-Policy",
    "Permissions-Policy",
    "X-Frame-Options",
)
KNOWN_QA_CASES: tuple[tuple[str, str], ...] = (
    ("What is the B.E. tuition fee at JCET?", "tuition-fee-structure"),
    ("When is the library open?", "library-timings"),
    ("Does JCET provide hostel facilities?", "hostel-facility"),
    ("What is the college phone number?", "college-contact-details"),
    ("Where is JCET Hubballi located?", "college-location-address"),
)
OOS_QUESTION = "zxcvbnm qwertypoiu"


def _request(
    url: str,
    *,
    method: str = "GET",
    json_body: dict[str, Any] | None = None,
) -> tuple[int, dict[str, str], str]:
    if not url.startswith(("http://", "https://")):
        raise ValueError(f"Unsupported URL scheme: {url}")
    data = json.dumps(json_body).encode("utf-8") if json_body is not None else None
    headers: dict[str, str] = {"Accept": "application/json"}
    if data is not None:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)  # noqa: S310
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:  # noqa: S310
            resp_headers = {k.lower(): v for k, v in resp.headers.items()}
            body = resp.read().decode("utf-8", errors="replace")
            return resp.status, resp_headers, body
    except urllib.error.HTTPError as exc:
        resp_headers = {k.lower(): v for k, v in exc.headers.items()}
        body = exc.read().decode("utf-8", errors="replace")
        return exc.code, resp_headers, body


def _check_headers(endpoint: str, headers: dict[str, str], failures: list[str]) -> None:
    for header in REQUIRED_HEADERS:
        if header.lower() not in headers:
            failures.append(f"{endpoint} missing header {header}")


def _check_no_traceback(endpoint: str, body: str, failures: list[str]) -> None:
    if "Traceback" in body:
        failures.append(f"{endpoint} response contains Traceback")


def _check_health_and_root(base: str, failures: list[str]) -> None:
    try:
        status, headers, body = _request(f"{base}/api/health")
    except (urllib.error.URLError, ValueError, OSError) as exc:
        failures.append(f"GET /api/health failed: {exc}")
        return
    if status != _HTTP_OK:
        failures.append(f"GET /api/health expected {_HTTP_OK}, got {status}")
    _check_headers("/api/health", headers, failures)
    _check_no_traceback("/api/health", body, failures)
    try:
        payload = json.loads(body)
        if set(payload.keys()) != REQUIRED_HEALTH_KEYS:
            failures.append(f"/api/health keys mismatch: {sorted(payload.keys())}")
        if payload.get("status") != "ok" or payload.get("db") != "ok":
            failures.append(f"/api/health unhealthy: {payload}")
    except json.JSONDecodeError as exc:
        failures.append(f"/api/health invalid JSON: {exc}")

    try:
        root_status, root_headers, root_body = _request(f"{base}/")
    except (urllib.error.URLError, ValueError, OSError) as exc:
        failures.append(f"GET / failed: {exc}")
        return
    if root_status != _HTTP_OK:
        failures.append(f"GET / expected {_HTTP_OK}, got {root_status}")
    _check_headers("/", root_headers, failures)
    _check_no_traceback("/", root_body, failures)


def _check_chat_and_auth(base: str, failures: list[str]) -> None:
    for question, expected_slug in KNOWN_QA_CASES:
        status, _, body = _request(
            f"{base}/api/chat", method="POST", json_body={"question": question}
        )
        _check_no_traceback("/api/chat", body, failures)
        if status != _HTTP_OK:
            failures.append(f"POST /api/chat ({expected_slug}) expected 200, got {status}")
            continue
        data = json.loads(body)
        if expected_slug not in data.get("faq_ids", []):
            failures.append(f"POST /api/chat ({expected_slug}) got faq_ids={data.get('faq_ids')}")

    oos_status, _, oos_body = _request(
        f"{base}/api/chat", method="POST", json_body={"question": OOS_QUESTION}
    )
    _check_no_traceback("/api/chat(oos)", oos_body, failures)
    if oos_status != _HTTP_OK:
        failures.append(f"POST /api/chat (OOS) expected 200, got {oos_status}")
    else:
        oos_data = json.loads(oos_body)
        if oos_data.get("route") != "fallback" or _VERIFIED_PHONE not in oos_data.get("answer", ""):
            failures.append(f"OOS fallback invalid: route={oos_data.get('route')}")

    for path in ("/api/cron/daily", "/api/admin/faqs"):
        st, _, bdy = _request(f"{base}{path}")
        _check_no_traceback(path, bdy, failures)
        if st != _HTTP_UNAUTHORIZED:
            failures.append(f"GET {path} unauthenticated expected 401, got {st}")

    rob_status, _, rob_body = _request(f"{base}/robots.txt")
    if rob_status != _HTTP_OK or "Disallow: /admin/" not in rob_body:
        failures.append("GET /robots.txt missing Disallow: /admin/")


def _check_latency(base: str, failures: list[str]) -> None:
    latencies_ms: list[float] = []
    for i in range(_SEQ_REQUESTS):
        q = KNOWN_QA_CASES[i % len(KNOWN_QA_CASES)][0]
        t0 = time.perf_counter()
        st, _, bdy = _request(f"{base}/api/chat", method="POST", json_body={"question": q})
        latencies_ms.append((time.perf_counter() - t0) * 1000.0)
        _check_no_traceback("/api/chat(lat)", bdy, failures)
        if st != _HTTP_OK:
            failures.append(f"Latency probe {i} got {st}")
            return
    latencies_ms.sort()
    p95_idx = min(len(latencies_ms) - 1, int(0.95 * len(latencies_ms)) - 1)
    p95 = latencies_ms[p95_idx]
    if p95 >= _MAX_P95_MS:
        failures.append(f"Sequential p95 {p95:.2f}ms >= {_MAX_P95_MS:.0f}ms")


def run_smoke(base_url: str) -> list[str]:
    """Run all Stage 9 smoke checks against base_url and return any failure messages."""
    base = base_url.rstrip("/")
    failures: list[str] = []
    _check_health_and_root(base, failures)
    if failures:
        return failures
    _check_chat_and_auth(base, failures)
    _check_latency(base, failures)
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
