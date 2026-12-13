from fastapi.testclient import TestClient

from math_app.main import app

client = TestClient(app)


def test_health() -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_simplify_expression() -> None:
    response = client.post("/simplify", json={"expression": "(x**2 - 1) / (x - 1)"})
    assert response.status_code == 200
    assert response.json()["simplified"] == "x + 1"


def test_compute_stats() -> None:
    response = client.post("/stats", json={"values": [1.0, 2.0, 3.0, 4.0]})
    assert response.status_code == 200
    data = response.json()
    assert data["count"] == 4
    assert data["mean"] == 2.5
    assert data["min"] == 1.0
    assert data["max"] == 4.0


def test_postgres_database_url_normalization(monkeypatch) -> None:
    from math_app.db.database import get_database_url

    monkeypatch.setenv("MATH_APP_DATABASE_URL", "postgres://user:pass@host.neon.tech/neondb?sslmode=require")
    assert get_database_url() == "postgresql+psycopg://user:pass@host.neon.tech/neondb?sslmode=require"

    monkeypatch.setenv("MATH_APP_DATABASE_URL", "postgresql://user:pass@host.neon.tech/neondb")
    assert get_database_url() == "postgresql+psycopg://user:pass@host.neon.tech/neondb"


def test_access_code_protection(monkeypatch, tmp_path) -> None:
    from math_app.db.database import get_engine_for_url, init_db

    db_file = tmp_path / "auth_test.db"
    monkeypatch.setenv("MATH_APP_DATABASE_URL", f"sqlite:///{db_file}")
    monkeypatch.setenv("MATH_APP_ACCESS_CODE", "my-secret-123")
    get_engine_for_url.cache_clear()
    init_db()

    with TestClient(app) as auth_client:
        health_res = auth_client.get("/health")
        assert health_res.status_code == 200
        assert health_res.json() == {"status": "ok", "auth_required": True}

        # Web frontend loads so user gets unlock prompt.
        web_res = auth_client.get("/")
        assert web_res.status_code == 200

        # Protected routes reject missing or wrong code.
        assert auth_client.get("/api/v1/profile").status_code == 401
        assert auth_client.get("/api/v1/profile", headers={"X-Access-Code": "wrong"}).status_code == 401
        assert auth_client.post("/simplify", json={"expression": "x + x"}).status_code == 401
        assert auth_client.post("/stats", json={"values": [1, 2]}).status_code == 401

        # Correct code grants access.
        ok_res = auth_client.get("/api/v1/profile", headers={"X-Access-Code": "my-secret-123"})
        assert ok_res.status_code == 200
        assert ok_res.json()["id"] == 1
        assert auth_client.post(
            "/simplify",
            json={"expression": "x + x"},
            headers={"X-Access-Code": "my-secret-123"},
        ).status_code == 200

    get_engine_for_url.cache_clear()

