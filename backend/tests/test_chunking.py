"""Unit tests for text chunking module"""
import pytest
from app.rag.extraction import ExtractedPage
from app.rag.chunking import chunk_document, _split_text


def test_split_text_respects_size_and_overlap():
    sample_text = (
        "Paragraph one is about machine learning foundations. "
        "It covers neural networks and loss functions.\n\n"
        "Paragraph two delves into vector spaces and cosine similarity. "
        "Cosine similarity measures the cosine of the angle between two non-zero vectors.\n\n"
        "Paragraph three summarizes the retrieval augmented generation architecture."
    )

    chunks = _split_text(sample_text, max_chars=120, overlap_chars=30)
    assert len(chunks) > 1

    # Verify every chunk is under max_chars and non-empty
    for c in chunks:
        assert len(c) <= 120
        assert len(c.strip()) > 0


def test_chunk_document_metadata_preservation():
    pages = [
        ExtractedPage(page_number=1, text="Page one text about databases.", char_count=30),
        ExtractedPage(page_number=2, text="Page two text about vector indexing.", char_count=36),
    ]

    chunks = chunk_document(
        pages=pages,
        document_id="doc-1234",
        filename="manual.pdf",
        chunk_size=500,
        chunk_overlap=50,
    )

    assert len(chunks) == 2
    # Chunk 0
    assert chunks[0].document_id == "doc-1234"
    assert chunks[0].page_number == 1
    assert chunks[0].chunk_index == 0
    assert chunks[0].metadata["source_file"] == "manual.pdf"
    assert chunks[0].metadata["page_number"] == 1
    assert chunks[0].metadata["chunk_index"] == 0

    # Chunk 1
    assert chunks[1].document_id == "doc-1234"
    assert chunks[1].page_number == 2
    assert chunks[1].chunk_index == 1
    assert chunks[1].metadata["page_number"] == 2


def test_chunk_document_overlap_validation():
    pages = [ExtractedPage(page_number=1, text="Sample text", char_count=11)]
    with pytest.raises(ValueError) as exc:
        chunk_document(pages, "doc-1", chunk_size=100, chunk_overlap=100)
    assert "CHUNK_OVERLAP" in str(exc.value)


def test_no_empty_chunks_produced():
    pages = [
        ExtractedPage(page_number=1, text="   \n\n   \t  ", char_count=10),
        ExtractedPage(page_number=2, text="Real content that should produce one chunk.", char_count=43),
    ]
    chunks = chunk_document(pages, "doc-empty-check", chunk_size=200, chunk_overlap=20)
    assert len(chunks) == 1
    assert chunks[0].page_number == 2
    assert "Real content" in chunks[0].content


def test_long_unbroken_text_does_not_repeat_last_overlap():
    from app.rag.chunking import _split_text

    text = "a" * 1000 + "b" * 800
    assert _split_text(text, 1000, 200) == [text[:1000], text[800:]]
    assert all(len(chunk) <= 100 for chunk in _split_text("a" * 80 + " " + "b" * 95, 100, 20))
