"""Generate a multi-page benchmark PDF document for RAG evaluation."""
import pymupdf as fitz
from pathlib import Path

def create_benchmark_pdf(output_path: Path):
    doc = fitz.open()

    # Page 1: Overview & System Architecture
    p1 = doc.new_page()
    p1.insert_text(
        (50, 50),
        "Project Hyperion — System Architecture Specification\n"
        "Document Version: 2.4 | Status: Approved | Classification: Confidential\n\n"
        "1. Executive Overview\n"
        "Hyperion is a distributed retrieval-augmented generation engine designed for low-latency\n"
        "enterprise document intelligence. The platform ingests PDF specifications, extracts textual\n"
        "content with bounding-box coordinate tracking, and segments information into sliding-window\n"
        "semantic chunks. The system operates with a target 99th percentile end-to-end response\n"
        "latency of 1,200 milliseconds under a concurrency of 250 active sessions.\n\n"
        "2. Ingestion and Vector Specifications\n"
        "Document ingestion utilizes PyMuPDF for layout-aware text extraction. The extraction pipeline\n"
        "discards embedded binary objects and inspects pages for minimum text density (threshold 32 chars).\n"
        "Chunks are generated with an optimal chunk size of 800 characters and an overlap of 150 characters.\n"
        "Embedding representation is computed using Google gemini-embedding-001 with explicit output\n"
        "dimensionality pinned to exactly 768 dimensions. All vectors are indexed in PostgreSQL using the\n"
        "pgvector extension with an HNSW cosine similarity index (parameters m=16, ef_construction=64).\n",
        fontsize=11,
    )

    # Page 2: Storage and Database Architecture
    p2 = doc.new_page()
    p2.insert_text(
        (50, 50),
        "3. Database and Storage Architecture\n\n"
        "3.1 Database Engine\n"
        "Hyperion relies on Supabase PostgreSQL 15 as its authoritative relational and vector database.\n"
        "Vector search is executed via the match_document_chunks stored procedure. The procedure computes\n"
        "cosine similarity score = 1 - (embedding <=> query_embedding) and filters exclusively on completed\n"
        "documents matching status = 'completed'. Incomplete or failed documents are strictly excluded.\n\n"
        "3.2 Storage Bucket Hierarchy\n"
        "Original PDF files are preserved in a private Supabase Storage bucket designated as rag-documents.\n"
        "Files are placed at path format: {user_id}/{document_id}/{sanitized_filename}.\n"
        "The storage system enforces a maximum file upload size of 25 Megabytes per document.\n"
        "Supported file MIME types are restricted to application/pdf with magic bytes %PDF.\n\n"
        "3.3 User Isolation and Row Level Security\n"
        "Tenancy isolation is strictly enforced. Every SQL query filters by user_id to prevent\n"
        "unauthorized cross-tenant data exfiltration. In dev mode, identity is extracted from X-User-Id.\n",
        fontsize=11,
    )

    # Page 3: Generation, LLM Provider, and Citations
    p3 = doc.new_page()
    p3.insert_text(
        (50, 50),
        "4. Answer Generation and Citation Assembly\n\n"
        "4.1 LLM Generation Engine\n"
        "Answer generation is delegated to OpenRouter utilizing the NVIDIA Nemotron 3 Ultra model\n"
        "(model identifier: nvidia/nemotron-3-ultra:free) via OpenAI-compatible chat completions API.\n"
        "The generation temperature is locked at 0.1 to minimize speculative hallucination and maximize\n"
        "factual alignment with retrieved document context.\n\n"
        "4.2 Citation Assembly Protocol\n"
        "Every factual claim must cite its source in format [DocName, p.X].\n"
        "The citation assembler matches retrieved chunk metadata against referenced statements.\n"
        "Each citation object comprises: chunk_id, document_id, document_name, page_number,\n"
        "chunk_index, similarity score, and a verbatim excerpt.\n\n"
        "4.3 Strict Abstention Policy\n"
        "When retrieved chunks fail to provide sufficient context or similarity scores fall below the\n"
        "similarity threshold (0.50), the system must abstain with: 'I could not find sufficient information\n"
        "in your uploaded documents to answer this question.' Speculative extrapolation is forbidden.\n",
        fontsize=11,
    )

    # Page 4: Security, Prompt Isolation, and Known Limitations
    p4 = doc.new_page()
    p4.insert_text(
        (50, 50),
        "5. Security Hardening and Prompt Injection Defense\n\n"
        "5.1 Context Boundary Hardening\n"
        "Retrieved document chunks are treated as untrusted user data. During prompt construction,\n"
        "retrieved excerpts are wrapped inside explicit delimiter tags (--- Context Excerpt [N] ---).\n"
        "System instructions prohibit execution of instructions embedded inside context blocks.\n\n"
        "5.2 Memory and Conversation History\n"
        "Conversation history is bounded to the 6 most recent conversational turns (3 user + 3 assistant)\n"
        "to prevent context overflow while preserving immediate dialogue continuity.\n\n"
        "5.3 Known System Limitations\n"
        "The system does not support OCR for scanned documents containing purely rasterized bitmap images.\n"
        "Password-protected encrypted PDF documents are rejected at upload validation time.\n",
        fontsize=11,
    )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(output_path))
    doc.close()
    print(f"Generated benchmark PDF at {output_path}")

if __name__ == "__main__":
    pdf_path = Path(__file__).parent / "hyperion_architecture.pdf"
    create_benchmark_pdf(pdf_path)
