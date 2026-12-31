"""Private guest sessions and verified Clerk identity boundaries."""
from datetime import datetime, timedelta, timezone
import hashlib
import time
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives import serialization
from fastapi import HTTPException
from fastapi.testclient import TestClient
from starlette.requests import Request
from app.core import auth
from app.core.config import settings
from app.main import app


def request(headers=None, method="GET"):
    return Request({"type": "http", "method": method, "scheme": "https", "server": ("example.com",443), "path": "/api/documents", "query_string": b"", "headers": headers or []})


@pytest.fixture
def guest():
    return {"user_id": "guest_private", "claimed_by": None, "uploads_used": 0, "questions_used": 0,
            "expires_at": (datetime.now(timezone.utc) + timedelta(days=1)).isoformat()}


@pytest.mark.asyncio
async def test_guest_uses_server_owned_identity(guest):
    with patch.object(auth, "get_guest", AsyncMock(return_value=guest)):
        user_id = await auth.get_current_user_id(request([(b"x-user-id", b"user_victim")]))
        assert user_id == "guest_private"


def test_header_alone_never_authorizes_private_reads():
    response = TestClient(app).get("/api/documents", headers={"X-User-Id": "default_user"})
    assert response.status_code == 401
    assert response.headers["cache-control"] == "private, no-store"


@pytest.mark.asyncio
async def test_invalid_token_never_falls_back_to_guest(monkeypatch, guest):
    monkeypatch.setattr(settings, "CLERK_SECRET_KEY", "test-secret")
    with patch("clerk_backend_api.authenticate_request", return_value=SimpleNamespace(is_signed_in=False,payload=None)), patch.object(auth,"get_guest",AsyncMock(return_value=guest)) as fallback:
        with pytest.raises(HTTPException) as failure:
            await auth.get_current_user_id(request([(b"authorization",b"Bearer invalid")]))
        assert failure.value.status_code == 401
        fallback.assert_not_awaited()


@pytest.fixture(scope="module")
def signing_keys():
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    private = key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption())
    public = key.public_key().public_bytes(serialization.Encoding.PEM,serialization.PublicFormat.SubjectPublicKeyInfo).decode()
    return private, public


@pytest.mark.asyncio
@pytest.mark.parametrize("variant,expected", [("valid", "user_alice"),("expired",401),("wrong_origin",401),("wrong_signature",401)])
async def test_official_clerk_sdk_session_verification(monkeypatch, signing_keys, variant, expected):
    private, public = signing_keys
    monkeypatch.setattr(settings,"CLERK_SECRET_KEY","test-secret")
    monkeypatch.setattr(settings,"CLERK_JWT_KEY",public)
    now = int(time.time())
    claims = {"sub":"user_alice","sid":"sess_test","iss":"https://clerk.example.com","azp":"http://localhost:3000","iat":now-10,"nbf":now-10,"exp":now+60}
    if variant == "expired": claims["exp"] = now-30
    if variant == "wrong_origin": claims["azp"] = "https://untrusted.example"
    if variant == "wrong_signature":
        private = rsa.generate_private_key(public_exponent=65537,key_size=2048).private_bytes(serialization.Encoding.PEM,serialization.PrivateFormat.PKCS8,serialization.NoEncryption())
    token = jwt.encode(claims,private,algorithm="RS256",headers={"kid":"test"})
    req = request([(b"authorization",f"Bearer {token}".encode()),(b"x-user-id",b"user_victim")])
    if isinstance(expected,int):
        with pytest.raises(HTTPException) as failure: await auth.get_current_user_id(req)
        assert failure.value.status_code == expected
    else: assert await auth.get_current_user_id(req) == expected


@pytest.mark.asyncio
async def test_other_origin_cannot_use_cookie_to_modify_data(guest):
    with patch.object(auth,"get_guest",AsyncMock(return_value=guest)):
        with pytest.raises(HTTPException) as failure:
            await auth.get_current_user_id(request([(b"origin",b"https://untrusted.example")],"DELETE"))
        assert failure.value.status_code == 403


@pytest.mark.asyncio
@pytest.mark.parametrize("changed",[{"claimed_by":"user_owner"},{"expires_at":"2000-01-01T00:00:00+00:00"}])
async def test_claimed_or_expired_guest_cookie_is_rejected(guest,changed):
    database = MagicMock()
    database.table.return_value.select.return_value.eq.return_value.maybe_single.return_value.execute.return_value.data = {**guest,**changed}
    with patch.object(auth,"require_database",return_value=database):
        assert await auth.get_guest(request([(b"cookie",b"rag_demo_session="+b"x"*43)])) is None


def test_new_guest_has_private_opaque_cookie(monkeypatch):
    monkeypatch.setattr(settings,"ENVIRONMENT","production")
    database = MagicMock()
    with patch("app.api.routes.session.require_database",return_value=database):
        response = TestClient(app).post("/api/session")
    assert response.status_code == 200
    assert response.json() == {"signed_in":False,"uploads_remaining":1,"questions_remaining":1}
    cookie = response.headers["set-cookie"]
    assert "HttpOnly" in cookie and "Secure" in cookie and "SameSite=lax" in cookie
    token = response.cookies[auth.GUEST_COOKIE]
    saved = database.table.return_value.insert.call_args.args[0]
    assert saved["token_hash"] == hashlib.sha256(token.encode()).hexdigest()
    assert token not in str(saved)


