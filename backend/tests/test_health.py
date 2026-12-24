"""Tests for health and readiness probe endpoints."""

from fastapi.testclient import TestClient


def test_health_endpoint(client: TestClient) -> None:
    response = client.get("/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert "version" in body
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["x-frame-options"] == "DENY"
    assert response.headers["referrer-policy"] == "no-referrer"
    assert "x-request-id" in response.headers


def test_ready_endpoint(client: TestClient) -> None:
    response = client.get("/ready")
    assert response.status_code == 200
    assert response.json()["status"] == "ready"


def test_request_id_is_propagated(client: TestClient) -> None:
    response = client.get("/health", headers={"X-Request-ID": "req-test-123"})
    assert response.status_code == 200
    assert response.headers["x-request-id"] == "req-test-123"


def test_access_log_includes_real_client_ip(monkeypatch, caplog) -> None:
    from app.config import get_settings
    from app.main import create_app

    monkeypatch.setenv("TRUST_PROXY_HEADERS", "true")
    monkeypatch.setenv("TRUSTED_PROXY_HOPS", "1")
    get_settings.cache_clear()

    with caplog.at_level("INFO", logger="app.access"), TestClient(create_app()) as proxy_client:
        response = proxy_client.get(
            "/health",
            headers={"X-Forwarded-For": "203.0.113.55"},
        )

    assert response.status_code == 200
    assert "client_ip=203.0.113.55" in caplog.text
    assert "path=/health" in caplog.text
    assert "status=200" in caplog.text
