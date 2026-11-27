"""Unit tests for retrieval service and access controls"""
import pytest
from unittest.mock import MagicMock, patch
from fastapi import HTTPException
from app.rag.retrieval import RetrievalService


@pytest.mark.asyncio
async def test_validate_document_access_success():
    service = RetrievalService()
    mock_client = MagicMock()
    # User owns doc-1 and doc-2
    mock_client.table.return_value.select.return_value.in_.return_value.eq.return_value.eq.return_value.execute.return_value = MagicMock(
        data=[{"id": "doc-1"}, {"id": "doc-2"}]
    )

    with patch("app.rag.retrieval.get_supabase_client", return_value=mock_client):
        valid = await service.validate_document_access("user_123", ["doc-1", "doc-2"])
        assert set(valid) == {"doc-1", "doc-2"}


@pytest.mark.asyncio
async def test_validate_document_access_unauthorized_raises_404():
    service = RetrievalService()
    mock_client = MagicMock()
    # User requested doc-1 and doc-unauthorized, but database only returns doc-1
    mock_client.table.return_value.select.return_value.in_.return_value.eq.return_value.eq.return_value.execute.return_value = MagicMock(
        data=[{"id": "doc-1"}]
    )

    with patch("app.rag.retrieval.get_supabase_client", return_value=mock_client):
        with pytest.raises(HTTPException) as exc_info:
            await service.validate_document_access("user_123", ["doc-1", "doc-unauthorized"])
        assert exc_info.value.status_code == 404
        assert "not found or access is denied" in exc_info.value.detail


@pytest.mark.asyncio
async def test_retrieve_relevant_chunks_success():
    service = RetrievalService()
    mock_client = MagicMock()

    # Mock RPC result from match_document_chunks
    mock_client.rpc.return_value.execute.return_value = MagicMock(
        data=[
            {
                "id": "chunk-101",
                "document_id": "doc-1",
                "filename": "guide.pdf",
                "content": "Relevant RAG knowledge chunk content.",
                "page_number": 2,
                "chunk_index": 0,
                "similarity": 0.884,
                "metadata": {"char_length": 36},
            }
        ]
    )

    with patch("app.rag.retrieval.get_supabase_client", return_value=mock_client):
        chunks = await service.retrieve_relevant_chunks(
            query_embedding=[0.01] * 768,
            user_id="user_123",
            top_k=5,
            similarity_threshold=0.50,
        )

        assert len(chunks) == 1
        assert chunks[0].chunk_id == "chunk-101"
        assert chunks[0].document_name == "guide.pdf"
        assert chunks[0].page_number == 2
        assert chunks[0].similarity == 0.884


@pytest.mark.asyncio
async def test_retrieve_relevant_chunks_empty_when_no_match():
    service = RetrievalService()
    mock_client = MagicMock()
    mock_client.rpc.return_value.execute.return_value = MagicMock(data=[])

    with patch("app.rag.retrieval.get_supabase_client", return_value=mock_client):
        chunks = await service.retrieve_relevant_chunks(
            query_embedding=[0.01] * 768,
            user_id="user_123",
        )
        assert len(chunks) == 0
