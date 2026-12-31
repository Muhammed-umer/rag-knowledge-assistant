"""Development Authentication Strategy and User Identification

For this development phase, this module extracts or defaults a user identifier.
It inspects the optional 'X-User-Id' header, validating format, and defaults to 'default_user'.

PRODUCTION MIGRATION NOTE:
To replace this with Supabase Auth:
1. Extract the 'Authorization: Bearer <token>' header.
2. Verify token with `supabase.auth.get_user(jwt)` or PyJWT using Supabase JWT secret.
3. Return `user.id`.
"""
import re
from fastapi import Header, HTTPException, status
from app.core.config import settings

USER_ID_REGEX = re.compile(r"^[a-zA-Z0-9_\-]{1,64}$")


async def get_current_user_id(x_user_id: str = Header(default="default_user")) -> str:
    """
    Dependency that extracts and validates the user identifier.
    In development, accepts X-User-Id or defaults to 'default_user'.
    """
    if settings.ENVIRONMENT.strip().lower() != "development":
        if settings.ALLOW_PUBLIC_DEMO:
            # Public deployments are one shared demo workspace, not authenticated users.
            # Ignore caller-supplied identities outside development.
            return "default_user"
        raise HTTPException(status_code=503, detail="Public demo mode is disabled. Set ALLOW_PUBLIC_DEMO=true to enable the shared demo.")

    cleaned_id = x_user_id.strip() if x_user_id else "default_user"

    if not USER_ID_REGEX.fullmatch(cleaned_id):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid user identifier format. Must be alphanumeric, dashes, or underscores (1-64 chars).",
        )

    return cleaned_id
