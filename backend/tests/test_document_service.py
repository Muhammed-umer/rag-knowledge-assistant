"""Unit tests for document service and validation"""
import pytest
from unittest.mock import MagicMock, patch, AsyncMock
from fastapi import UploadFile, HTTPException
import io

from app.services.document_service import DocumentService, DocumentValidationError
from app.rag.extraction import ScannedPDFError


def test_validate_pdf_success():
    service = DocumentService()
    valid_bytes = b"%PDF-1.5 Some valid PDF content here"
    clean_name = service.validate_pdf_file("my_document.pdf", "application/pdf", valid_bytes)
    assert clean_name == "my_document.pdf"


def test_validate_pdf_path_traversal_sanitization():
    service = DocumentService()
    valid_bytes = b"%PDF-1.4 Content"
    clean_name = service.validate_pdf_file("../../etc/passwd.pdf", "application/pdf", valid_bytes)
    assert ".." not in clean_name
    assert "/" not in clean_name
    assert "\\" not in clean_name
    assert clean_name.endswith(".pdf")


def test_validate_pdf_invalid_extension():
    service = DocumentService()
    with pytest.raises(DocumentValidationError) as exc:
        service.validate_pdf_file("spreadsheet.xlsx", "application/vnd.ms-excel", b"%PDF-dummy")
    assert "Unsupported file extension" in str(exc.value.detail)


def test_validate_pdf_empty_file():
    service = DocumentService()
    with pytest.raises(DocumentValidationError) as exc:
        service.validate_pdf_file("empty.pdf", "application/pdf", b"")
    assert "0 bytes" in str(exc.value.detail)


def test_validate_pdf_missing_magic_header():
    service = DocumentService()
    with pytest.raises(DocumentValidationError) as exc:
        service.validate_pdf_file("fake.pdf", "application/pdf", b"NOT_A_PDF_CONTENT")
    assert "magic header" in str(exc.value.detail)


def test_validate_pdf_file_size_exceeded():
    service = DocumentService()
    service.max_file_size_bytes = 100  # set low limit for test
    with pytest.raises(DocumentValidationError) as exc:
        service.validate_pdf_file("large.pdf", "application/pdf", b"%PDF-" + b"0" * 200)
    assert "File size exceeds limit" in str(exc.value.detail)


@pytest.mark.asyncio
async def test_ingest_document_success():
    service = DocumentService()

    # Create dummy PDF bytes
    import pymupdf as fitz
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((50, 72), "RAG architecture with FastAPI and pgvector.")
    pdf_bytes = doc.tobytes()
    doc.close()

    upload_file = UploadFile(
        filename="test.pdf",
        file=io.BytesIO(pdf_bytes),
        headers={"content-type": "application/pdf"}
    )

    # Mock Supabase client
    mock_client = MagicMock()
    mock_client.table.return_value.insert.return_value.execute.return_value = MagicMock(data=[{"id": "doc-1", "created_at": "2026-11-26T00:00:00Z"}])
    mock_client.table.return_value.update.return_value.eq.return_value.execute.return_value = MagicMock(data=[{"id": "doc-1", "created_at": "2026-11-26T00:00:00Z"}])
    mock_client.storage.from_.return_value.upload.return_value = {"Key": "test.pdf"}

    # Mock embedding service
    with patch("app.services.document_service.get_supabase_client", return_value=mock_client), \
         patch("app.services.document_service.embedding_service.generate_chunk_embeddings", new_callable=AsyncMock) as mock_emb:
        mock_emb.return_value = [[0.01] * 768]
        result = await service.ingest_document(upload_file, user_id="user_test")

        assert result.filename == "test.pdf"
        assert result.status == "completed"
        assert result.chunk_count == 1
        assert result.user_id == "user_test"


@pytest.mark.asyncio
async def test_delete_document_enforces_ownership():
    service = DocumentService()
    mock_client = MagicMock()

    # Document found for user_test
    mock_client.table.return_value.select.return_value.eq.return_value.eq.return_value.execute.return_value = MagicMock(
        data=[{
            "id": "doc-123",
            "user_id": "user_test",
            "filename": "doc.pdf",
            "storage_path": "user_test/doc-123/doc.pdf",
            "file_size": 1024,
            "status": "completed",
            "created_at": "2026-11-26T00:00:00Z",
        }]
    )
    mock_client.storage.from_.return_value.remove.return_value = [{"name": "file.pdf"}]
    mock_client.table.return_value.delete.return_value.eq.return_value.eq.return_value.execute.return_value = MagicMock()

    with patch("app.services.document_service.get_supabase_client", return_value=mock_client):
        success = await service.delete_document("doc-123", "user_test")
        assert success is True
