# RAG Knowledge Assistant

The app now uses Clerk for private accounts and offers each guest one PDF upload and one question. See [DEPLOY_VERCEL.md](DEPLOY_VERCEL.md) for the required Clerk keys, Supabase migration, and Vercel deployment steps.

I built this project to make long PDFs easier to use. When I have a question about a document, finding the right paragraph can take as much effort as reading the answer. With this app, I can upload a PDF, ask a question in my own words, and see the source excerpt and page number alongside the answer.

## How I Used AI Coding Tools

I started by explaining my idea to an AI coding agent and use the agent as an Brainstorming agent. The first version of the idea was broad: upload a PDF and chat with it. I rephrased what I wanted until the workflow was clear. Users should be able to choose which documents to search, see where an answer came from, and get a clear response when the app couldn't find enough information.

Once the workflow was clear, I used the agent to help implement it. I had already decided to use **Gemini for embeddings** and look for a **free generation model through OpenRouter**. I used AI to narrow down the generation options and chose **NVIDIA Nemotron 3 Ultra** for the prototype. Gemini turns passages and questions into vectors for search. Nemotron uses the passages the search returns to write the answer.

### What I Caught During Review

I found a mismatch in the model configuration. The example environment file listed `nvidia/nemotron-3-ultra:free`, while my local backend was configured with `nvidia/nemotron-3-ultra-550b-a55b:free`. The display name may be familiar, but the API request uses the exact model ID. I checked which value the backend reads and included the full ID from my local configuration in the setup instructions below.

## How I Checked the Work

My first manual check was to upload a PDF and ask a question through the interface. I got an answer back through the same flow a user would follow, from upload to chat. That was a basic end-to-end check.

To check an individual answer, use a PDF with a fact you already know. Ask about it using different wording, then compare the answer with the quoted excerpt and the page in the original PDF. For the missing-information case, ask a question unrelated to the document and check whether the app says it couldn't find enough information.

The backend tests cover chunking, citation metadata, and the case where retrieval finds no matching passage and skips the generation call. The repo also has a small offline evaluation using a synthetic PDF. That evaluation uses a keyword-based retriever and an extractive baseline. Its scores describe that baseline on the sample document. Live pgvector retrieval and Nemotron answer quality would need a separate evaluation.

## How the App Works

1. **Upload a PDF.** FastAPI stores the file in Supabase Storage and uses PyMuPDF to extract text page by page.
2. **Make the text searchable.** The backend splits each page into smaller passages and sends those passages to Gemini to create 768-dimensional embeddings. PostgreSQL stores each passage, its vector, and its page number.
3. **Find relevant passages.** The backend embeds the question with Gemini. The `pgvector` extension ranks passages from the selected documents by cosine similarity.
4. **Generate the answer.** The backend sends the retrieved passages to the model through OpenRouter. It gets the source excerpts and page numbers from the stored metadata. If no passage meets the similarity cutoff, the backend skips the model call and returns an insufficient-information message.

The frontend is built with **Next.js** and **TypeScript**. The backend uses **Python** and **FastAPI**. I used PostgreSQL with `pgvector` because I could keep document metadata, chat history, and searchable vectors in the same database.

## Run Locally

These commands are for **Windows PowerShell**. Use **Git**, **Python 3.12**, and **Node.js 24**. You'll also need a development Supabase project, a Gemini API key, and an OpenRouter API key.

### 1. Clone the repository

```powershell
git clone https://github.com/Muhammed-umer/rag-knowledge-assistant.git
Set-Location rag-knowledge-assistant
```

### 2. Set up Supabase and configure the app

In the SQL Editor of a fresh development Supabase project, run these migrations in order:

1. `supabase/migrations/20261126_init_rag_schema.sql`
2. `supabase/migrations/20261127_lock_down_development_data.sql`

From the repository root, copy the example files:

```powershell
Copy-Item backend/.env.example backend/.env
Copy-Item frontend/.env.local.example frontend/.env.local
```

In `backend/.env`, fill in `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY`, `GEMINI_API_KEY`, and `OPENROUTER_API_KEY`. Keep the keys in the backend environment file.

These are the model and storage settings from my local setup:

```dotenv
ENVIRONMENT=development
SUPABASE_STORAGE_BUCKET=rag-documents
GEMINI_EMBEDDING_MODEL=gemini-embedding-001
EMBEDDING_DIMENSION=768
OPENROUTER_MODEL=nvidia/nemotron-3-ultra-550b-a55b:free
```

Use an OpenRouter model available to your account if that endpoint is unavailable. Keep the embedding dimension at `768` to match the database schema.

In `frontend/.env.local`, leave `NEXT_PUBLIC_API_BASE_URL` empty so Next.js proxies requests to the local backend. Add your Clerk Publishable Key and Secret Key there, and the matching Clerk Secret Key to `backend/.env`, following the example files. Apply `supabase/migrations/20261231_clerk_private_sessions.sql` after the original migrations.

### 3. Start the frontend

From the repository root, in the first terminal:

```powershell
Set-Location frontend
npm.cmd ci
npm.cmd run dev -- --hostname localhost
```

### 4. Start the backend

Open a second terminal at the repository root:

```powershell
Set-Location backend
py -3.12 -m venv venv
.\venv\Scripts\python.exe -m pip install -r requirements.txt
.\venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

### 5. Try the app

Open [the app](http://localhost:3000), upload a text-based PDF, select it in chat, and ask a question. The backend also exposes [API documentation](http://localhost:8000/docs) and a [health endpoint](http://localhost:8000/health).

## Run the Checks

From the repository root:

```powershell
# Backend tests
Push-Location backend
.\venv\Scripts\python.exe -m pytest
Pop-Location

# Frontend tests
npm.cmd run test --prefix frontend

# Offline evaluation on a synthetic PDF
.\backend\venv\Scripts\python.exe .\backend\evaluation\evaluate_rag.py
```

## Current Limitations

- The app sends extracted text to Gemini for embeddings and selected excerpts to OpenRouter for answer generation. Accounts and guest sessions have separate private workspaces; each guest trial is limited to one upload and one question per browser session.
- The app extracts text from text-based PDFs. Image-only scans need OCR.
- A citation points to a retrieved passage. Check that the passage actually supports the answer, especially when the wording is ambiguous.
