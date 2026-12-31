"""Integration tests for Documents API endpoints"""
import pytest
from unittest.mock import patch, MagicMock, AsyncMock
from fastapi.testclient import TestClient
from app.main import app
from app.core.auth import get_current_user_id
from app.schemas.document import DocumentResponse

client = TestClient(app)


@pytest.fixture(autouse=True)
def authenticated_test_client():
    app.dependency_overrides[get_current_user_id] = lambda: "user_test"
    yield
    app.dependency_overrides.pop(get_current_user_id, None)


def test_upload_invalid_file_extension():
    files = {"file": ("test.txt", b"plain text", "text/plain")}
    response = client.post("/api/documents/upload", files=files)
    assert response.status_code == 400
    assert "Unsupported file extension" in response.json()["detail"]


def test_upload_missing_magic_bytes():
    files = {"file": ("corrupt.pdf", b"NOT_A_VALID_PDF", "application/pdf")}
    response = client.post("/api/documents/upload", files=files)
    assert response.status_code == 400
    assert "magic header" in response.json()["detail"]


def test_list_documents_endpoint():
    mock_doc_list = {
        "items": [
            {
                "id": "doc-uuid-1",
                "user_id": "default_user",
                "filename": "guide.pdf",
                "storage_path": "default_user/doc-uuid-1/guide.pdf",
                "file_size": 2048,
                "status": "completed",
                "chunk_count": 5,
                "created_at": "2026-11-26T00:00:00Z",
            }
        ],
        "total": 1,
    }

    with patch("app.services.document_service.document_service.list_documents", new_callable=AsyncMock) as mock_list:
        mock_list.return_value = mock_doc_list
        response = client.get("/api/documents", headers={"X-User-Id": "default_user"})
        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 1
        assert data["items"][0]["filename"] == "guide.pdf"


def test_get_document_endpoint():
    mock_doc = DocumentResponse(
        id="doc-uuid-1",
        user_id="default_user",
        filename="guide.pdf",
        storage_path="default_user/doc-uuid-1/guide.pdf",
        file_size=2048,
        status="completed",
        chunk_count=5,
        created_at="2026-11-26T00:00:00Z",
    )

    with patch("app.services.document_service.document_service.get_document", new_callable=AsyncMock) as mock_get:
        mock_get.return_value = mock_doc
        response = client.get("/api/documents/doc-uuid-1", headers={"X-User-Id": "default_user"})
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == "doc-uuid-1"
        assert data["status"] == "completed"


def test_delete_document_endpoint():
    with patch("app.services.document_service.document_service.delete_document", new_callable=AsyncMock) as mock_del:
        mock_del.return_value = True
        response = client.delete("/api/documents/doc-uuid-1", headers={"X-User-Id": "default_user"})
        assert response.status_code == 200
        data = response.json()
        assert data["deleted"] is True
        assert data["id"] == "doc-uuid-1"
