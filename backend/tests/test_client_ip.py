"""Unit tests for real client IP extraction behind reverse proxies."""

from types import SimpleNamespace

from app.config import get_settings
from app.limiter import get_client_ip


def _make_request(
    *,
    client_host: str = "172.17.0.1",
    headers: dict[str, str] | None = None,
) -> SimpleNamespace:
    normalized = {k.lower(): v for k, v in (headers or {}).items()}
    return SimpleNamespace(
        client=SimpleNamespace(host=client_host),
        headers=normalized,
    )


def test_ignores_forwarded_headers_when_untrusted(monkeypatch) -> None:
    monkeypatch.setenv("TRUST_PROXY_HEADERS", "false")
    get_settings.cache_clear()

    request = _make_request(
        client_host="172.17.0.1",
        headers={"X-Forwarded-For": "203.0.113.10"},
    )
    assert get_client_ip(request) == "172.17.0.1"


def test_extracts_xff_with_single_trusted_hop(monkeypatch) -> None:
    monkeypatch.setenv("TRUST_PROXY_HEADERS", "true")
    monkeypatch.setenv("TRUSTED_PROXY_HOPS", "1")
    get_settings.cache_clear()

    # Spoofed left-most IP must be ignored when only 1 proxy hop is trusted.
    request = _make_request(
        client_host="172.17.0.1",
        headers={"X-Forwarded-For": "198.51.100.99, 203.0.113.10"},
    )
    assert get_client_ip(request) == "203.0.113.10"


def test_extracts_xff_with_two_trusted_hops(monkeypatch) -> None:
    monkeypatch.setenv("TRUST_PROXY_HEADERS", "true")
    monkeypatch.setenv("TRUSTED_PROXY_HOPS", "2")
    get_settings.cache_clear()

    request = _make_request(
        client_host="172.17.0.1",
        headers={"X-Forwarded-For": "203.0.113.10, 10.0.0.5"},
    )
    assert get_client_ip(request) == "203.0.113.10"


def test_falls_back_to_x_real_ip(monkeypatch) -> None:
    monkeypatch.setenv("TRUST_PROXY_HEADERS", "true")
    get_settings.cache_clear()

    request = _make_request(
        client_host="172.17.0.1",
        headers={"X-Real-IP": "198.51.100.7"},
    )
    assert get_client_ip(request) == "198.51.100.7"


def test_falls_back_to_client_host_for_invalid_header(monkeypatch) -> None:
    monkeypatch.setenv("TRUST_PROXY_HEADERS", "true")
    get_settings.cache_clear()

    request = _make_request(
        client_host="172.17.0.1",
        headers={"X-Forwarded-For": "not-an-ip"},
    )
    assert get_client_ip(request) == "172.17.0.1"
