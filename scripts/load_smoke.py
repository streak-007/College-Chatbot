"""Async load smoke test for JCET FAQ Chatbot (Stage 8)."""

from __future__ import annotations

import argparse
import asyncio
import time
from dataclasses import dataclass

import httpx


@dataclass(frozen=True)
class LoadSummary:
    """Summary statistics from an async load smoke run."""

    total: int
    ok_2xx: int
    rate_limited_429: int
    server_5xx: int
    other: int
    p50_ms: float
    p95_ms: float
    p99_ms: float


async def run_load_smoke(
    base_url: str,
    *,
    concurrency: int = 10,
    duration_s: float = 3.0,
    transport: httpx.AsyncBaseTransport | None = None,
) -> LoadSummary:
    """Fire concurrent /api/chat and /api/health requests for duration_s seconds."""
    latencies: list[float] = []
    counts = {"2xx": 0, "429": 0, "5xx": 0, "other": 0}
    queries = [
        "What is the B.E. tuition fee at JCET?",
        "When is the library open?",
        "Does JCET provide hostel facilities?",
    ]

    async with httpx.AsyncClient(
        base_url=base_url.rstrip("/"),
        timeout=8.0,
        transport=transport,
        limits=httpx.Limits(max_keepalive_connections=0),
    ) as client:
        deadline = time.monotonic() + max(0.2, duration_s)

        async def worker(worker_id: int) -> None:
            idx = worker_id
            while time.monotonic() < deadline:
                q = queries[idx % len(queries)]
                idx += 1
                t0 = time.perf_counter()
                try:
                    resp = await client.post("/api/chat", json={"question": q})
                    code = resp.status_code
                except httpx.HTTPError:
                    code = 599
                latencies.append((time.perf_counter() - t0) * 1000.0)
                if 200 <= code < 300:  # noqa: PLR2004
                    counts["2xx"] += 1
                elif code == 429:  # noqa: PLR2004
                    counts["429"] += 1
                elif code >= 500:  # noqa: PLR2004
                    counts["5xx"] += 1
                else:
                    counts["other"] += 1

        await asyncio.gather(*(worker(i) for i in range(max(1, concurrency))))

    latencies.sort()

    def pct(p: float) -> float:
        if not latencies:
            return 0.0
        idx = min(len(latencies) - 1, max(0, int(p * len(latencies)) - 1))
        return round(latencies[idx], 2)

    return LoadSummary(
        total=len(latencies),
        ok_2xx=counts["2xx"],
        rate_limited_429=counts["429"],
        server_5xx=counts["5xx"],
        other=counts["other"],
        p50_ms=pct(0.50),
        p95_ms=pct(0.95),
        p99_ms=pct(0.99),
    )


def main(argv: list[str] | None = None) -> int:
    """CLI entrypoint for load smoke testing."""
    parser = argparse.ArgumentParser(description="Run async load smoke test.")
    parser.add_argument("--base-url", required=True, help="Target base URL")
    parser.add_argument("--concurrency", type=int, default=10)
    parser.add_argument("--duration", type=float, default=3.0)
    args = parser.parse_args(argv)

    summary = asyncio.run(
        run_load_smoke(args.base_url, concurrency=args.concurrency, duration_s=args.duration)
    )
    print(
        f"load_smoke: total={summary.total}, 2xx={summary.ok_2xx}, 429={summary.rate_limited_429}, "
        f"5xx={summary.server_5xx}, p50={summary.p50_ms}ms, p95={summary.p95_ms}ms, "
        f"p99={summary.p99_ms}ms"
    )
    return 1 if summary.server_5xx > 0 else 0


if __name__ == "__main__":
    raise SystemExit(main())
