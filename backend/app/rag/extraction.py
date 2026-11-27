"""PDF Extraction Service using PyMuPDF (fitz)"""
from dataclasses import dataclass
from typing import List, Optional
import pymupdf as fitz
from app.core.logging import logger


class PDFExtractionError(Exception):
    """Raised when PDF extraction fails due to parsing, encryption or corruption."""
    pass


class ScannedPDFError(PDFExtractionError):
    """Raised when PDF contains no extractable text (e.g. scanned document requiring OCR)."""
    pass


@dataclass
class ExtractedPage:
    page_number: int  # 1-indexed
    text: str
    char_count: int


@dataclass
class ExtractionResult:
    filename: str
    total_pages: int
    non_empty_pages: int
    total_characters: int
    pages: List[ExtractedPage]


def extract_text_from_pdf(file_bytes: bytes, filename: str = "document.pdf") -> ExtractionResult:
    """
    Safely opens and extracts text page-by-page from a PDF byte stream using PyMuPDF.

    - Preserves 1-indexed page numbers.
    - Gracefully skips empty pages while tracking original page numbers.
    - Rejects encrypted/password-protected PDFs.
    - Detects scanned PDFs where no extractable text exists.
    """
    if not file_bytes:
        raise PDFExtractionError("PDF file byte stream is empty.")

    try:
        doc = fitz.open(stream=file_bytes, filetype="pdf")
    except Exception as exc:
        logger.error(f"Failed to open PDF stream with error {type(exc).__name__}")
        raise PDFExtractionError("Corrupted or invalid PDF format.") from exc

    try:
        if doc.is_encrypted:
            raise PDFExtractionError("The uploaded PDF is password-protected or encrypted.")

        total_pages = len(doc)
        if total_pages == 0:
            raise PDFExtractionError("The PDF document contains 0 pages.")

        extracted_pages: List[ExtractedPage] = []
        total_chars = 0

        for page_idx in range(total_pages):
            page_num = page_idx + 1
            try:
                page = doc[page_idx]
                text = page.get_text("text") or ""
                # Clean up whitespace while preserving paragraphs
                clean_text = text.strip()
                char_count = len(clean_text)

                if char_count > 0:
                    extracted_pages.append(
                        ExtractedPage(
                            page_number=page_num,
                            text=clean_text,
                            char_count=char_count,
                        )
                    )
                    total_chars += char_count
                else:
                    logger.debug(f"Page {page_num} has no extractable text.")
            except Exception as page_exc:
                logger.warning(f"Error extracting page {page_num} due to {type(page_exc).__name__}")

        # Detect scanned PDFs (no extractable text across all pages)
        if total_chars == 0 or len(extracted_pages) == 0:
            raise ScannedPDFError(
                f"PDF '{filename}' contains no extractable text ({total_pages} page(s)). "
                "Scanned documents require OCR, which is not currently supported."
            )

        logger.info(
            f"Successfully extracted PDF: {len(extracted_pages)}/{total_pages} "
            f"pages have text ({total_chars} total characters)."
        )

        return ExtractionResult(
            filename=filename,
            total_pages=total_pages,
            non_empty_pages=len(extracted_pages),
            total_characters=total_chars,
            pages=extracted_pages,
        )
    finally:
        doc.close()
