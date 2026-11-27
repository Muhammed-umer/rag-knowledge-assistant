"""Chat and RAG Request/Response Schemas"""
from typing import Optional, List
from pydantic import BaseModel, Field, field_validator
from app.rag.citations import Citation


class ChatRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=2000, description="User question to answer")
    conversation_id: Optional[str] = Field(default=None, description="Optional existing conversation ID")
    document_ids: Optional[List[str]] = Field(
        default_factory=list, description="Optional list of document IDs to restrict search scope"
    )

    @field_validator("question")
    @classmethod
    def validate_question(cls, v: str) -> str:
        cleaned = v.strip()
        if not cleaned:
            raise ValueError("Question cannot be empty or whitespace only.")
        return cleaned


class RetrievalMetadata(BaseModel):
    chunks_retrieved: int
    similarity_threshold: float
    top_k: int


class ChatResponse(BaseModel):
    answer: str
    conversation_id: str
    citations: List[Citation]
    retrieval: RetrievalMetadata
