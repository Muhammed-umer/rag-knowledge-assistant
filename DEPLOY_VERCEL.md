# Deploy the private RAG application with Clerk

The original Next.js and FastAPI services still deploy together on Vercel. Supabase stores the PDFs, vectors, and chat history. Clerk handles sign-in/sign-up and sessions; Supabase Auth is not used.

## How access works

- A visitor gets a separate private guest workspace with one successful PDF upload and one successful question.
- A second upload or question prompts Clerk sign-in. The backend enforces the quota before calling the PDF/model services; refreshing or deleting the PDF does not reset it.
- Failed requests refund the reserved allowance. Function timeouts can leave the allowance consumed; signing in lets the visitor continue.
- On sign-in, only that guest session's documents and conversations move to the verified Clerk account. Guest cookies are then revoked.
- Account A cannot list, read, retrieve from, or delete Account B's documents or chats. Neither guests nor new accounts can access the former `default_user` shared workspace.
- `X-User-Id`, `NEXT_PUBLIC_DEV_USER_ID`, and the former `ALLOW_PUBLIC_DEMO` setting no longer authorize anything, including locally.
- The anonymous quota is per browser demo session, not a reliable per-person quota. Clearing cookies or using another browser can start another trial. Cookies expire after 30 days.

## 1. Configure Clerk in your own account

1. Open [Clerk Dashboard](https://dashboard.clerk.com/).
2. Create a project for this chatbot, or select your existing project.
3. From its API Keys page, copy the **Publishable Key** and **Secret Key**. Both must belong to the same Clerk instance.
4. Enable the sign-in options you want, such as email/password or Google. The app uses Clerk's standard sign-in/sign-up forms.

Use test keys for an initial demo. For a Clerk production instance, complete its production/domain configuration and use the matching live keys. Never send secret keys in chat or commit them to Git.

## 2. Apply the database migration

In your existing Supabase project's **SQL Editor**, run:

`supabase/migrations/20261231_clerk_private_sessions.sql`

The two original migrations must already be applied, especially `20261127_lock_down_development_data.sql`, which makes the tables and PDF bucket private. On a new Supabase project, run all three migrations in filename order.

The new migration creates the private guest-session table and service-role-only quota/claim functions. It does not delete or automatically assign any existing shared/demo files to a new account. Only the backend service role accesses the tables and private storage; no Supabase browser key or Clerk/Supabase JWT template is needed.

## 3. Update Vercel environment variables

Keep your existing working Supabase, Gemini, and OpenRouter variables. Add:

| Variable | Value |
| --- | --- |
| `NEXT_PUBLIC_CLERK_PUBLISHABLE_KEY` | Clerk Publishable Key |
| `CLERK_SECRET_KEY` | Matching Clerk Secret Key; secret |
| `CLERK_AUTHORIZED_PARTIES` | JSON list of allowed app origins, e.g. `["https://YOUR-APP.vercel.app"]` |
| `NEXT_PUBLIC_CLERK_SIGN_IN_URL` | `/sign-in` |
| `NEXT_PUBLIC_CLERK_SIGN_UP_URL` | `/sign-up` |
| `ENVIRONMENT` | `production` |
| `MAX_FILE_SIZE_MB` | `4` |
| `NEXT_PUBLIC_MAX_UPLOAD_MB` | `4` |

Remove the obsolete `ALLOW_PUBLIC_DEMO` and `NEXT_PUBLIC_DEV_USER_ID` variables. Leave `NEXT_PUBLIC_API_BASE_URL` unset: the browser calls the backend on the same domain. Do not put any secret in a `NEXT_PUBLIC_` variable.

The backend also accepts Vercel's trusted deployment and production hostnames automatically. Add custom domains explicitly to `CLERK_AUTHORIZED_PARTIES`. Optionally set `CLERK_JWT_KEY` to Clerk's public PEM key for networkless token verification.

If you are importing the existing `backend/.env`, add the Clerk variables separately and override `ENVIRONMENT` to `production`. Local environment files are not uploaded by the deployment configuration.

For a new Vercel project: import the GitHub repository, keep Root Directory at `./`, select the **Services** preset if prompted, and use Node.js 24.x. The root `vercel.json` configures Next.js and Python/FastAPI. Python is pinned to 3.12; the backend function timeout is 300 seconds.

## 4. Push and redeploy

Commit and push the updated original project to GitHub, then redeploy from your own Vercel account. No account sign-in or deployment was performed by the agent.

Check these cases before sharing the app:

1. In a fresh browser session, upload a small public PDF and ask one question.
2. Refresh. A second upload/question must prompt sign-in.
3. Sign up/sign in. The existing PDF and chat should remain; further actions should work.
4. Sign out and use a different Clerk account. The previous account's PDF and chat must be absent.
5. Open `/api/health` to check the existing database/private bucket. Provider keys are configuration-checked there; a real upload/question tests the model services.

The standard Vercel request limit means PDFs stay at 4 MiB. Very long processing can still hit the 300-second timeout. Real Clerk sign-in, database permissions, API quotas, and the deployed function need verification with your configured accounts.

## Run locally

Run `npm.cmd ci` in `frontend/` and install `backend/requirements.txt` in your Python environment. Configure the backend's Clerk Secret Key and the frontend's matching Clerk keys using the example files. Keep `ENVIRONMENT=development` locally so the guest cookie works over HTTP, and leave `NEXT_PUBLIC_API_BASE_URL` empty. Next.js proxies `/api/*` to `http://localhost:8000/api/*`; start the existing backend on port 8000 and frontend on port 3000.

References: [Clerk Next.js setup](https://clerk.com/docs/nextjs/getting-started/quickstart), [Clerk Python verification](https://clerk.com/articles/how-to-add-authentication-to-a-python-backend), [Vercel Services](https://vercel.com/docs/services).
