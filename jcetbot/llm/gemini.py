"""Google Gemini adapter implementing EmbeddingProvider and TextComposer behind flags."""

from __future__ import annotations

import logging
import math
import random
import time
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Any

from google import genai
from google.genai import types

logger = logging.getLogger(__name__)

_MAX_RETRIES = 2
_MAX_TIMEOUT_S = 8.0
_HTTP_TOO_MANY = 429


class GeminiError(RuntimeError):
    """Base typed error for Gemini operations (never includes API keys or prompts)."""


class QuotaError(GeminiError):
    """Raised on 429 / rate-limit / quota exhaustion."""


class AuthError(GeminiError):
    """Raised on 401/403 invalid key or permission error."""


class SafetyBlockError(GeminiError):
    """Raised when response is blocked by safety filters."""


class InvalidResponseError(GeminiError):
    """Raised when response is empty or malformed."""


class GeminiTimeoutError(GeminiError):
    """Raised when Gemini request times out."""


class CircuitOpenError(GeminiError):
    """Raised when the circuit breaker is open."""


def _classify_error(exc: Exception) -> GeminiError:
    msg = f"{type(exc).__name__}: {exc}".lower()
    status = getattr(exc, "code", None) or getattr(exc, "status_code", None)
    if status in (401, 403) or "api_key_invalid" in msg or "unauthorized" in msg:
        return AuthError("Gemini authentication failed")
    if status == _HTTP_TOO_MANY or "resource_exhausted" in msg or "quota" in msg or "429" in msg:
        return QuotaError("Gemini quota or rate limit exceeded")
    if "timeout" in msg or "timed out" in msg or isinstance(exc, TimeoutError):
        return GeminiTimeoutError("Gemini request timed out")
    if "safety" in msg or "blocked" in msg:
        return SafetyBlockError("Gemini response blocked by safety filter")
    return GeminiError(f"Gemini call failed ({type(exc).__name__})")


def _is_retryable(err: GeminiError, raw_exc: Exception) -> bool:
    if isinstance(err, (QuotaError, GeminiTimeoutError)):
        return True
    status = getattr(raw_exc, "code", None) or getattr(raw_exc, "status_code", None)
    return isinstance(status, int) and status >= 500  # noqa: PLR2004


def l2_normalize(vector: Sequence[float]) -> list[float]:
    """Return L2-normalized unit vector."""
    vals = [float(v) for v in vector]
    norm = math.hypot(*vals)
    if norm == 0.0:
        return vals
    inv = 1.0 / norm
    return [v * inv for v in vals]


class CircuitBreaker:
    """Simple 3-state circuit breaker (closed -> open -> half-open) with injectable clock."""

    def __init__(
        self,
        *,
        failure_threshold: int = 3,
        reset_seconds: float = 120.0,
        clock: Callable[[], float] | None = None,
    ) -> None:
        self._threshold = max(1, failure_threshold)
        self._reset_seconds = max(1.0, reset_seconds)
        self._clock = clock or time.monotonic
        self._failures = 0
        self._opened_at: float | None = None

    @property
    def state(self) -> str:
        """Return current breaker state: closed, open, or half_open."""
        if self._opened_at is None:
            return "closed"
        if (self._clock() - self._opened_at) >= self._reset_seconds:
            return "half_open"
        return "open"

    def ensure_closed(self) -> None:
        """Raise CircuitOpenError if breaker is currently open."""
        if self.state == "open":
            raise CircuitOpenError("Gemini circuit breaker is open")

    def record_success(self) -> None:
        """Reset failure count and close breaker."""
        self._failures = 0
        self._opened_at = None

    def record_failure(self) -> None:
        """Increment consecutive failures and open breaker when threshold reached."""
        if self.state == "half_open":
            self._opened_at = self._clock()
            self._failures = self._threshold
            return
        self._failures += 1
        if self._failures >= self._threshold:
            self._opened_at = self._clock()


