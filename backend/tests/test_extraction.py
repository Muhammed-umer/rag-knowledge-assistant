"""Unit tests for PDF extraction service"""
import pytest
import pymupdf as fitz
from app.rag.extraction import (
    extract_text_from_pdf,
    PDFExtractionError,
    ScannedPDFError,
)


def _create_sample_pdf(pages_text: list[str]) -> bytes:
    """Helper to generate an in-memory PDF with specified text per page."""
    doc = fitz.open()
    for text in pages_text:
        page = doc.new_page()
        if text:
            page.insert_text((50, 72), text)
    pdf_bytes = doc.tobytes()
    doc.close()
    return pdf_bytes


def test_extract_valid_multipage_pdf():
    pdf_bytes = _create_sample_pdf([
        "Introduction to Retrieval-Augmented Generation.",
        "Deep dive into pgvector and vector embeddings.",
        "Conclusion and citations reference.",
    ])

    result = extract_text_from_pdf(pdf_bytes, filename="test_doc.pdf")
    assert result.total_pages == 3
    assert result.non_empty_pages == 3
    assert len(result.pages) == 3

    # Check 1-indexed page preservation
    assert result.pages[0].page_number == 1
    assert "Retrieval-Augmented" in result.pages[0].text
    assert result.pages[1].page_number == 2
    assert "pgvector" in result.pages[1].text
    assert result.pages[2].page_number == 3
    assert "Conclusion" in result.pages[2].text


def test_extract_pdf_with_empty_page():
    pdf_bytes = _create_sample_pdf([
        "Page 1 has actual content.",
        "",  # Page 2 is empty
        "Page 3 has content too.",
    ])

    result = extract_text_from_pdf(pdf_bytes, filename="sparse.pdf")
    assert result.total_pages == 3
    assert result.non_empty_pages == 2
    assert len(result.pages) == 2

    # Original page numbers must be preserved
    assert result.pages[0].page_number == 1
    assert result.pages[1].page_number == 3


def test_scanned_pdf_detection():
    # PDF with blank pages (no extractable text)
    pdf_bytes = _create_sample_pdf(["", "   ", "\n\n"])

    with pytest.raises(ScannedPDFError) as exc_info:
        extract_text_from_pdf(pdf_bytes, filename="scanned.pdf")
    assert "contains no extractable text" in str(exc_info.value)
    assert "OCR" in str(exc_info.value)


def test_empty_bytes_raises_error():
    with pytest.raises(PDFExtractionError) as exc_info:
        extract_text_from_pdf(b"", filename="empty.pdf")
    assert "empty" in str(exc_info.value).lower()


def test_corrupted_pdf_raises_error():
    with pytest.raises(PDFExtractionError) as exc_info:
        extract_text_from_pdf(b"This is completely invalid PDF content without headers", filename="bad.pdf")
    assert "Corrupted or invalid" in str(exc_info.value)
