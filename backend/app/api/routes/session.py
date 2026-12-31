"""Create a private guest workspace and transfer it to a verified account on login."""
from datetime import datetime, timedelta, timezone
import hashlib
import secrets
import uuid

from fastapi import APIRouter, HTTPException, Request, Response
from starlette.concurrency import run_in_threadpool
from app.core.auth import (
    GUEST_COOKIE, check_request_origin, clerk_user, get_guest,
    guest_hash, has_clerk_credentials, require_database,
)
from app.core.config import settings

router = APIRouter(prefix="/api/session", tags=["Session"])
COOKIE_AGE = 30 * 24 * 60 * 60


def session_view(guest=None):
    return {
        "signed_in": guest is None,
        "uploads_remaining": 1 - int(guest["uploads_used"]) if guest else None,
        "questions_remaining": 1 - int(guest["questions_used"]) if guest else None,
    }


@router.post("")
async def initialize_session(request: Request, response: Response):
    check_request_origin(request)
    response.headers["Cache-Control"] = "private, no-store"
    if has_clerk_credentials(request):
        user_id = await clerk_user(request)
        token_hash = guest_hash(request)
        if token_hash:
            result = await run_in_threadpool(
                lambda: require_database().rpc("claim_demo_session", {
                    "p_token_hash": token_hash, "p_user_id": user_id
                }).execute()
            )
            if result.data == "busy":
                raise HTTPException(409, "Your demo request is still finishing. Wait a moment and try again.")
            response.delete_cookie(GUEST_COOKIE, path="/")
        return session_view()

    guest = await get_guest(request)
    if not guest:
        token = secrets.token_urlsafe(32)
        guest = {
            "user_id": "guest_" + str(uuid.uuid4()),
            "uploads_used": 0, "questions_used": 0,
            "expires_at": (datetime.now(timezone.utc) + timedelta(seconds=COOKIE_AGE)).isoformat(),
        }
        await run_in_threadpool(
            lambda: require_database().table("demo_sessions").insert({
                **guest, "token_hash": hashlib.sha256(token.encode()).hexdigest()
            }).execute()
        )
        response.set_cookie(
            GUEST_COOKIE, token, max_age=COOKIE_AGE, httponly=True,
            secure=settings.ENVIRONMENT.strip().lower() != "development", samesite="lax", path="/",
        )
    return session_view(guest)


@router.get("")
async def session_status(request: Request, response: Response):
    response.headers["Cache-Control"] = "private, no-store"
    if has_clerk_credentials(request):
        await clerk_user(request)
        return session_view()
    guest = await get_guest(request)
    if not guest:
        raise HTTPException(401, "Your demo session expired. Refresh the page to continue.")
    return session_view(guest)
