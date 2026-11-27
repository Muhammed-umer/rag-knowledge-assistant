"""RAG Pipeline Orchestrator"""
from typing import Optional, List
from fastapi import HTTPException, status

from app.core.config import settings
from app.core.logging import logger
from app.schemas.chat import ChatRequest, ChatResponse, RetrievalMetadata
from app.services.embedding_service import embedding_service, EmbeddingError
from app.services.generation_service import generation_service, GenerationError
from app.services.conversation_service import conversation_service
from app.rag.retrieval import retrieval_service, RetrievedChunk
from app.rag.prompts import build_rag_messages
from app.rag.citations import assemble_citations

NO_CONTEXT_FALLBACK_ANSWER = (
    "I couldn't find sufficient information about this question in your uploaded documents."
)


class RAGPipeline:
    """
    Coordinates the complete RAG lifecycle:
    1. Validate input & conversation scope
    2. Generate query embedding (Gemini)
    3. Retrieve relevant chunks (pgvector)
    4. Guard against missing/low-similarity context
    5. Construct grounded prompt with anti-injection defenses
    6. Generate completion via OpenRouter (Nemotron)
    7. Assemble verifiable source citations from retrieved chunk metadata
    8. Persist conversation history
    """

    async def answer_question(self, request: ChatRequest, user_id: str) -> ChatResponse:
        question = request.question.strip()
        if not question:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Question cannot be empty.",
            )

        # 1. Establish or validate conversation
        conversation_id = await conversation_service.get_or_create_conversation(
            user_id=user_id,
            conversation_id=request.conversation_id,
            title=question,
        )

        # 2. Generate query embedding using Gemini
        try:
            logger.info(f"Generating query embedding for user '{user_id}'...")
            query_embedding = await embedding_service.generate_query_embedding(question)
        except EmbeddingError as emb_err:
            logger.error(f"Failed to generate query embedding: {type(emb_err).__name__}")
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="Embedding provider request failed.",
            )

        # 3. Retrieve relevant chunks from Supabase pgvector
        retrieved_chunks = await retrieval_service.retrieve_relevant_chunks(
            query_embedding=query_embedding,
            user_id=user_id,
            document_ids=request.document_ids or None,
            top_k=settings.TOP_K,
            similarity_threshold=settings.SIMILARITY_THRESHOLD,
        )

        retrieval_metadata = RetrievalMetadata(
            chunks_retrieved=len(retrieved_chunks),
            similarity_threshold=settings.SIMILARITY_THRESHOLD,
            top_k=settings.TOP_K,
        )

        # 4. If no relevant chunks pass threshold, return standard refusal without calling LLM
        if not retrieved_chunks:
            logger.info("No relevant chunks found above similarity threshold; returning fallback.")
            await conversation_service.save_messages(
                conversation_id=conversation_id,
                user_question=question,
                assistant_answer=NO_CONTEXT_FALLBACK_ANSWER,
                citations=[],
            )
            return ChatResponse(
                answer=NO_CONTEXT_FALLBACK_ANSWER,
                conversation_id=conversation_id,
                citations=[],
                retrieval=retrieval_metadata,
            )

        # 5. Retrieve recent conversation history
        history = await conversation_service.get_conversation_history(
            user_id=user_id,
            conversation_id=conversation_id,
            limit=settings.MAX_CONVERSATION_HISTORY,
        )

        # 6. Build grounded prompt messages
        messages = build_rag_messages(
            question=question,
            retrieved_chunks=retrieved_chunks,
            conversation_history=history,
        )

        # 7. Generate completion via OpenRouter
        try:
            logger.info("Calling OpenRouter for grounded answer generation...")
            answer = await generation_service.generate_completion(messages)
        except GenerationError as gen_err:
            logger.error(f"Failed to generate answer from OpenRouter: {type(gen_err).__name__}")
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="Generation provider request failed.",
            )

        # 8. Assemble verifiable source citations from retrieved chunk metadata
        citations = assemble_citations(retrieved_chunks)

        # 9. Persist conversation turns in database
        await conversation_service.save_messages(
            conversation_id=conversation_id,
            user_question=question,
            assistant_answer=answer,
            citations=citations,
        )

        return ChatResponse(
            answer=answer,
            conversation_id=conversation_id,
            citations=citations,
            retrieval=retrieval_metadata,
        )


rag_pipeline = RAGPipeline()
