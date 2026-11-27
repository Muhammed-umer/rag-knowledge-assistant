"""Supabase Client and Database Connectivity Provider"""
from typing import Optional, Dict, Any
from supabase import create_client, Client
from starlette.concurrency import run_in_threadpool
from app.core.config import settings
from app.core.logging import logger

_supabase_client: Optional[Client] = None


def get_supabase_client() -> Optional[Client]:
    """
    Returns an initialized Supabase client singleton using the service-role key.
    Returns None if Supabase credentials are not configured.
    """
    global _supabase_client
    if _supabase_client is not None:
        return _supabase_client

    if not settings.is_supabase_configured:
        logger.warning(
            "Supabase is not fully configured. SUPABASE_URL or SUPABASE_SERVICE_ROLE_KEY missing."
        )
        return None

    try:
        _supabase_client = create_client(
            supabase_url=settings.SUPABASE_URL,
            supabase_key=settings.SUPABASE_SERVICE_ROLE_KEY,
        )
        logger.info("Supabase client initialized successfully.")
        return _supabase_client
    except Exception as exc:
        logger.error(f"Failed to initialize Supabase client: {type(exc).__name__}")
        return None


async def check_database_health() -> Dict[str, Any]:
    """
    Performs a lightweight query to verify Supabase documents table access.
    """
    if not settings.is_supabase_configured:
        return {
            "connected": False,
            "status": "unconfigured",
            "message": "SUPABASE_URL or SUPABASE_SERVICE_ROLE_KEY is not configured.",
        }

    client = get_supabase_client()
    if not client:
        return {
            "connected": False,
            "status": "error",
            "message": "Supabase client failed to initialize.",
        }

    try:
        # Check table access on documents
        await run_in_threadpool(client.table("documents").select("id").limit(1).execute)
        return {
            "connected": True,
            "status": "healthy",
            "message": "Database connected and responsive.",
        }
    except Exception as exc:
        logger.error(f"Database health check failed: {type(exc).__name__}")
        return {
            "connected": False,
            "status": "unreachable",
            "message": "Database request failed.",
        }
