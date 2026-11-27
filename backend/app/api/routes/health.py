"""Health Check Endpoints"""
from fastapi import APIRouter
from app.core.config import settings
from app.schemas.health import HealthResponse
from app.database.supabase_client import check_database_health, get_supabase_client
from app.core.logging import logger
from starlette.concurrency import run_in_threadpool

router = APIRouter(tags=["Health"])


@router.get("/health", response_model=HealthResponse)
@router.get("/api/health", response_model=HealthResponse)
async def health_check():
    """Checks database access, bucket visibility and provider configuration."""
    db_health = await check_database_health()

    storage_status = "unconfigured"
    if settings.is_supabase_configured:
        storage_status = "unreachable"
        client = get_supabase_client()
        if client:
            try:
                bucket = await run_in_threadpool(client.storage.get_bucket, settings.SUPABASE_STORAGE_BUCKET)
                storage_status = "public_bucket" if bucket.public else "private_bucket"
            except Exception as exc:
                logger.warning("Storage health check failed: %s", type(exc).__name__)

    services = {
        "database": db_health,
        "gemini_embeddings": {
            "configured": settings.is_gemini_configured,
            "model": settings.GEMINI_EMBEDDING_MODEL,
            "dimension": settings.EMBEDDING_DIMENSION,
            "status": "configured_unverified" if settings.is_gemini_configured else "unconfigured",
        },
        "openrouter_generation": {
            "configured": settings.is_openrouter_configured,
            "model": settings.OPENROUTER_MODEL,
            "status": "configured_unverified" if settings.is_openrouter_configured else "unconfigured",
        },
        "storage": {
            "bucket": settings.SUPABASE_STORAGE_BUCKET,
            "status": storage_status,
        },
    }

    # Determine overall status
    overall_status = "providers_unverified"
    if not db_health.get("connected") or storage_status != "private_bucket":
        overall_status = "degraded"
    elif not settings.is_gemini_configured or not settings.is_openrouter_configured:
        overall_status = "partially_configured"

    return HealthResponse(
        status=overall_status,
        environment=settings.ENVIRONMENT,
        services=services,
    )
