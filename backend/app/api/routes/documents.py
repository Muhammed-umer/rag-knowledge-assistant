"""Document Upload and Management API Endpoints"""
from fastapi import APIRouter, UploadFile, File, Depends, status
from app.core.auth import get_current_user_id, guest_action
from app.services.document_service import document_service
from app.schemas.document import (
    DocumentResponse,
    DocumentListResponse,
    DocumentUploadResponse,
    DocumentDeleteResponse,
)

router = APIRouter(prefix="/api/documents", tags=["Documents"])


@router.post("/upload", response_model=DocumentUploadResponse, status_code=status.HTTP_201_CREATED)
async def upload_document(
    file: UploadFile = File(..., description="PDF document file to upload and ingest"),
    user_id: str = Depends(get_current_user_id),
):
    """
    Upload and ingest a PDF document.
    - Validates PDF format, content, and size.
    - Stores file in Supabase Storage.
    - Extracts text with PyMuPDF.
    - Splits text into chunks.
    - Generates embeddings using Google Gemini.
    - Stores chunks and vectors in Supabase PostgreSQL (pgvector).
    """
    async with guest_action(user_id, "upload"):
        doc = await document_service.ingest_document(file, user_id)
    return DocumentUploadResponse(
        document=doc,
        message=f"Document '{doc.filename}' uploaded and ingested successfully ({doc.chunk_count} chunks created).",
    )


@router.get("", response_model=DocumentListResponse)
async def list_documents(
    user_id: str = Depends(get_current_user_id),
):
    """
    List all documents owned by the current user.
    """
    return await document_service.list_documents(user_id)


@router.get("/{document_id}", response_model=DocumentResponse)
async def get_document(
    document_id: str,
    user_id: str = Depends(get_current_user_id),
):
    """
    Retrieve document metadata, processing status, and chunk count.
    """
    return await document_service.get_document(document_id, user_id)


@router.delete("/{document_id}", response_model=DocumentDeleteResponse)
async def delete_document(
    document_id: str,
    user_id: str = Depends(get_current_user_id),
):
    """
    Delete a document, its stored PDF, and all associated chunks.
    """
    await document_service.delete_document(document_id, user_id)
    return DocumentDeleteResponse(
        id=document_id,
        deleted=True,
        message="Document, associated chunks, and stored file deleted successfully.",
    )
