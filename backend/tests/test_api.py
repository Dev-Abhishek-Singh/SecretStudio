"""Integration tests for the secret generation API endpoints."""

from fastapi.testclient import TestClient


def test_post_generate_default_secret(client: TestClient) -> None:
    response = client.post("/api/v1/secrets/generate", json={})
    assert response.status_code == 200
    assert "no-store" in response.headers["cache-control"]
    assert response.headers["pragma"] == "no-cache"

    body = response.json()
    assert body["count"] == 1
    assert len(body["secrets"]) == 1
    secret = body["secrets"][0]
    assert secret["length"] == 32
    assert secret["format"] == "password"
    assert secret["entropy_bits"] > 128


def test_post_generate_batch_are_distinct(client: TestClient) -> None:
    response = client.post(
        "/api/v1/secrets/generate",
        json={"length": 48, "count": 10, "format": "urlsafe"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["count"] == 10
    values = {item["value"] for item in body["secrets"]}
    assert len(values) == 10


def test_get_generate_with_query_params(client: TestClient) -> None:
    response = client.get(
        "/api/v1/secrets/generate",
        params={"length": 40, "format": "hex", "count": 2, "prefix": "tok_"},
    )
    assert response.status_code == 200
    assert "no-store" in response.headers["cache-control"]
    body = response.json()
    assert body["count"] == 2
    for item in body["secrets"]:
        assert item["value"].startswith("tok_")
        assert item["length"] == 44


def test_invalid_length_returns_422(client: TestClient) -> None:
    response = client.post("/api/v1/secrets/generate", json={"length": 4})
    assert response.status_code == 422


def test_invalid_password_no_classes_returns_422(client: TestClient) -> None:
    response = client.post(
        "/api/v1/secrets/generate",
        json={
            "format": "password",
            "include_uppercase": False,
            "include_lowercase": False,
            "include_digits": False,
            "include_special": False,
        },
    )
    assert response.status_code == 422


def test_presets_list_and_generate(client: TestClient) -> None:
    list_res = client.get("/api/v1/secrets/presets")
    assert list_res.status_code == 200
    names = [preset["name"] for preset in list_res.json()["presets"]]
    assert "jwt" in names
    assert "database_password" in names

    gen_res = client.post("/api/v1/secrets/presets/jwt", params={"count": 2})
    assert gen_res.status_code == 200
    assert "no-store" in gen_res.headers["cache-control"]
    data = gen_res.json()
    assert data["count"] == 2
    assert data["secrets"][0]["value"] != data["secrets"][1]["value"]


def test_unknown_preset_returns_404(client: TestClient) -> None:
    response = client.post("/api/v1/secrets/presets/does_not_exist")
    assert response.status_code == 404


def test_rate_limiting_returns_429(monkeypatch) -> None:
    from app.config import get_settings
    from app.limiter import limiter
    from app.main import create_app

    monkeypatch.setenv("RATE_LIMIT_GENERATE", "2/minute")
    get_settings.cache_clear()
    limiter.reset()

    with TestClient(create_app()) as limited_client:
        assert limited_client.post("/api/v1/secrets/generate", json={}).status_code == 200
        assert limited_client.post("/api/v1/secrets/generate", json={}).status_code == 200
        blocked = limited_client.post("/api/v1/secrets/generate", json={})
        assert blocked.status_code == 429


def test_rate_limiting_uses_real_client_ip_when_proxy_trusted(monkeypatch) -> None:
    from app.config import get_settings
    from app.limiter import limiter
    from app.main import create_app

    monkeypatch.setenv("RATE_LIMIT_GENERATE", "1/minute")
    monkeypatch.setenv("TRUST_PROXY_HEADERS", "true")
    monkeypatch.setenv("TRUSTED_PROXY_HOPS", "1")
    get_settings.cache_clear()
    limiter.reset()

    with TestClient(create_app()) as limited_client:
        # First client reaches its limit of 1/minute.
        res1 = limited_client.post(
            "/api/v1/secrets/generate",
            json={},
            headers={"X-Forwarded-For": "203.0.113.10"},
        )
        assert res1.status_code == 200

        res1_blocked = limited_client.post(
            "/api/v1/secrets/generate",
            json={},
            headers={"X-Forwarded-For": "203.0.113.10"},
        )
        assert res1_blocked.status_code == 429

        # A different real client behind the same proxy gets its own bucket.
        res2 = limited_client.post(
            "/api/v1/secrets/generate",
            json={},
            headers={"X-Forwarded-For": "198.51.100.42"},
        )
        assert res2.status_code == 200