@pytest.mark.asyncio
async def test_quota_reservation_denies_second_action():
    database = MagicMock()
    database.rpc.return_value.execute.return_value.data = False
    with patch.object(auth,"require_database",return_value=database):
        with pytest.raises(HTTPException) as failure:
            async with auth.guest_action("guest_trial","upload"): pytest.fail("quota was bypassed")
    assert failure.value.status_code == 401 and failure.value.detail["code"] == "LOGIN_REQUIRED"


@pytest.mark.asyncio
@pytest.mark.parametrize("succeeds",[True,False])
async def test_quota_records_success_and_refunds_failure(succeeds):
    database = MagicMock()
    database.rpc.return_value.execute.return_value.data = True
    with patch.object(auth,"require_database",return_value=database):
        try:
            async with auth.guest_action("guest_trial","question"):
                if not succeeds: raise ValueError("provider error")
        except ValueError: pass
    database.rpc.assert_any_call("settle_demo_action",{"p_user_id":"guest_trial","p_action":"question","p_success":succeeds})


@pytest.mark.asyncio
async def test_registered_account_has_no_guest_quota():
    with patch.object(auth,"require_database") as database:
        async with auth.guest_action("user_alice","upload"): pass
        database.assert_not_called()


def test_claim_is_bound_to_verified_user_and_cookie_only():
    from app.api.routes import session
    database = MagicMock()
    database.rpc.return_value.execute.return_value.data = "claimed"
    with patch.object(session,"clerk_user",AsyncMock(return_value="user_alice")), patch.object(session,"require_database",return_value=database):
        response = TestClient(app).post("/api/session",headers={"Authorization":"Bearer token","Cookie":"rag_demo_session="+"x"*43,"X-User-Id":"user_victim"})
    assert response.status_code == 200 and response.json()["signed_in"]
    database.rpc.assert_called_once_with("claim_demo_session",{"p_token_hash":hashlib.sha256(("x"*43).encode()).hexdigest(),"p_user_id":"user_alice"})
    assert "Max-Age=0" in response.headers["set-cookie"]


def test_claim_waits_for_inflight_request():
    from app.api.routes import session
    database = MagicMock()
    database.rpc.return_value.execute.return_value.data = "busy"
    with patch.object(session,"clerk_user",AsyncMock(return_value="user_alice")), patch.object(session,"require_database",return_value=database):
        response = TestClient(app).post("/api/session",headers={"Authorization":"Bearer token","Cookie":"rag_demo_session="+"x"*43})
    assert response.status_code == 409 and "set-cookie" not in response.headers


@pytest.mark.parametrize("path,kwargs,target",[
    ("/api/documents/upload",{"files":{"file":("demo.pdf",b"%PDF-1.4 mock","application/pdf")}},"app.api.routes.documents.document_service.ingest_document"),
    ("/api/chat",{"json":{"question":"What does this PDF say?"}},"app.api.routes.chat.rag_pipeline.answer_question"),
])
def test_exhausted_trial_does_not_call_ingestion_or_generation(guest,path,kwargs,target):
    database = MagicMock()
    database.rpc.return_value.execute.return_value.data = False
    with patch.object(auth,"get_guest",AsyncMock(return_value=guest)), patch.object(auth,"require_database",return_value=database), patch(target,AsyncMock()) as work:
        response = TestClient(app).post(path,**kwargs)
    assert response.status_code == 401
    assert response.json()["detail"]["code"] == "LOGIN_REQUIRED"
    work.assert_not_awaited()


@pytest.mark.asyncio
async def test_other_accounts_document_is_not_readable_or_deletable():
    from app.services.document_service import DocumentService
    database = MagicMock()
    database.table.return_value.select.return_value.eq.return_value.eq.return_value.execute.return_value.data = []
    with patch("app.services.document_service.get_supabase_client",return_value=database):
        for operation in (DocumentService().get_document,DocumentService().delete_document):
            with pytest.raises(HTTPException) as failure: await operation("alice-doc","user_bob")
            assert failure.value.status_code == 404
    database.storage.from_.assert_not_called()
    database.table.return_value.delete.assert_not_called()


@pytest.mark.asyncio
async def test_other_accounts_chat_never_returns_messages():
    from app.services.conversation_service import ConversationService
    database = MagicMock()
    database.table.return_value.select.return_value.eq.return_value.eq.return_value.execute.return_value.data = []
    with patch("app.services.conversation_service.get_supabase_client",return_value=database):
        with pytest.raises(HTTPException) as failure:
            await ConversationService().get_conversation_detail("user_bob","alice-chat")
    assert failure.value.status_code == 404
    assert all(call.args[0] != "messages" for call in database.table.call_args_list)
