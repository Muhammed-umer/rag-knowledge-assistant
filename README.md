# RAG Knowledge Assistant

A local portfolio application for asking questions about uploaded PDFs. The Next.js interface supports PDF upload and management, document-scoped chat, source excerpts with page numbers, and conversation history. The FastAPI backend coordinates PyMuPDF, Google Gemini embeddings, Supabase PostgreSQL and Storage, and OpenRouter generation.

## Architecture

```mermaid
flowchart LR
    UI[Next.js and TypeScript] -->|REST with development identity| API[FastAPI]
    API --> PDF[PyMuPDF and page-aware chunking]
    API --> Gemini[Gemini embeddings]
    API --> DB[(Supabase PostgreSQL and pgvector)]
    API --> Storage[Private PDF Storage]
    API --> Model[OpenRouter completion]
```

Uploads are validated and extracted page by page. The backend generates Gemini embeddings for overlapping chunks and stores vectors in pgvector. Chat embeds the question, filters by owner and selected documents, and retrieves completed-document chunks above the similarity threshold. The backend sends those excerpts and recent conversation context to OpenRouter. It attaches source metadata from retrieval and saves the user and assistant turns. When retrieval finds no qualifying chunks, the backend skips generation and returns an abstention.

| Table | Purpose |
| --- | --- |
| `documents` | Owner, metadata, Storage path, and ingestion status |
| `document_chunks` | Document foreign key, excerpt, page, chunk position, and `vector(768)` |
| `conversations` | Owner, title, and timestamps |
| `messages` | Conversation foreign key, messages, and citation snapshots |

## Local setup

Use Python 3.12 and Node.js 24. Create a disposable Supabase project for the demo. Apply both files in `supabase/migrations` in version order to that project. The second migration restricts development data and the retrieval function to the backend service role and enforces the private `rag-documents` bucket. Review migration history before applying it to an existing project.

From the repository root in PowerShell:

```powershell
Copy-Item backend/.env.example backend/.env
Copy-Item frontend/.env.local.example frontend/.env.local
py -3.12 -m venv backend/venv
backend/venv/Scripts/python.exe -m pip install -r backend/requirements.txt
npm.cmd ci --prefix frontend
```

Copy environment files only when creating a fresh checkout. Configure `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY`, `GEMINI_API_KEY`, and `OPENROUTER_API_KEY` in the backend. Set the provider models to models available to your account and keep `EMBEDDING_DIMENSION=768` to match the schema. Keep the Storage bucket name at `rag-documents` with the supplied migrations. The frontend uses `NEXT_PUBLIC_API_BASE_URL` and an optional `NEXT_PUBLIC_DEV_USER_ID`. Browser configuration contains no provider credentials. The backend example also documents CORS, upload, chunking, retrieval, and generation settings.

Run the servers in separate terminals:

```powershell
Set-Location backend
venv/Scripts/python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

```powershell
npm.cmd run dev --prefix frontend -- --hostname localhost
```

Open `http://localhost:3000`. The backend exposes `/docs` and `/health` on port 8000. Health checks documents-table access and bucket visibility. Gemini and OpenRouter configuration is reported without sending a model request.

## Checks

```powershell
backend/venv/Scripts/python.exe -m pytest backend
npm.cmd run test --prefix frontend
frontend/node_modules/.bin/tsc.cmd --project frontend/tsconfig.json --incremental false
npm.cmd run build --prefix frontend
backend/venv/Scripts/python.exe backend/evaluation/evaluate_rag.py
```

The evaluation uses the checked-in synthetic PDF, lexical retrieval, and an extractive baseline. Its report measures page retrieval, reference-fact matches, source-page correctness, and abstention on the fixture. Measure production retrieval and generated-answer quality separately against a disposable Supabase project and live providers.

## Security and limitations

- Run only on loopback with public or synthetic PDFs. `X-User-Id` is a selectable local development identity. The backend refuses startup and protected requests outside development mode. Supabase JWT authentication is pending.
- The service role bypasses RLS. Server queries enforce ownership, and the lockdown migration removes direct anon and authenticated access to the development tables. Keep the service-role key on the backend.
- Selected excerpts and recent conversation turns are sent to the configured providers. Prompt instructions treat document text, questions, and history as untrusted. Prompt injection and unsupported model claims remain possible. Citations identify retrieved excerpts and can include material the answer did not use.
- Scanned image-only PDFs require OCR and receive HTTP 422. Reuploading a PDF creates another document. Failed uploads keep a status entry and attempt to remove chunks and the stored PDF. Storage and database updates can still fail independently. Historical citations retain their excerpt snapshots after source deletion.
- Public deployment requires verified authentication and role isolation, request and provider rate limits, and live tests against disposable data.
