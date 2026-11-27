"""Tests for Configuration and Environment Setup"""
from app.core.config import Settings, settings


def test_default_settings():
    assert settings.PORT == 8000
    assert settings.ENVIRONMENT in ["development", "production", "test"]
    assert settings.CHUNK_SIZE > 0
    assert settings.CHUNK_OVERLAP >= 0
    assert settings.EMBEDDING_DIMENSION == 768


def test_cors_origins_parsing():
    s = Settings(CORS_ORIGINS="http://localhost:3000,http://localhost:8000")
    assert "http://localhost:3000" in s.CORS_ORIGINS
    assert "http://localhost:8000" in s.CORS_ORIGINS
