"""Unit tests for prompt construction and citation handling"""
import pytest
from app.rag.retrieval import RetrievedChunk
from app.rag.prompts import build_rag_messages, format_context_block, RAG_SYSTEM_PROMPT
from app.rag.citations import assemble_citations, Citation


def _create_sample_chunk(chunk_id: str, doc_name: str, page_num: int, content: str, similarity: float = 0.85):
    return RetrievedChunk(
        chunk_id=chunk_id,
        document_id=f"doc-{chunk_id}",
        document_name=doc_name,
        content=content,
        page_number=page_num,
        chunk_index=0,
        similarity=similarity,
        metadata={"source": doc_name},
    )


def test_format_context_block():
    chunks = [
        _create_sample_chunk("c1", "manual.pdf", 3, "PyMuPDF extracts text accurately."),
        _create_sample_chunk("c2", "specs.pdf", 12, "pgvector stores 768-dimensional embeddings."),
    ]

    context = format_context_block(chunks)
    assert "manual.pdf" in context
    assert "Page Number: 3" in context
    assert "PyMuPDF extracts text accurately." in context
    assert "specs.pdf" in context
    assert "Page Number: 12" in context
    assert "pgvector stores 768-dimensional" in context


def test_format_context_block_empty():
    assert "No relevant context" in format_context_block([])


def test_build_rag_messages():
    chunks = [_create_sample_chunk("c1", "doc.pdf", 1, "Fact A.")]
    history = [
        {"role": "user", "content": "Previous question"},
        {"role": "assistant", "content": "Previous answer"},
    ]

    messages = build_rag_messages(
        question="What is Fact A?",
        retrieved_chunks=chunks,
        conversation_history=history,
    )

    # 1 system + 2 history + 1 current user prompt = 4 messages
    assert len(messages) == 4
    assert messages[0]["role"] == "system"
    assert "UNTRUSTED DATA" in messages[0]["content"]
    assert messages[1]["content"] == "Previous question"
    assert messages[2]["content"] == "Previous answer"
    assert messages[3]["role"] == "user"
    assert "What is Fact A?" in messages[3]["content"]
    assert "Fact A." in messages[3]["content"]


def test_assemble_citations_preserves_metadata():
    chunks = [
        _create_sample_chunk("c1", "doc1.pdf", 4, "The system architecture uses microservices."),
        _create_sample_chunk("c2", "doc2.pdf", 8, "FastAPI handles routing and validation."),
    ]

    citations = assemble_citations(chunks)
    assert len(citations) == 2
    assert citations[0].document_name == "doc1.pdf"
    assert citations[0].page_number == 4
    assert citations[0].chunk_id == "c1"
    assert "microservices" in citations[0].excerpt

    assert citations[1].document_name == "doc2.pdf"
    assert citations[1].page_number == 8
    assert citations[1].chunk_id == "c2"


def test_assemble_citations_deduplicates():
    chunks = [
        _create_sample_chunk("c1", "doc1.pdf", 4, "Same content excerpt."),
        _create_sample_chunk("c1", "doc1.pdf", 4, "Same content excerpt."),
    ]

    citations = assemble_citations(chunks)
    assert len(citations) == 1
    assert citations[0].chunk_id == "c1"
