"""Tests for API Health Endpoints"""
from unittest.mock import AsyncMock, Mock
from fastapi.testclient import TestClient
from app.api.routes import health
from app.main import app

client = TestClient(app)


def test_root_endpoint():
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "RAG Knowledge Assistant API"
    assert "version" in data


def test_health_endpoint(monkeypatch):
    monkeypatch.setattr(health.settings, "SUPABASE_URL", "")
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert "status" in data
    assert "services" in data
    assert "database" in data["services"]
    assert "gemini_embeddings" in data["services"]
    assert "openrouter_generation" in data["services"]


def test_health_reports_public_storage_and_unverified_providers(monkeypatch):
    monkeypatch.setattr(health.settings, "SUPABASE_URL", "https://example.invalid")
    monkeypatch.setattr(health.settings, "SUPABASE_SERVICE_ROLE_KEY", "fixture")
    monkeypatch.setattr(health.settings, "GEMINI_API_KEY", "fixture")
    monkeypatch.setattr(health.settings, "OPENROUTER_API_KEY", "fixture")
    database_check = AsyncMock(return_value={"connected": True, "status": "healthy"})
    client_instance = Mock()
    client_instance.storage.get_bucket.return_value = Mock(public=True)
    monkeypatch.setattr(health, "check_database_health", database_check)
    monkeypatch.setattr(health, "get_supabase_client", lambda: client_instance)

    payload = client.get("/health").json()
    assert payload["status"] == "degraded"
    assert payload["services"]["storage"]["status"] == "public_bucket"
    assert payload["services"]["gemini_embeddings"]["status"] == "configured_unverified"
    assert payload["services"]["openrouter_generation"]["status"] == "configured_unverified"
