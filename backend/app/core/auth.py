"""Verified Clerk identities and private, opaque guest sessions.

Caller-supplied user IDs and the former shared-demo flag are never trusted.
"""
from contextlib import asynccontextmanager
from datetime import datetime, timezone
import hashlib
import os

from fastapi import HTTPException, Request
from starlette.concurrency import run_in_threadpool
from app.core.config import settings
from app.core.logging import logger
from app.database.supabase_client import get_supabase_client

GUEST_COOKIE = "rag_demo_session"
SESSION_COLUMNS = "user_id,uploads_used,questions_used,claimed_by,expires_at"


def require_database():
    client = get_supabase_client()
    if client is None:
        raise HTTPException(503, "Database service is unavailable.")
    return client


def authorized_parties():
    parties = list(settings.CLERK_AUTHORIZED_PARTIES)
    # These hostnames are supplied by Vercel, not taken from a caller's Host header.
    for name in ("VERCEL_URL", "VERCEL_PROJECT_PRODUCTION_URL"):
        hostname = os.environ.get(name)
        if hostname:
            parties.append("https://" + hostname)
    return list(dict.fromkeys(parties))


def check_request_origin(request: Request):
    if request.method not in ("GET", "HEAD", "OPTIONS"):
        origin = request.headers.get("origin")
        if origin and origin not in authorized_parties():
            raise HTTPException(403, "Request origin is not allowed.")


def guest_hash(request: Request):
    token = request.cookies.get(GUEST_COOKIE, "")
    if not 32 <= len(token) <= 128:
        return None
    return hashlib.sha256(token.encode()).hexdigest()


async def get_guest(request: Request):
    token_hash = guest_hash(request)
    if not token_hash:
        return None
    result = await run_in_threadpool(
        lambda: require_database().table("demo_sessions").select(SESSION_COLUMNS)
        .eq("token_hash", token_hash).maybe_single().execute()
    )
    guest = result.data if result else None
    if not guest or guest.get("claimed_by"):
        return None
    expires = datetime.fromisoformat(guest["expires_at"].replace("Z", "+00:00"))
    return guest if expires > datetime.now(timezone.utc) else None


def has_clerk_credentials(request: Request):
    # Invalid credentials must fail, never silently fall back to a guest identity.
    return bool(request.headers.get("authorization") or request.cookies.get("__session"))


async def clerk_user(request: Request) -> str:
    if not settings.CLERK_SECRET_KEY:
        raise HTTPException(503, "Sign-in is not configured.")
    from clerk_backend_api import authenticate_request, AuthenticateRequestOptions
    try:
        state = await run_in_threadpool(
            authenticate_request, request,
            AuthenticateRequestOptions(
                secret_key=settings.CLERK_SECRET_KEY,
                jwt_key=settings.CLERK_JWT_KEY.replace("\\n", "\n") or None,
                authorized_parties=authorized_parties(),
                accepts_token=["session_token"],
            ),
        )
    except Exception:
        raise HTTPException(503, "Sign-in verification is temporarily unavailable.")
    user_id = state.payload.get("sub") if state.is_signed_in and state.payload else None
    if not isinstance(user_id, str) or not user_id.startswith("user_"):
        raise HTTPException(401, "Please sign in again.")
    return user_id


async def get_current_user_id(request: Request) -> str:
    check_request_origin(request)
    if has_clerk_credentials(request):
        return await clerk_user(request)
    guest = await get_guest(request)
    if guest:
        return guest["user_id"]
    raise HTTPException(401, "Start a demo session or sign in to continue.")


@asynccontextmanager
async def guest_action(user_id: str, action: str):
    """Reserve quota atomically before work, then record success or refund failure."""
    if not user_id.startswith("guest_"):
        yield
        return
    result = await run_in_threadpool(
        lambda: require_database().rpc("reserve_demo_action", {"p_user_id": user_id, "p_action": action}).execute()
    )
    if not result.data:
        raise HTTPException(401, detail={"code": "LOGIN_REQUIRED", "message": "Your free trial includes one PDF upload and one question. Sign in to continue."})
    succeeded = False
    try:
        yield
        succeeded = True
    finally:
        try:
            await run_in_threadpool(
                lambda: require_database().rpc("settle_demo_action", {
                    "p_user_id": user_id, "p_action": action, "p_success": succeeded
                }).execute()
            )
        except Exception as exc:
            # Do not turn a completed upload/answer into an error and invite duplicates.
            logger.warning("Demo quota settlement unavailable: %s", type(exc).__name__)
