# ADR-0006: Trustworthy Client-IP Header Selection on Vercel

- **Status:** Accepted
- **Date:** 2026-11-28

## Context
L1 per-IP rate limiting (`jcetbot/security/ratelimit.py`) hashes the client IP with `HMAC-SHA256(IP_HASH_SALT, ip)`. Behind Vercel's edge proxy, `request.remote_addr` is the proxy/loopback address rather than the end user's IP, and naive `X-Forwarded-For` parsing can be spoofed if not overwritten by the edge.

## Decision
Extract the client IP in this order:
1. `X-Vercel-Forwarded-For` (first comma-separated IP, stripped) — set and overwritten by Vercel's edge network for the direct client connection.
2. `X-Forwarded-For` (first comma-separated IP, stripped) — overwritten by Vercel's edge by default to prevent spoofing.
3. `request.remote_addr` — used in local Flask development (`APP_ENV=local`).
4. `"unknown"` if none is present.

## Alternatives
- **`request.remote_addr` only:** Collapses all Vercel users into a single rate-limit bucket.
- **`X-Real-IP`:** Less explicit than `X-Vercel-Forwarded-For` on Vercel.

## Consequences
- Per-user rate limiting works accurately on Vercel without trusting client-spoofable headers (since Vercel overwrites `x-vercel-forwarded-for` and `x-forwarded-for`).
- Local development and unit tests cleanly fall back to `request.remote_addr`.
- If a third-party reverse proxy (e.g., Cloudflare) is ever placed in front of Vercel, this ADR must be revisited.
