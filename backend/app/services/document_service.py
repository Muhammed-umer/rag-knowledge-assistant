"""Document Management and Ingestion Service"""
import os
import re
import uuid
from pathlib import Path
from typing import List, Optional, Tuple
from fastapi import UploadFile, HTTPException, status

from app.core.config import settings
from app.core.logging import logger
from app.database.supabase_client import get_supabase_client
from app.rag.extraction import extract_text_from_pdf, PDFExtractionError, ScannedPDFError
from app.rag.chunking import chunk_document
from app.services.embedding_service import embedding_service, EmbeddingError
from app.schemas.document import DocumentResponse, DocumentListResponse


class DocumentValidationError(HTTPException):
    def __init__(self, detail: str):
        super().__init__(status_code=status.HTTP_400_BAD_REQUEST, detail=detail)


class DocumentService:
    """
    Manages document upload, validation, storage, PyMuPDF extraction,
    Gemini embedding generation, and pgvector persistence.
    """

    def __init__(self):
        self.max_file_size_bytes = settings.MAX_FILE_SIZE_MB * 1024 * 1024

    def validate_pdf_file(self, filename: str, content_type: Optional[str], file_bytes: bytes) -> str:
        """
        Validates:
        - Extension is .pdf
        - Magic bytes match %PDF-
        - File size is within configured bounds
        - Sanitizes filename to prevent directory traversal
        """
        if not filename:
            raise DocumentValidationError("Filename cannot be empty.")

        # Prevent path traversal
        clean_name = os.path.basename(filename.replace("\\", "/"))
        # Keep only alphanumeric, hyphens, underscores, dots, spaces
        clean_name = re.sub(r"[^\w\.\-\s]", "_", clean_name).strip()
        if not clean_name.lower().endswith(".pdf"):
            raise DocumentValidationError("Unsupported file extension. Only .pdf files are accepted.")

        file_size = len(file_bytes)
        if file_size == 0:
            raise DocumentValidationError("Uploaded file is empty (0 bytes).")

        if file_size > self.max_file_size_bytes:
            raise DocumentValidationError(
                f"File size exceeds limit of {settings.MAX_FILE_SIZE_MB}MB ({file_size / (1024*1024):.2f}MB provided)."
            )

        # Magic byte validation for PDF
        if not file_bytes.startswith(b"%PDF-"):
            raise DocumentValidationError("Invalid file content: Missing standard PDF magic header (%PDF-).")

        return clean_name

    async def ingest_document(self, file: UploadFile, user_id: str) -> DocumentResponse:
        """
        Complete ingestion workflow:
        1. Validate PDF (filename, extension, size, magic bytes)
        2. Ensure database/storage client is available
        3. Create document record in database ('processing')
        4. Upload original PDF to Supabase Storage
        5. Extract text page by page with PyMuPDF
        6. Generate chunks
        7. Generate Gemini embeddings
        8. Store chunks and vector embeddings in PostgreSQL
        9. Mark document as 'completed'
        """
        if file.size is not None and file.size > self.max_file_size_bytes:
            raise HTTPException(status_code=413, detail="PDF exceeds the upload size limit.")
        try:
            file_bytes = await file.read(self.max_file_size_bytes + 1)
        except Exception as exc:
            raise DocumentValidationError("Failed to read uploaded file.")

        # 1. Validate file format and content first
        sanitized_filename = self.validate_pdf_file(file.filename or "uploaded.pdf", file.content_type, file_bytes)
        file_size = len(file_bytes)
        doc_id = str(uuid.uuid4())
        storage_path = f"{user_id}/{doc_id}/{sanitized_filename}"

        # 2. Check Supabase client availability
        client = get_supabase_client()
        if not client:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Database/Storage service is not configured. Please set SUPABASE credentials in backend/.env",
            )

        # 1. Create document record
        doc_record = {
            "id": doc_id,
            "user_id": user_id,
            "filename": sanitized_filename,
            "storage_path": storage_path,
            "file_size": file_size,
            "status": "processing",
        }

        try:
            client.table("documents").insert(doc_record).execute()
        except Exception as exc:
            logger.error(f"Failed to create document record: {type(exc).__name__}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Database error creating document record.",
            )

        # 2. Upload to Supabase Storage
        try:
            bucket_name = settings.SUPABASE_STORAGE_BUCKET
            client.storage.from_(bucket_name).upload(
                path=storage_path,
                file=file_bytes,
                file_options={"content-type": "application/pdf", "upsert": "true"},
            )
            logger.info("Uploaded original PDF for %s.", doc_id)
        except Exception as exc:
            logger.error(f"Failed to upload PDF to storage: {type(exc).__name__}")
            self._cleanup_ingestion(client, doc_id, storage_path, "Storage upload failed.")
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"Failed to upload document to storage.",
            )

        # 3. Extract text, Chunk, Embed, and Store
        try:
            # PyMuPDF Extraction
            extraction_result = extract_text_from_pdf(file_bytes, sanitized_filename)

            # Chunking
            chunks = chunk_document(
                pages=extraction_result.pages,
                document_id=doc_id,
                filename=sanitized_filename,
            )

            if not chunks:
                raise PDFExtractionError("No valid chunks were generated from the document.")

            # Gemini Embeddings
            chunk_contents = [c.content for c in chunks]
            embeddings = await embedding_service.generate_chunk_embeddings(
                texts=chunk_contents, task_type="RETRIEVAL_DOCUMENT"
            )

            if len(embeddings) != len(chunks):
                raise EmbeddingError(
                    f"Generated {len(embeddings)} embeddings for {len(chunks)} chunks."
                )

            # 4. Insert chunks into document_chunks
            chunk_records = []
            for chunk, emb in zip(chunks, embeddings):
                chunk_records.append(
                    {
                        "document_id": doc_id,
                        "content": chunk.content,
                        "embedding": emb,
                        "page_number": chunk.page_number,
                        "chunk_index": chunk.chunk_index,
                        "metadata": chunk.metadata,
                    }
                )

            # Insert in batches of 50 to avoid payload limits
            batch_size = 50
            for i in range(0, len(chunk_records), batch_size):
                batch = chunk_records[i : i + batch_size]
                client.table("document_chunks").insert(batch).execute()

            # Mark completed
            updated_doc = (
                client.table("documents")
                .update({"status": "completed", "error_message": None})
                .eq("id", doc_id)
                .execute()
            )

            logger.info(
                f"Successfully ingested document {doc_id} with {len(chunks)} chunks."
            )

            return DocumentResponse(
                id=doc_id,
                user_id=user_id,
                filename=sanitized_filename,
                storage_path=storage_path,
                file_size=file_size,
                status="completed",
                chunk_count=len(chunks),
                created_at=updated_doc.data[0]["created_at"] if updated_doc.data else None,
            )

        except Exception as exc:
            if isinstance(exc, (ScannedPDFError, PDFExtractionError)):
                safe_error = str(exc)
            elif isinstance(exc, EmbeddingError):
                safe_error = "The embedding service could not process the document."
            else:
                safe_error = "Document processing failed."
            logger.error("Ingestion failed for %s: %s", doc_id, type(exc).__name__)
            self._cleanup_ingestion(client, doc_id, storage_path, safe_error)

            if isinstance(exc, ScannedPDFError):
                raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=safe_error)
            elif isinstance(exc, (PDFExtractionError, DocumentValidationError)):
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=safe_error)
            if isinstance(exc, EmbeddingError):
                raise HTTPException(status_code=502, detail=safe_error)
            raise HTTPException(status_code=500, detail=safe_error)

    def _cleanup_ingestion(self, client, doc_id: str, storage_path: str, safe_error: str) -> None:
        try:
            client.table("documents").update({"status": "failed", "error_message": safe_error}).eq("id", doc_id).execute()
        except Exception as exc:
            logger.warning("Failed to mark ingestion %s as failed: %s", doc_id, type(exc).__name__)

        try:
            client.table("document_chunks").delete().eq("document_id", doc_id).execute()
        except Exception as exc:
            logger.warning("Failed to clean up chunks for %s: %s", doc_id, type(exc).__name__)

        try:
            client.storage.from_(settings.SUPABASE_STORAGE_BUCKET).remove([storage_path])
        except Exception as exc:
            logger.warning("Failed to clean up storage for %s: %s", doc_id, type(exc).__name__)

    @staticmethod
    def _public_error(error: Optional[str]) -> Optional[str]:
        if error:
            return "Document ingestion failed. Try uploading the PDF again."
        return None

    async def list_documents(self, user_id: str) -> DocumentListResponse:
        """Lists all documents owned by user."""
        client = get_supabase_client()
        if not client:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Database service is not configured.",
            )

        try:
            # Query documents and count chunks
            res = (
                client.table("documents")
                .select("*, document_chunks(count)")
                .eq("user_id", user_id)
                .order("created_at", desc=True)
                .execute()
            )

            items: List[DocumentResponse] = []
            for row in res.data or []:
                chunk_count = 0
                if "document_chunks" in row and row["document_chunks"]:
                    chunk_count = row["document_chunks"][0].get("count", 0)
                items.append(
                    DocumentResponse(
                        id=row["id"],
                        user_id=row["user_id"],
                        filename=row["filename"],
                        storage_path=row["storage_path"],
                        file_size=row["file_size"],
                        status=row["status"],
                        error_message=self._public_error(row.get("error_message")),
                        chunk_count=chunk_count,
                        created_at=row["created_at"],
                        updated_at=row.get("updated_at"),
                    )
                )

            return DocumentListResponse(items=items, total=len(items))
        except Exception as exc:
            logger.error(f"Error listing documents for user {user_id}: {type(exc).__name__}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Database error listing documents.",
            )

    async def get_document(self, document_id: str, user_id: str) -> DocumentResponse:
        """Retrieves single document metadata and status with ownership check."""
        client = get_supabase_client()
        if not client:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Database service is not configured.",
            )

        try:
            res = (
                client.table("documents")
                .select("*, document_chunks(count)")
                .eq("id", document_id)
                .eq("user_id", user_id)
                .execute()
            )

            if not res.data:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Document with ID '{document_id}' not found or access denied.",
                )

            row = res.data[0]
            chunk_count = 0
            if "document_chunks" in row and row["document_chunks"]:
                chunk_count = row["document_chunks"][0].get("count", 0)

            return DocumentResponse(
                id=row["id"],
                user_id=row["user_id"],
                filename=row["filename"],
                storage_path=row["storage_path"],
                file_size=row["file_size"],
                status=row["status"],
                error_message=self._public_error(row.get("error_message")),
                chunk_count=chunk_count,
                created_at=row["created_at"],
                updated_at=row.get("updated_at"),
            )
        except HTTPException:
            raise
        except Exception as exc:
            logger.error(f"Error retrieving document {document_id}: {type(exc).__name__}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Database error retrieving document.",
            )

    async def delete_document(self, document_id: str, user_id: str) -> bool:
        """
        Deletes document, chunks (cascade delete), and stored PDF file from storage bucket.
        Enforces user ownership.
        """
        client = get_supabase_client()
        if not client:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Database service is not configured.",
            )

        # 1. Fetch document and verify ownership
        doc = await self.get_document(document_id, user_id)

        # 2. Delete storage file if path exists
        try:
            bucket_name = settings.SUPABASE_STORAGE_BUCKET
            client.storage.from_(bucket_name).remove([doc.storage_path])
            logger.info("Removed stored PDF for %s.", document_id)
        except Exception as exc:
            logger.warning("Storage removal failed for %s: %s", document_id, type(exc).__name__)
            raise HTTPException(status_code=502, detail="Could not remove the stored PDF. Try again.") from exc

        # 3. Delete from documents table (foreign key cascades to document_chunks)
        try:
            client.table("documents").delete().eq("id", document_id).eq("user_id", user_id).execute()
            logger.info(f"Deleted document record {document_id} and associated chunks.")
            return True
        except Exception as exc:
            logger.error(f"Database error deleting document {document_id}: {type(exc).__name__}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to delete document from database.",
            )


document_service = DocumentService()
