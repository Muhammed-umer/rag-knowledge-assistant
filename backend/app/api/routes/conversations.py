"""Conversations API Endpoints"""
from fastapi import APIRouter, Depends, status
from app.core.auth import get_current_user_id
from app.services.conversation_service import conversation_service
from app.schemas.conversation import (
    ConversationListResponse,
    ConversationDetailResponse,
    ConversationDeleteResponse,
)

router = APIRouter(prefix="/api/conversations", tags=["Conversations"])


@router.get("", response_model=ConversationListResponse)
async def list_conversations(
    user_id: str = Depends(get_current_user_id),
):
    """
    List all conversations belonging to the current user.
    """
    items = await conversation_service.list_conversations(user_id)
    return ConversationListResponse(items=items, total=len(items))


@router.get("/{conversation_id}", response_model=ConversationDetailResponse)
async def get_conversation(
    conversation_id: str,
    user_id: str = Depends(get_current_user_id),
):
    """
    Retrieve conversation metadata and full message history with citations.
    """
    return await conversation_service.get_conversation_detail(user_id, conversation_id)


@router.delete("/{conversation_id}", response_model=ConversationDeleteResponse)
async def delete_conversation(
    conversation_id: str,
    user_id: str = Depends(get_current_user_id),
):
    """
    Delete a conversation and all its associated messages.
    """
    await conversation_service.delete_conversation(user_id, conversation_id)
    return ConversationDeleteResponse(
        id=conversation_id,
        deleted=True,
        message="Conversation and messages deleted successfully.",
    )
