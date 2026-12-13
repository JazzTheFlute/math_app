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
