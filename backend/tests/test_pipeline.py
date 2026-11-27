"""Unit tests for RAG Pipeline orchestrator"""
import pytest
from unittest.mock import AsyncMock, patch, MagicMock
from fastapi import HTTPException
from app.rag.pipeline import RAGPipeline, NO_CONTEXT_FALLBACK_ANSWER
from app.schemas.chat import ChatRequest
from app.rag.retrieval import RetrievedChunk


@pytest.fixture
def rag_pipeline():
    return RAGPipeline()


@pytest.mark.asyncio
async def test_pipeline_fallback_when_no_context_found(rag_pipeline):
    req = ChatRequest(question="Where is the quantum core?")

    with patch("app.rag.pipeline.conversation_service.get_or_create_conversation", new_callable=AsyncMock) as mock_conv, \
         patch("app.rag.pipeline.embedding_service.generate_query_embedding", new_callable=AsyncMock) as mock_emb, \
         patch("app.rag.pipeline.retrieval_service.retrieve_relevant_chunks", new_callable=AsyncMock) as mock_retrieval, \
         patch("app.rag.pipeline.generation_service.generate_completion", new_callable=AsyncMock) as mock_gen, \
         patch("app.rag.pipeline.conversation_service.save_messages", new_callable=AsyncMock) as mock_save:

        mock_conv.return_value = "conv-1"
        mock_emb.return_value = [0.01] * 768
        mock_retrieval.return_value = []  # No chunks above similarity threshold

        response = await rag_pipeline.answer_question(req, user_id="user_123")

        assert response.answer == NO_CONTEXT_FALLBACK_ANSWER
        assert response.conversation_id == "conv-1"
        assert len(response.citations) == 0
        assert response.retrieval.chunks_retrieved == 0
        # Critical requirement: LLM generation must NOT be called when context is empty!
        mock_gen.assert_not_called()
        mock_save.assert_called_once()


@pytest.mark.asyncio
async def test_pipeline_successful_grounded_answer(rag_pipeline):
    req = ChatRequest(question="What database does the system use?", document_ids=["doc-1"])

    sample_chunk = RetrievedChunk(
        chunk_id="c-1",
        document_id="doc-1",
        document_name="architecture.pdf",
        content="The system uses PostgreSQL with pgvector for vector storage.",
        page_number=3,
        chunk_index=0,
        similarity=0.89,
        metadata={},
    )

    with patch("app.rag.pipeline.conversation_service.get_or_create_conversation", new_callable=AsyncMock) as mock_conv, \
         patch("app.rag.pipeline.embedding_service.generate_query_embedding", new_callable=AsyncMock) as mock_emb, \
         patch("app.rag.pipeline.retrieval_service.retrieve_relevant_chunks", new_callable=AsyncMock) as mock_retrieval, \
         patch("app.rag.pipeline.conversation_service.get_conversation_history", new_callable=AsyncMock) as mock_hist, \
         patch("app.rag.pipeline.generation_service.generate_completion", new_callable=AsyncMock) as mock_gen, \
         patch("app.rag.pipeline.conversation_service.save_messages", new_callable=AsyncMock) as mock_save:

        mock_conv.return_value = "conv-123"
        mock_emb.return_value = [0.01] * 768
        mock_retrieval.return_value = [sample_chunk]
        mock_hist.return_value = []
        mock_gen.return_value = "The system uses PostgreSQL with pgvector."

        response = await rag_pipeline.answer_question(req, user_id="user_123")

        assert response.answer == "The system uses PostgreSQL with pgvector."
        assert response.conversation_id == "conv-123"
        assert len(response.citations) == 1
        assert response.citations[0].document_name == "architecture.pdf"
        assert response.citations[0].page_number == 3
        assert response.retrieval.chunks_retrieved == 1
        mock_gen.assert_called_once()
        mock_save.assert_called_once()
