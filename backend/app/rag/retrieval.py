"""Vector Similarity Retrieval Service using pgvector"""
from dataclasses import dataclass
from typing import List, Dict, Any, Optional
from fastapi import HTTPException, status

from app.core.config import settings
from app.core.logging import logger
from app.database.supabase_client import get_supabase_client


class RetrievalError(Exception):
    """Raised when vector retrieval encounters an error."""
    pass


@dataclass
class RetrievedChunk:
    chunk_id: str
    document_id: str
    document_name: str
    content: str
    page_number: int
    chunk_index: int
    similarity: float
    metadata: Dict[str, Any]


class RetrievalService:
    """
    Handles similarity search against Supabase PostgreSQL pgvector,
    strictly enforcing ownership and document status.
    """

    def __init__(self):
        self.default_top_k = settings.TOP_K
        self.default_threshold = settings.SIMILARITY_THRESHOLD

    async def validate_document_access(
        self, user_id: str, document_ids: List[str]
    ) -> List[str]:
        """
        Validates that all requested document IDs:
        1. Exist
        2. Belong to the requesting user
        3. Have status 'completed'
        If any document is missing or unauthorized, raises HTTP 404 to avoid leaking existence.
        """
        if not document_ids:
            return []

        client = get_supabase_client()
        if not client:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Database service is not configured.",
            )

        unique_ids = list(set(document_ids))
        try:
            res = (
                client.table("documents")
                .select("id")
                .in_("id", unique_ids)
                .eq("user_id", user_id)
                .eq("status", "completed")
                .execute()
            )
            found_ids = {row["id"] for row in (res.data or [])}

            if len(found_ids) != len(unique_ids):
                # Unauthorized or non-existent document requested
                logger.warning(
                    f"User '{user_id}' requested access to invalid or unauthorized documents: "
                    f"Requested {unique_ids}, found {found_ids}"
                )
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="One or more requested documents were not found or access is denied.",
                )

            return unique_ids
        except HTTPException:
            raise
        except Exception as exc:
            logger.error(f"Error validating document access for user {user_id}: {type(exc).__name__}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Database error validating document scope.",
            )

    async def retrieve_relevant_chunks(
        self,
        query_embedding: List[float],
        user_id: str,
        document_ids: Optional[List[str]] = None,
        top_k: Optional[int] = None,
        similarity_threshold: Optional[float] = None,
    ) -> List[RetrievedChunk]:
        """
        Performs vector similarity search via Supabase pgvector stored procedure 'match_document_chunks'.
        Enforces user ownership, similarity threshold, and top-k limits.
        """
        client = get_supabase_client()
        if not client:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Database service is not configured.",
            )

        # Validate document scope if specified
        valid_doc_ids = None
        if document_ids:
            valid_doc_ids = await self.validate_document_access(user_id, document_ids)

        effective_top_k = top_k if top_k is not None else self.default_top_k
        effective_threshold = (
            similarity_threshold if similarity_threshold is not None else self.default_threshold
        )

        rpc_params = {
            "query_embedding": query_embedding,
            "match_threshold": float(effective_threshold),
            "match_count": int(effective_top_k),
            "filter_document_ids": valid_doc_ids,
            "filter_user_id": user_id,
        }

        try:
            logger.info(
                f"Executing pgvector search for user '{user_id}' (top_k={effective_top_k}, threshold={effective_threshold})"
            )
            response = client.rpc("match_document_chunks", rpc_params).execute()
            rows = response.data or []

            retrieved_chunks: List[RetrievedChunk] = []
            for row in rows:
                retrieved_chunks.append(
                    RetrievedChunk(
                        chunk_id=str(row.get("id")),
                        document_id=str(row.get("document_id")),
                        document_name=row.get("filename") or "document.pdf",
                        content=row.get("content", ""),
                        page_number=int(row.get("page_number", 1)),
                        chunk_index=int(row.get("chunk_index", 0)),
                        similarity=round(float(row.get("similarity", 0.0)), 4),
                        metadata=row.get("metadata") or {},
                    )
                )

            logger.info(
                f"Retrieved {len(retrieved_chunks)} relevant chunk(s) passing threshold {effective_threshold}."
            )
            return retrieved_chunks

        except Exception as exc:
            logger.error(f"Failed to execute vector search RPC: {type(exc).__name__}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Vector retrieval failed.",
            )


retrieval_service = RetrievalService()