@dataclass(frozen=True)
class GeminiConfig:
    """Configuration for GeminiAdapter."""

    api_key: str = ""
    embedding_model: str = ""
    embedding_dim: int = 768
    generation_models: tuple[str, ...] = ()
    timeout_seconds: float = 8.0


class GeminiAdapter:
    """Gemini SDK adapter implementing EmbeddingProvider and TextComposer."""

    def __init__(
        self,
        config: GeminiConfig,
        *,
        breaker: CircuitBreaker | None = None,
        client: Any = None,
        sleep_fn: Callable[[float], None] | None = None,
    ) -> None:
        if not config.api_key and client is None:
            raise ValueError("api_key is required when client is not provided")
        self._embedding_model = config.embedding_model
        self._embedding_dim = config.embedding_dim
        self._generation_models = config.generation_models
        self._timeout_ms = int(min(config.timeout_seconds, _MAX_TIMEOUT_S) * 1000)
        self._breaker = breaker or CircuitBreaker()
        self._sleep = sleep_fn or time.sleep
        self._client = client or genai.Client(
            api_key=config.api_key,
            http_options=types.HttpOptions(timeout=self._timeout_ms),
        )

    def _call_with_retry(self, fn: Callable[[], Any]) -> Any:
        self._breaker.ensure_closed()
        last_err: GeminiError | None = None
        for attempt in range(_MAX_RETRIES + 1):
            try:
                res = fn()
            except GeminiError as exc:
                self._breaker.record_failure()
                raise exc
            except Exception as exc:
                err = _classify_error(exc)
                if _is_retryable(err, exc) and attempt < _MAX_RETRIES:
                    last_err = err
                    jitter = random.uniform(0.0, 0.05)  # noqa: S311
                    self._sleep(0.1 * (2**attempt) + jitter)
                    continue
                self._breaker.record_failure()
                raise err from exc
            else:
                self._breaker.record_success()
                return res
        self._breaker.record_failure()
        raise last_err or GeminiError("Gemini call failed")

    def embed(self, text: str) -> list[float]:
        """Generate an L2-normalized embedding vector for text."""
        if not self._embedding_model:
            raise ValueError("embedding_model is not configured")

        def _invoke() -> Any:
            return self._client.models.embed_content(
                model=self._embedding_model,
                contents=text,
                config=types.EmbedContentConfig(output_dimensionality=self._embedding_dim),
            )

        response = self._call_with_retry(_invoke)
        embeddings = getattr(response, "embeddings", None)
        if not embeddings or not getattr(embeddings[0], "values", None):
            raise InvalidResponseError("Gemini embed_content returned empty vector")
        return l2_normalize(embeddings[0].values)

    def compose(self, system_instruction: str, user_content: str) -> str:
        """Compose a grounded JSON answer using the ordered model fallback chain."""
        if not self._generation_models:
            raise ValueError("generation_models is not configured")

        last_err: GeminiError | None = None
        for model_name in self._generation_models:
            try:

                def _invoke(m: str = model_name) -> Any:
                    return self._client.models.generate_content(
                        model=m,
                        contents=user_content,
                        config=types.GenerateContentConfig(
                            system_instruction=system_instruction,
                            temperature=0.2,
                            max_output_tokens=300,
                            response_mime_type="application/json",
                        ),
                    )

                response = self._call_with_retry(_invoke)
                candidates = getattr(response, "candidates", None) or []
                if candidates and str(getattr(candidates[0], "finish_reason", "")).upper() in {
                    "SAFETY",
                    "BLOCKLIST",
                }:
                    raise SafetyBlockError("Gemini blocked output due to safety policy")
                text = getattr(response, "text", None)
                if not isinstance(text, str) or not text.strip():
                    raise InvalidResponseError("Gemini generate_content returned empty text")
                return text
            except AuthError:
                raise
            except (QuotaError, GeminiTimeoutError, CircuitOpenError, GeminiError) as exc:
                last_err = exc
                logger.warning("gemini_model_fallback", extra={"error_type": type(exc).__name__})
                continue

        raise last_err or GeminiError("All Gemini generation models failed")
