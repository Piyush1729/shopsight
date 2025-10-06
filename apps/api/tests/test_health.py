"""Tests for health check endpoint."""
from fastapi.testclient import TestClient
from main import app

client = TestClient(app)


def test_health_check() -> None:
    """Test health check endpoint returns 200."""
    response = client.get("/healthz")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert "database" in data
    assert "llm_provider" in data
