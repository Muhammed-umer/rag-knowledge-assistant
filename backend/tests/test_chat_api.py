"""Integration tests for Chat and Conversations API endpoints"""
import pytest
from unittest.mock import AsyncMock, patch
from fastapi.testclient import TestClient
from app.main import app
from app.core.auth import get_current_user_id
from app.schemas.chat import ChatResponse, RetrievalMetadata
from app.rag.citations import Citation

client = TestClient(app)


@pytest.fixture(autouse=True)
def authenticated_test_client():
    app.dependency_overrides[get_current_user_id] = lambda: "user_test"
    yield
    app.dependency_overrides.pop(get_current_user_id, None)


def test_chat_empty_question_rejected():
    response = client.post("/api/chat", json={"question": "   "})
    assert response.status_code == 422  # Pydantic validation error


def test_chat_valid_request():
    mock_response = ChatResponse(
        answer="The system employs FastAPI and pgvector.",
        conversation_id="conv-abc",
        citations=[
            Citation(
                document_id="doc-1",
                document_name="architecture.pdf",
                page_number=2,
                chunk_id="chunk-1",
                excerpt="The system employs FastAPI...",
            )
        ],
        retrieval=RetrievalMetadata(
            chunks_retrieved=1,
            similarity_threshold=0.5,
            top_k=5,
        ),
    )

    with patch("app.api.routes.chat.rag_pipeline.answer_question", new_callable=AsyncMock) as mock_answer:
        mock_answer.return_value = mock_response
        res = client.post(
            "/api/chat",
            json={"question": "What frameworks are used?"},
            headers={"X-User-Id": "test_user"},
        )
        assert res.status_code == 200
        data = res.json()
        assert data["answer"] == "The system employs FastAPI and pgvector."
        assert data["conversation_id"] == "conv-abc"
        assert len(data["citations"]) == 1
        assert data["citations"][0]["document_name"] == "architecture.pdf"


def test_list_conversations_endpoint():
    mock_convs = [
        {
            "id": "conv-1",
            "user_id": "test_user",
            "title": "Architecture Q&A",
            "created_at": "2026-11-26T00:00:00Z",
            "updated_at": "2026-11-26T00:00:00Z",
            "message_count": 2,
        }
    ]

    with patch("app.services.conversation_service.conversation_service.list_conversations", new_callable=AsyncMock) as mock_list:
        mock_list.return_value = mock_convs
        res = client.get("/api/conversations", headers={"X-User-Id": "test_user"})
        assert res.status_code == 200
        data = res.json()
        assert data["total"] == 1
        assert data["items"][0]["title"] == "Architecture Q&A"


def test_delete_conversation_endpoint():
    with patch("app.services.conversation_service.conversation_service.delete_conversation", new_callable=AsyncMock) as mock_del:
        mock_del.return_value = True
        res = client.delete("/api/conversations/conv-1", headers={"X-User-Id": "test_user"})
        assert res.status_code == 200
        data = res.json()
        assert data["deleted"] is True
        assert data["id"] == "conv-1"
