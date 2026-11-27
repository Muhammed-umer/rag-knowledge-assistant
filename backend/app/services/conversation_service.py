"""Conversation Management and History Persistence Service"""
import uuid
from typing import List, Dict, Any, Optional
from fastapi import HTTPException, status
from app.core.config import settings
from app.core.logging import logger
from app.database.supabase_client import get_supabase_client
from app.rag.citations import Citation


class ConversationService:
    """
    Manages conversations and message persistence in Supabase,
    enforcing user ownership on all operations.
    """

    def __init__(self):
        self.default_history_limit = settings.MAX_CONVERSATION_HISTORY

    async def get_or_create_conversation(
        self,
        user_id: str,
        conversation_id: Optional[str] = None,
        title: Optional[str] = None,
    ) -> str:
        """
        Validates existing conversation ownership or creates a new conversation record.
        If an existing conversation ID does not belong to the user, raises HTTP 404.
        """
        client = get_supabase_client()
        if not client:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Database service is not configured.",
            )

        if conversation_id:
            try:
                res = (
                    client.table("conversations")
                    .select("id")
                    .eq("id", conversation_id)
                    .eq("user_id", user_id)
                    .execute()
                )
                if not res.data:
                    logger.warning(
                        f"User '{user_id}' attempted to access non-existent or unauthorized conversation '{conversation_id}'."
                    )
                    raise HTTPException(
                        status_code=status.HTTP_404_NOT_FOUND,
                        detail="Conversation not found or access denied.",
                    )
                return conversation_id
            except HTTPException:
                raise
            except Exception as exc:
                logger.error(f"Error checking conversation '{conversation_id}': {type(exc).__name__}")
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail=f"Database error checking conversation.",
                )

        # Create new conversation
        new_id = str(uuid.uuid4())
        clean_title = (title[:60] + "...") if title and len(title) > 60 else (title or "New Conversation")
        conv_record = {
            "id": new_id,
            "user_id": user_id,
            "title": clean_title,
        }

        try:
            client.table("conversations").insert(conv_record).execute()
            logger.info(f"Created new conversation '{new_id}' for user '{user_id}'.")
            return new_id
        except Exception as exc:
            logger.error(f"Failed to create conversation: {type(exc).__name__}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Database error creating conversation.",
            )

    async def get_conversation_history(
        self,
        user_id: str,
        conversation_id: str,
        limit: Optional[int] = None,
    ) -> List[Dict[str, str]]:
        """
        Retrieves recent messages formatted for LLM context:
        [{"role": "user"|"assistant", "content": "..."}]
        """
        client = get_supabase_client()
        if not client:
            return []

        effective_limit = limit or self.default_history_limit

        try:
            # First ensure ownership
            conv_check = (
                client.table("conversations")
                .select("id")
                .eq("id", conversation_id)
                .eq("user_id", user_id)
                .execute()
            )
            if not conv_check.data:
                return []

            # Retrieve messages ordered by created_at DESC, then reverse to chronological
            res = (
                client.table("messages")
                .select("role, content")
                .eq("conversation_id", conversation_id)
                .order("created_at", desc=True)
                .limit(effective_limit)
                .execute()
            )

            chronological_messages = list(reversed(res.data or []))
            return [
                {"role": row["role"], "content": row["content"]}
                for row in chronological_messages
                if row.get("role") in ["user", "assistant"]
            ]
        except Exception as exc:
            logger.warning(f"Error retrieving conversation history for '{conversation_id}': {type(exc).__name__}")
            return []

    async def save_messages(
        self,
        conversation_id: str,
        user_question: str,
        assistant_answer: str,
        citations: List[Citation],
    ) -> None:
        """
        Persists both user question and assistant answer with citations in the messages table.
        """
        client = get_supabase_client()
        if not client:
            raise HTTPException(status_code=503, detail="Message storage is unavailable.")

        citations_payload = [c.model_dump() for c in citations]

        messages_to_insert = [
            {
                "conversation_id": conversation_id,
                "role": "user",
                "content": user_question,
                "citations": [],
            },
            {
                "conversation_id": conversation_id,
                "role": "assistant",
                "content": assistant_answer,
                "citations": citations_payload,
            },
        ]

        try:
            client.table("messages").insert(messages_to_insert).execute()
        except Exception as exc:
            logger.error("Message persistence failed: %s", type(exc).__name__)
            raise HTTPException(status_code=503, detail="Could not save the conversation turn.") from exc

        try:
            # Touch conversation updated_at
            client.table("conversations").update(
                {"updated_at": "now()"}
            ).eq("id", conversation_id).execute()
            logger.info(f"Saved user and assistant messages for conversation '{conversation_id}'.")
        except Exception as exc:
            logger.warning(f"Could not update timestamp for conversation '{conversation_id}': {type(exc).__name__}")

    async def list_conversations(self, user_id: str) -> List[Dict[str, Any]]:
        """Lists all conversations owned by user."""
        client = get_supabase_client()
        if not client:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Database service is not configured.",
            )

        try:
            res = (
                client.table("conversations")
                .select("*, messages(count)")
                .eq("user_id", user_id)
                .order("created_at", desc=True)
                .execute()
            )
            items = []
            for row in res.data or []:
                msg_count = 0
                if "messages" in row and row["messages"]:
                    msg_count = row["messages"][0].get("count", 0)
                items.append(
                    {
                        "id": row["id"],
                        "user_id": row["user_id"],
                        "title": row["title"],
                        "created_at": row["created_at"],
                        "updated_at": row.get("updated_at"),
                        "message_count": msg_count,
                    }
                )
            return items
        except Exception as exc:
            logger.error(f"Error listing conversations for user '{user_id}': {type(exc).__name__}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Database error listing conversations.",
            )

    async def get_conversation_detail(self, user_id: str, conversation_id: str) -> Dict[str, Any]:
        """Retrieves a single conversation and its full messages history."""
        client = get_supabase_client()
        if not client:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Database service is not configured.",
            )

        try:
            conv_res = (
                client.table("conversations")
                .select("*")
                .eq("id", conversation_id)
                .eq("user_id", user_id)
                .execute()
            )
            if not conv_res.data:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Conversation not found or access denied.",
                )

            conv = conv_res.data[0]
            msg_res = (
                client.table("messages")
                .select("*")
                .eq("conversation_id", conversation_id)
                .order("created_at", desc=False)
                .execute()
            )

            messages = msg_res.data or []
            return {
                "conversation": {
                    "id": conv["id"],
                    "user_id": conv["user_id"],
                    "title": conv["title"],
                    "created_at": conv["created_at"],
                    "updated_at": conv.get("updated_at"),
                    "message_count": len(messages),
                },
                "messages": messages,
            }
        except HTTPException:
            raise
        except Exception as exc:
            logger.error(f"Error retrieving conversation '{conversation_id}': {type(exc).__name__}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Database error retrieving conversation.",
            )

    async def delete_conversation(self, user_id: str, conversation_id: str) -> bool:
        """Deletes a conversation and its messages with ownership check."""
        client = get_supabase_client()
        if not client:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Database service is not configured.",
            )

        # Ownership verification
        await self.get_or_create_conversation(user_id=user_id, conversation_id=conversation_id)

        try:
            client.table("conversations").delete().eq("id", conversation_id).eq("user_id", user_id).execute()
            logger.info(f"Deleted conversation '{conversation_id}' for user '{user_id}'.")
            return True
        except Exception as exc:
            logger.error(f"Error deleting conversation '{conversation_id}': {type(exc).__name__}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Database error deleting conversation.",
            )


conversation_service = ConversationService()
