"""Chat API Endpoints for RAG Retrieval & Generation"""
from fastapi import APIRouter, Depends, status
from app.core.auth import get_current_user_id, guest_action
from app.schemas.chat import ChatRequest, ChatResponse
from app.rag.pipeline import rag_pipeline

router = APIRouter(prefix="/api/chat", tags=["Chat"])


@router.post("", response_model=ChatResponse, status_code=status.HTTP_200_OK)
async def chat_endpoint(
    request: ChatRequest,
    user_id: str = Depends(get_current_user_id),
):
    """
    RAG Chat Endpoint:
    - Generates query embedding with Gemini
    - Searches pgvector for relevant chunks
    - Enforces document ownership and similarity threshold
    - Generates grounded answer with OpenRouter Nemotron
    - Returns answer with verifiable source citations and metadata
    """
    async with guest_action(user_id, "question"):
        return await rag_pipeline.answer_question(request, user_id)
