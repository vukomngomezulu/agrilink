"""Regression tests for the security fixes."""
import os

import pytest
from fastapi import HTTPException

from app import ratelimit


class _Req:
    class client:  # noqa: N801
        host = "1.2.3.4"
    headers = {}


def test_rate_limiter_blocks_after_max_hits(monkeypatch):
    monkeypatch.setenv("AGRILINK_RATELIMIT", "on")
    ratelimit._hits.clear()
    req = _Req()
    for _ in range(3):
        ratelimit.limit(req, "unit-test", max_hits=3, window_seconds=60, extra_key="x")
    with pytest.raises(HTTPException) as e:
        ratelimit.limit(req, "unit-test", max_hits=3, window_seconds=60, extra_key="x")
    assert e.value.status_code == 429


def test_forgot_password_does_not_leak_otp_when_not_exposed(client, monkeypatch):
    """With exposure off (the production default), the reset code never comes
    back in the response body - closing the anonymous-account-takeover hole."""
    import app.routers.auth_router as ar
    monkeypatch.setattr(ar, "EXPOSE_OTP", False)
    client.post("/auth/register", json={"name": "Z", "email": "leak@test.com", "password": "password123", "role": "buyer"})
    r = client.post("/auth/forgot-password", json={"email": "leak@test.com"})
    assert r.status_code == 200
    assert "sandbox_otp" not in r.json()        # nothing an attacker could use


def test_forged_token_with_wrong_secret_is_rejected(client, buyer):
    """A token signed with a guessed/old secret must not authenticate - the
    secret is no longer a committed constant."""
    from jose import jwt
    forged = jwt.encode({"sub": buyer["user"]["id"], "sv": 0},
                        "agrilink-fyp-prototype-secret-change-in-production", algorithm="HS256")
    r = client.get("/auth/me", headers={"Authorization": "Bearer " + forged})
    assert r.status_code == 401


def test_2fa_challenge_token_is_not_a_session(client):
    """The token returned after the password step of a 2FA login must not
    authenticate API requests or the SSE stream; only /auth/login/2fa may
    exchange it for a real session."""
    from app import auth
    from tests.conftest import TestingSessionLocal
    from tests.conftest import register, auth_headers

    tok = register(client, "buyer", "twofa@example.com")["access_token"]
    code = client.post("/auth/2fa/start", headers=auth_headers(tok)).json()["sandbox_code"]
    assert client.post("/auth/2fa/enable", headers=auth_headers(tok), json={"code": code}).status_code == 200

    r = client.post("/auth/login", json={"email": "twofa@example.com", "password": "password123"}).json()
    assert r["twofa_required"] is True and "access_token" not in r
    challenge = r["login_token"]

    # password-only token must be rejected everywhere a session is required
    assert client.get("/auth/me", headers=auth_headers(challenge)).status_code == 401
    db = TestingSessionLocal()
    try:
        assert auth.user_from_token(challenge, db) is None
        assert auth.user_from_stream_ticket(challenge, db) is None
    finally:
        db.close()

    # the legitimate second step still yields a working session
    ok = client.post("/auth/login/2fa", json={"login_token": challenge, "code": r["sandbox_code"]})
    assert ok.status_code == 200
    assert client.get("/auth/me", headers=auth_headers(ok.json()["access_token"])).status_code == 200


# ------------------------------------------------------------ SSE tickets
def test_stream_ticket_issued_and_only_valid_for_the_stream(client):
    from datetime import timedelta
    from jose import jwt
    from app import auth
    from tests.conftest import TestingSessionLocal, register, auth_headers

    tok = register(client, "buyer", "sse@example.com")["access_token"]
    assert client.post("/realtime/ticket").status_code == 401          # needs a session
    r = client.post("/realtime/ticket", headers=auth_headers(tok))
    assert r.status_code == 200
    ticket = r.json()["ticket"]

    db = TestingSessionLocal()
    try:
        assert auth.user_from_stream_ticket(ticket, db) is not None
        # an access token is not a stream ticket, and a ticket is not an access token
        assert auth.user_from_stream_ticket(tok, db) is None
        assert client.get("/auth/me", headers=auth_headers(ticket)).status_code == 401
        # expired tickets are refused
        expired = jwt.encode({"sub": "x", "sv": 0, "stage": "sse",
                              "exp": auth.utcnow() - timedelta(seconds=5)},
                             auth.SECRET_KEY, algorithm=auth.ALGORITHM)
        assert auth.user_from_stream_ticket(expired, db) is None
    finally:
        db.close()


