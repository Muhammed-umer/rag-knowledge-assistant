# Deploy this RAG application on Vercel

Both the existing Next.js frontend and FastAPI backend deploy as one Vercel project through the root `vercel.json`. Supabase remains the database and private PDF storage. Gemini and OpenRouter remain the model providers.

No login system, guest quotas, new database migrations, or new app features were added.
The production startup guard now supports an explicit public-demo setting; API routing is configured for one domain. Next.js was updated from the vulnerable 14.2.35 installation to 15.5.31, with a patched PostCSS dependency override. PDF parsing stays on PyMuPDF 1.x to avoid bundling the unrelated layout/ML dependencies introduced in 2.x.

## 1. Push the original project to GitHub

Use the updated files in `D:\Projects\Update\Rag Chatbot`.
Review your changes, commit them, and push to the repository you intend to deploy.
Do not commit `.env` files or API keys. The existing `.gitignore` excludes them.

## 2. Import the repository using your Vercel account

1. Sign into the Vercel account where you want the app deployed.
2. Choose **Add New > Project**, then import your GitHub repository.
3. Keep **Root Directory** at the repository root (`./`). Do not select `frontend` or `backend`.
4. Select the **Services** framework preset if prompted. The repository's `vercel.json` defines Next.js and FastAPI separately.
5. Keep build/install/output overrides at their defaults. Each service uses its framework defaults.
6. Use Node.js **24.x**. The backend's `.python-version` selects Python **3.12**.

## 3. Add environment variables before deploying

Use the same working credentials/model settings as your local backend. Add these to the Production environment in Vercel. Add them to Preview as well if you want preview deployments to function.

| Variable | Value |
| --- | --- |
| `ENVIRONMENT` | `production` |
| `ALLOW_PUBLIC_DEMO` | `true` |
| `SUPABASE_URL` | Copy from your existing backend environment |
| `SUPABASE_SERVICE_ROLE_KEY` | Copy from your existing backend environment; keep secret |
| `SUPABASE_STORAGE_BUCKET` | `rag-documents`, or your existing bucket name |
| `GEMINI_API_KEY` | Your existing key; keep secret |
| `GEMINI_EMBEDDING_MODEL` | Your existing embedding model, e.g. `gemini-embedding-001` |
| `EMBEDDING_DIMENSION` | `768` |
| `OPENROUTER_API_KEY` | Your existing key; keep secret |
| `OPENROUTER_MODEL` | The exact model ID from your working local backend |
| `MAX_FILE_SIZE_MB` | `4` |
| `NEXT_PUBLIC_MAX_UPLOAD_MB` | `4` |

Leave `NEXT_PUBLIC_API_BASE_URL` **unset**. The browser will call `/api/*` on the deployed app's own domain. In particular, do not set it to `http://localhost:8000`.
Do not prefix any secret key with `NEXT_PUBLIC_`.
No custom start command, Docker service, CORS change, or `PORT` setting is required on Vercel.

`ALLOW_PUBLIC_DEMO=true` explicitly enables the existing app in production as a shared demo. Everyone uses the same `default_user` workspace; caller-supplied user IDs are ignored in production. Visitors can see/delete shared documents and chats and consume your model API quota. Use public/sample PDFs and a separate demo Supabase project if your local database has private material. Leaving that flag off keeps production access disabled.

## 4. Deploy and check

1. Click **Deploy**. Wait for both services to build.
2. Open `https://YOUR-APP.vercel.app/api/health`. Database access should work and storage should report `private_bucket`. Model keys are only configuration-checked there, not tested against their providers.
3. Upload a small text-based PDF under 4 MiB.
4. Ask a question about that PDF and check the answer and citation.

If your existing Supabase database and bucket already work locally, no new SQL migration is needed. For a new Supabase project, run the two original migrations from `supabase/migrations/` in order.

## Vercel limits and remaining deployment risks

- Vercel supports Next.js plus Python/FastAPI in one project through Services, currently Beta on all plans.
- The default request-body limit is 4.5 MB. The 4 MiB file limit leaves room for the multipart envelope. The original 25 MB uploads do not fit this deployment path.
- The backend function timeout is configured to 300 seconds, supported on Hobby with Fluid compute. Long PDF ingestion can time out; small resume-demo PDFs are the intended workload.
- Serverless cold starts can delay the first request. Files and vectors are already persisted in Supabase, so they do not depend on Vercel's temporary filesystem.
- Live Supabase permissions, API-key validity, provider quotas, model availability, and the actual Vercel build must still be verified after you deploy.

Official references: [Vercel Services](https://vercel.com/docs/services), [Services configuration](https://vercel.com/docs/services/config-reference), [Function limits](https://vercel.com/docs/functions/limitations).
