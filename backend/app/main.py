"""FastAPI Application Main Entry Point"""
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.core.config import settings
from app.core.logging import logger
from app.api.routes import health, documents, chat, conversations


@asynccontextmanager
async def lifespan(app: FastAPI):
    if settings.ENVIRONMENT.strip().lower() != "development" and not settings.ALLOW_PUBLIC_DEMO:
        raise RuntimeError("Set ALLOW_PUBLIC_DEMO=true to deploy this app as a shared public demo. Authentication is not implemented.")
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


@app.get("/")
async def root():
    return {
        "name": "RAG Knowledge Assistant API",
        "version": "1.0.0",
        "docs_url": "/docs",
        "health_url": "/health",
    }
