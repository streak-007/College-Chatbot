"""Application configuration loaded exclusively from environment variables."""

from __future__ import annotations

import os
from dataclasses import dataclass, field


class ConfigError(ValueError):
    """Raised when environment configuration is invalid or incomplete."""


_TRUE_VALUES = frozenset({"true"})
_FALSE_VALUES = frozenset({"false"})


def _parse_bool(name: str, raw: str | None, default: bool) -> bool:
    if raw is None or raw.strip() == "":
        return default
    normalized = raw.strip().lower()
    if normalized in _TRUE_VALUES:
        return True
    if normalized in _FALSE_VALUES:
        return False
    raise ConfigError(f"Invalid boolean for {name}: {raw!r}")


def _parse_int(name: str, raw: str | None, default: int, *, min_value: int = 0) -> int:
    if raw is None or raw.strip() == "":
        return default
    try:
        value = int(raw.strip())
    except ValueError as exc:
        raise ConfigError(f"Invalid integer for {name}: {raw!r}") from exc
    if value < min_value:
        raise ConfigError(f"{name} must be >= {min_value}, got {value}")
    return value


def _resolve_version() -> str:
    sha = os.environ.get("VERCEL_GIT_COMMIT_SHA", "").strip()
    if sha:
        return sha[:7]
    explicit = os.environ.get("APP_VERSION", "").strip()
    return explicit or "dev"


@dataclass(frozen=True)
class Settings:
    """Typed, immutable application settings."""

    app_env: str = "local"
    log_level: str = "INFO"
    version: str = "dev"
    supabase_url: str = ""
    supabase_publishable_key: str = ""
    supabase_secret_key: str = field(default="", repr=False)
    gemini_api_key: str = field(default="", repr=False)
    gemini_embeddings_enabled: bool = False
    gemini_generation_enabled: bool = False
    gemini_embedding_model: str = ""
    gemini_embedding_dim: int = 768
    gemini_generation_models: tuple[str, ...] = ()
    gemini_timeout_seconds: int = 8
    gemini_daily_budget: int = 150
    gemini_per_ip_daily: int = 10
    gemini_breaker_failures: int = 3
    gemini_breaker_seconds: int = 120
    rate_limit_per_min: int = 20
    kb_cache_ttl_seconds: int = 300
    log_retention_days: int = 30
    thresholds_file: str = "data/thresholds.json"
    ip_hash_salt: str = field(default="", repr=False)
    cron_secret: str = field(default="", repr=False)

    def secret_values(self) -> tuple[str, ...]:
        """Return non-empty secret values for redaction checks."""
        candidates = (
            self.supabase_secret_key,
            self.gemini_api_key,
            self.ip_hash_salt,
            self.cron_secret,
        )
        return tuple(v for v in candidates if v)


def load_settings() -> Settings:
    """Read and validate settings from environment variables."""
    app_env = os.environ.get("APP_ENV", "local").strip() or "local"
    log_level = (os.environ.get("LOG_LEVEL", "INFO").strip() or "INFO").upper()
    if log_level not in {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}:
        raise ConfigError(f"Invalid LOG_LEVEL: {log_level!r}")

    gemini_api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    gemini_embeddings_enabled = _parse_bool(
        "GEMINI_EMBEDDINGS_ENABLED", os.environ.get("GEMINI_EMBEDDINGS_ENABLED"), False
    )
    gemini_generation_enabled = _parse_bool(
        "GEMINI_GENERATION_ENABLED", os.environ.get("GEMINI_GENERATION_ENABLED"), False
    )
    gemini_embedding_model = os.environ.get("GEMINI_EMBEDDING_MODEL", "").strip()
    gemini_embedding_dim = _parse_int(
        "GEMINI_EMBEDDING_DIM", os.environ.get("GEMINI_EMBEDDING_DIM"), 768, min_value=1
    )
    raw_gen_models = os.environ.get("GEMINI_GENERATION_MODELS", "").strip()
    gemini_generation_models = tuple(m.strip() for m in raw_gen_models.split(",") if m.strip())
    gemini_timeout_seconds = _parse_int(
        "GEMINI_TIMEOUT_SECONDS", os.environ.get("GEMINI_TIMEOUT_SECONDS"), 8, min_value=1
    )
    gemini_daily_budget = _parse_int(
        "GEMINI_DAILY_BUDGET", os.environ.get("GEMINI_DAILY_BUDGET"), 150, min_value=0
    )
    gemini_per_ip_daily = _parse_int(
        "GEMINI_PER_IP_DAILY", os.environ.get("GEMINI_PER_IP_DAILY"), 10, min_value=0
    )
    gemini_breaker_failures = _parse_int(
        "GEMINI_BREAKER_FAILURES", os.environ.get("GEMINI_BREAKER_FAILURES"), 3, min_value=1
    )
    gemini_breaker_seconds = _parse_int(
        "GEMINI_BREAKER_SECONDS", os.environ.get("GEMINI_BREAKER_SECONDS"), 120, min_value=1
    )
    rate_limit_per_min = _parse_int(
        "RATE_LIMIT_PER_MIN", os.environ.get("RATE_LIMIT_PER_MIN"), 20, min_value=1
    )
    kb_cache_ttl_seconds = _parse_int(
        "KB_CACHE_TTL_SECONDS", os.environ.get("KB_CACHE_TTL_SECONDS"), 300, min_value=0
    )
    log_retention_days = _parse_int(
        "LOG_RETENTION_DAYS", os.environ.get("LOG_RETENTION_DAYS"), 30, min_value=1
    )
    thresholds_file = (
        os.environ.get("THRESHOLDS_FILE", "data/thresholds.json").strip() or "data/thresholds.json"
    )

    if gemini_embeddings_enabled and (not gemini_api_key or not gemini_embedding_model):
        raise ConfigError(
            "GEMINI_EMBEDDINGS_ENABLED=true requires GEMINI_API_KEY and GEMINI_EMBEDDING_MODEL"
        )
    if gemini_generation_enabled and (not gemini_api_key or not gemini_generation_models):
        raise ConfigError(
            "GEMINI_GENERATION_ENABLED=true requires GEMINI_API_KEY and GEMINI_GENERATION_MODELS"
        )

    return Settings(
        app_env=app_env,
        log_level=log_level,
        version=_resolve_version(),
        supabase_url=os.environ.get("SUPABASE_URL", "").strip(),
        supabase_publishable_key=os.environ.get("SUPABASE_PUBLISHABLE_KEY", "").strip(),
        supabase_secret_key=os.environ.get("SUPABASE_SECRET_KEY", "").strip(),
        gemini_api_key=gemini_api_key,
        gemini_embeddings_enabled=gemini_embeddings_enabled,
        gemini_generation_enabled=gemini_generation_enabled,
        gemini_embedding_model=gemini_embedding_model,
        gemini_embedding_dim=gemini_embedding_dim,
        gemini_generation_models=gemini_generation_models,
        gemini_timeout_seconds=gemini_timeout_seconds,
        gemini_daily_budget=gemini_daily_budget,
        gemini_per_ip_daily=gemini_per_ip_daily,
        gemini_breaker_failures=gemini_breaker_failures,
        gemini_breaker_seconds=gemini_breaker_seconds,
        rate_limit_per_min=rate_limit_per_min,
        kb_cache_ttl_seconds=kb_cache_ttl_seconds,
        log_retention_days=log_retention_days,
        thresholds_file=thresholds_file,
        ip_hash_salt=os.environ.get("IP_HASH_SALT", "").strip(),
        cron_secret=os.environ.get("CRON_SECRET", "").strip(),
    )
