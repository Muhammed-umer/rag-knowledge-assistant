"""Text Chunking Module for RAG Pipeline"""
from dataclasses import dataclass
from typing import List, Dict, Any, Optional
from app.rag.extraction import ExtractedPage
from app.core.config import settings
from app.core.logging import logger


@dataclass
class TextChunk:
    document_id: str
    content: str
    page_number: int
    chunk_index: int
    metadata: Dict[str, Any]


def _split_text(text: str, max_chars: int, overlap_chars: int) -> List[str]:
    """
    Recursively splits text into chunks of at most `max_chars` with `overlap_chars` overlap.
    Uses paragraph breaks, line breaks, sentence endings, and word boundaries.
    """
    if len(text) <= max_chars:
        return [text] if text.strip() else []

    separators = ["\n\n", "\n", ". ", "? ", "! ", "; ", ", ", " "]

    def _split_recursive(text_to_split: str, sep_idx: int = 0) -> List[str]:
        if not text_to_split.strip():
            return []
        if len(text_to_split) <= max_chars or sep_idx >= len(separators):
            # If still too long and no more separators, hard break
            if len(text_to_split) > max_chars:
                return [
                    text_to_split[i : i + max_chars].strip()
                    for i in range(0, len(text_to_split) - overlap_chars, max_chars - overlap_chars)
                    if text_to_split[i : i + max_chars].strip()
                ]
            return [text_to_split.strip()]

        sep = separators[sep_idx]
        parts = text_to_split.split(sep)
        chunks: List[str] = []
        current_chunk: List[str] = []
        current_len = 0

        for part in parts:
            part_len = len(part) + (len(sep) if current_chunk else 0)
            if current_len + part_len <= max_chars:
                current_chunk.append(part)
                current_len += part_len
            else:
                if current_chunk:
                    joined = sep.join(current_chunk).strip()
                    if joined:
                        chunks.append(joined)
                    # Prepare next chunk with overlap if possible
                    overlap_tokens = []
                    overlap_len = 0
                    for token in reversed(current_chunk):
                        if overlap_len + len(token) + len(sep) <= overlap_chars:
                            overlap_tokens.insert(0, token)
                            overlap_len += len(token) + len(sep)
                        else:
                            break
                    current_chunk = overlap_tokens
                    current_len = overlap_len

                # If single part itself exceeds max_chars, split it with next separator
                if len(part) > max_chars:
                    sub_chunks = _split_recursive(part, sep_idx + 1)
                    chunks.extend(sub_chunks)
                    current_chunk = []
                    current_len = 0
                else:
                    while current_chunk and current_len + len(part) > max_chars:
                        current_len -= len(current_chunk.pop(0)) + len(sep)
                    current_chunk.append(part)
                    current_len += len(part)

        if current_chunk:
            joined = sep.join(current_chunk).strip()
            if joined:
                chunks.append(joined)

        return chunks

    return _split_recursive(text)


def chunk_document(
    pages: List[ExtractedPage],
    document_id: str,
    filename: str = "",
    chunk_size: Optional[int] = None,
    chunk_overlap: Optional[int] = None,
) -> List[TextChunk]:
    """
    Chunks extracted pages into manageable pieces while preserving:
    - document_id
    - page_number (preserves exact source page for citations)
    - chunk_index (sequential global index within document)
    - metadata (character bounds, filename, source info)
    """
    effective_chunk_size = chunk_size or settings.CHUNK_SIZE
    effective_chunk_overlap = settings.CHUNK_OVERLAP if chunk_overlap is None else chunk_overlap

    if effective_chunk_overlap >= effective_chunk_size:
        raise ValueError(
            f"CHUNK_OVERLAP ({effective_chunk_overlap}) must be strictly less than CHUNK_SIZE ({effective_chunk_size})"
        )

    all_chunks: List[TextChunk] = []
    global_chunk_idx = 0

    for page in pages:
        if not page.text.strip():
            continue

        raw_chunks = _split_text(page.text, effective_chunk_size, effective_chunk_overlap)

        for local_idx, chunk_text in enumerate(raw_chunks):
            cleaned = chunk_text.strip()
            if not cleaned:
                continue

            metadata = {
                "source_file": filename,
                "page_number": page.page_number,
                "chunk_index": global_chunk_idx,
                "local_page_chunk_index": local_idx,
                "char_length": len(cleaned),
            }

            all_chunks.append(
                TextChunk(
                    document_id=document_id,
                    content=cleaned,
                    page_number=page.page_number,
                    chunk_index=global_chunk_idx,
                    metadata=metadata,
                )
            )
            global_chunk_idx += 1

    logger.info(
        f"Chunked document '{document_id}' ({len(pages)} pages) into {len(all_chunks)} chunks "
        f"(size={effective_chunk_size}, overlap={effective_chunk_overlap})."
    )
    return all_chunks