def test_stream_ticket_revoked_by_password_change(client):
    from app import auth, models
    from tests.conftest import TestingSessionLocal, register, auth_headers

    tok = register(client, "buyer", "sse2@example.com")["access_token"]
    ticket = client.post("/realtime/ticket", headers=auth_headers(tok)).json()["ticket"]
    db = TestingSessionLocal()
    try:
        u = db.query(models.User).filter(models.User.email == "sse2@example.com").first()
        u.session_version += 1
        db.commit()
        assert auth.user_from_stream_ticket(ticket, db) is None
    finally:
        db.close()


def test_stream_rejects_access_token_in_url(client):
    """The old ?token=<access token> form no longer works."""
    from tests.conftest import register
    tok = register(client, "buyer", "sse3@example.com")["access_token"]
    assert client.get("/realtime/stream", params={"ticket": tok}).status_code == 401
    assert client.get("/realtime/stream", params={"token": tok}).status_code == 422


# ------------------------------------------------- rate-limit header spoofing
def test_rate_limit_ignores_spoofed_forwarded_for_by_default(monkeypatch):
    monkeypatch.setenv("AGRILINK_RATELIMIT", "on")
    monkeypatch.delenv("AGRILINK_TRUST_PROXY", raising=False)
    ratelimit._hits.clear()

    class Req:
        class client:  # noqa: N801
            host = "9.9.9.9"
        def __init__(self, xff): self.headers = {"x-forwarded-for": xff}

    for i in range(3):   # rotating the header must not mint fresh buckets
        ratelimit.limit(Req(f"10.0.0.{i}"), "spoof", max_hits=3, window_seconds=60, extra_key="a")
    with pytest.raises(HTTPException) as e:
        ratelimit.limit(Req("10.0.0.99"), "spoof", max_hits=3, window_seconds=60, extra_key="a")
    assert e.value.status_code == 429


def test_rate_limit_honours_forwarded_for_behind_trusted_proxy(monkeypatch):
    monkeypatch.setenv("AGRILINK_RATELIMIT", "on")
    monkeypatch.setenv("AGRILINK_TRUST_PROXY", "1")
    ratelimit._hits.clear()

    class Req:
        class client:  # noqa: N801
            host = "127.0.0.1"
        def __init__(self, xff): self.headers = {"x-forwarded-for": xff}

    for _ in range(3):
        ratelimit.limit(Req("5.5.5.5"), "proxy", max_hits=3, window_seconds=60)
    ratelimit.limit(Req("6.6.6.6"), "proxy", max_hits=3, window_seconds=60)   # different real client: fine
    with pytest.raises(HTTPException):
        ratelimit.limit(Req("5.5.5.5"), "proxy", max_hits=3, window_seconds=60)


def test_database_url_is_configurable(tmp_path):
    """AGRILINK_DATABASE_URL overrides the default SQLite file."""
    import subprocess, sys
    url = f"sqlite:///{tmp_path}/custom.db"
    out = subprocess.run(
        [sys.executable, "-c", "from app.database import SQLALCHEMY_DATABASE_URL as u; print(u)"],
        env={**os.environ, "AGRILINK_DATABASE_URL": url}, capture_output=True, text=True,
        cwd=os.path.dirname(os.path.dirname(__file__)))
    assert out.stdout.strip() == url, out.stderr
