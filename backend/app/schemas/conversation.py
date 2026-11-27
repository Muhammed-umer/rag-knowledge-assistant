"""Conversation Pydantic Schemas"""
from datetime import datetime
from typing import Optional, List, Any
from pydantic import BaseModel, Field
from app.rag.citations import Citation


class MessageResponse(BaseModel):
    id: str
    conversation_id: str
    role: str
    content: str
    citations: Optional[List[Citation]] = Field(default_factory=list)
    created_at: datetime


class ConversationResponse(BaseModel):
    id: str
    user_id: str
    title: str
    created_at: datetime
    updated_at: Optional[datetime] = None
    message_count: Optional[int] = 0


class ConversationListResponse(BaseModel):
    items: List[ConversationResponse]
    total: int


class ConversationDetailResponse(BaseModel):
    conversation: ConversationResponse
    messages: List[MessageResponse]


class ConversationDeleteResponse(BaseModel):
    id: str
    deleted: bool
    message: str
