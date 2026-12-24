"""SlowAPI rate limiter configuration and real client IP resolution."""

lazy import ipaddress

from fastapi import Request
from slowapi import Limiter

from app.config import get_settings


def _parse_ip(candidate: str) -> str | None:
    """Return a normalized IP string if ``candidate`` is valid, else ``None``."""
    value = candidate.strip()
    if not value:
        return None
    try:
        return str(ipaddress.ip_address(value))
    except ValueError:
        return None


def get_client_ip(request: Request) -> str:
    """Extract the real client IP address for rate limiting and logging.

    When ``TRUST_PROXY_HEADERS`` is enabled, reads ``X-Forwarded-For`` from the
    right using ``TRUSTED_PROXY_HOPS`` (preventing naive left-most header
    spoofing), falls back to ``X-Real-IP``, and validates the IP address.
    """
    settings = get_settings()
    fallback_ip = request.client.host if request.client and request.client.host else "unknown"

    if not settings.trust_proxy_headers:
        return fallback_ip

    forwarded_for = request.headers.get("x-forwarded-for")
    if forwarded_for:
        parts = [part.strip() for part in forwarded_for.split(",") if part.strip()]
        if parts:
            index = max(len(parts) - settings.trusted_proxy_hops, 0)
            parsed = _parse_ip(parts[index])
            if parsed is not None:
                return parsed

    real_ip = request.headers.get("x-real-ip")
    if real_ip:
        parsed = _parse_ip(real_ip)
        if parsed is not None:
            return parsed

    return fallback_ip


limiter = Limiter(
    key_func=get_client_ip,
    default_limits=[get_settings().rate_limit_default],
    storage_uri=get_settings().rate_limit_storage_uri,
    enabled=get_settings().rate_limit_enabled,
    headers_enabled=True,
)
