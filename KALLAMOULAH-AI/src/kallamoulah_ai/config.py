"""Environment-backed service configuration."""

from __future__ import annotations

import ipaddress
import os
from dataclasses import dataclass
from urllib.parse import urlsplit


def _is_loopback(host: str) -> bool:
    if host.lower() == "localhost":
        return True
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False


def _bool_env(name: str, default: bool = False) -> bool:
    value = os.environ.get(name)
    if value is None:
        return default
    normalized = value.strip().lower()
    if normalized not in {"true", "false", "1", "0", "yes", "no"}:
        raise ValueError(f"{name} must be true or false")
    return normalized in {"true", "1", "yes"}


@dataclass(frozen=True)
class Settings:
    host: str = "127.0.0.1"
    port: int = 8080
    api_token: str | None = None
    api_base_url: str | None = None
    api_key: str | None = None
    model: str | None = None
    memory_enabled: bool = False
    request_timeout_seconds: float = 15.0

    @classmethod
    def from_env(cls) -> "Settings":
        host = os.environ.get("KALLAMOULAH_HOST", "127.0.0.1").strip()
        if not host:
            raise ValueError("KALLAMOULAH_HOST must not be empty")
        try:
            port = int(os.environ.get("KALLAMOULAH_PORT", "8080"))
        except ValueError as error:
            raise ValueError("KALLAMOULAH_PORT must be an integer") from error
        if not 1 <= port <= 65535:
            raise ValueError("KALLAMOULAH_PORT must be between 1 and 65535")

        api_token = os.environ.get("KALLAMOULAH_API_TOKEN") or None
        if not _is_loopback(host) and not api_token:
            raise ValueError(
                "KALLAMOULAH_API_TOKEN is required for non-loopback binds"
            )

        base_url = os.environ.get("KALLAMOULAH_API_BASE_URL") or None
        api_key = os.environ.get("KALLAMOULAH_API_KEY") or None
        model = os.environ.get("KALLAMOULAH_MODEL") or None
        if base_url and (not api_key or not model):
            raise ValueError(
                "KALLAMOULAH_API_KEY and KALLAMOULAH_MODEL are required "
                "when KALLAMOULAH_API_BASE_URL is set"
            )
        if api_key and not base_url:
            raise ValueError(
                "KALLAMOULAH_API_BASE_URL is required when an API key is set"
            )

        return cls(
            host=host,
            port=port,
            api_token=api_token,
            api_base_url=base_url,
            api_key=api_key,
            model=model,
            memory_enabled=_bool_env("KALLAMOULAH_MEMORY_ENABLED"),
        )


def validate_provider_url(base_url: str) -> str:
    """Return a normalized base URL after rejecting unsafe URL forms."""
    try:
        parsed = urlsplit(base_url)
        hostname = parsed.hostname
        port = parsed.port
    except ValueError as error:
        raise ValueError("Provider URL is invalid") from error

    if (
        parsed.scheme not in {"https", "http"}
        or not hostname
        or parsed.username is not None
        or parsed.password is not None
        or parsed.query
        or parsed.fragment
    ):
        raise ValueError("Provider URL must be an HTTP(S) base URL without credentials")
    if parsed.scheme != "https" and not _is_loopback(hostname):
        raise ValueError("HTTPS is required for non-loopback provider URLs")
    if port is not None and not 1 <= port <= 65535:
        raise ValueError("Provider URL port is invalid")
    return base_url.rstrip("/")
