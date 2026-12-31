"""FastAPI Application Main Entry Point"""
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.core.config import settings
from app.core.logging import logger
from app.api.routes import health, documents, chat, conversations, session


@asynccontextmanager
async def lifespan(app: FastAPI):
    if settings.ENVIRONMENT.strip().lower() != "development" and not settings.CLERK_SECRET_KEY:
        raise RuntimeError("CLERK_SECRET_KEY must be configured for production sign-in.")
    # Startup
    logger.info("Starting RAG Knowledge Assistant Backend...")
    logger.info(f"Environment: {settings.ENVIRONMENT}")
    logger.info(f"Supabase Configured: {settings.is_supabase_configured}")
    logger.info(f"Gemini Configured: {settings.is_gemini_configured}")
    logger.info(f"OpenRouter Configured: {settings.is_openrouter_configured}")
    yield
    # Shutdown
    logger.info("Shutting down RAG Knowledge Assistant Backend...")


app = FastAPI(
    title="RAG Knowledge Assistant API",
    description="Production-minded RAG API with FastAPI, Google Gemini Embeddings, OpenRouter Nemotron generation, and Supabase pgvector.",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS Configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS if isinstance(settings.CORS_ORIGINS, list) else [settings.CORS_ORIGINS],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Global Exception Handler
@app.middleware("http")
async def private_api_responses(request: Request, call_next):
    response = await call_next(request)
    if request.url.path.startswith("/api/"):
        response.headers["Cache-Control"] = "private, no-store"
    return response


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error("Unhandled API exception on %s: %s", request.method, type(exc).__name__)
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error. Please check server logs for details."},
    )


# Include Routers
app.include_router(health.router)
app.include_router(documents.router)
app.include_router(chat.router)
app.include_router(conversations.router)
app.include_router(session.router)


@app.get("/")
async def root():
    return {
        "name": "RAG Knowledge Assistant API",
        "version": "1.0.0",
        "docs_url": "/docs",
        "health_url": "/health",
    }
