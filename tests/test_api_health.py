from fastapi.testclient import TestClient

from api.index import app


def test_health_reports_ok():
    client = TestClient(app)

    response = client.get("/api/py/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_unknown_path_returns_404():
    client = TestClient(app)

    response = client.get("/api/py/does-not-exist")

    assert response.status_code == 404
