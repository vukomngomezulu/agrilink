"""One-time 6-digit codes sent by email (2FA sign-in and turning 2FA on).

Only a keyed hash is stored on the user, together with its purpose, an expiry
and an attempt counter. Issuing a new code replaces the previous one.
"""
import hashlib
import hmac
import secrets
from datetime import timedelta

from . import auth
from .auth import utcnow

TTL_MIN = 10
MAX_ATTEMPTS = 5


def _hash(user_id: str, purpose: str, code: str) -> str:
    return hmac.new(auth.SECRET_KEY.encode(), f"{user_id}:{purpose}:{code}".encode(), hashlib.sha256).hexdigest()


def issue(user, purpose: str) -> str:
    """Create a fresh code for `purpose` (caller commits and emails it)."""
    code = f"{secrets.randbelow(10 ** 6):06d}"
    user.code_hash = _hash(user.id, purpose, code)
    user.code_purpose = purpose
    user.code_expires = utcnow() + timedelta(minutes=TTL_MIN)
    user.code_attempts = 0
    return code


def check(user, purpose: str, code: str) -> bool:
    """True if `code` is the live code for `purpose`; consumes it on success and
    counts a failed attempt otherwise (caller commits either way)."""
    if (not user.code_hash or user.code_purpose != purpose or not user.code_expires
            or user.code_expires < utcnow() or (user.code_attempts or 0) >= MAX_ATTEMPTS):
        return False
    if hmac.compare_digest(user.code_hash, _hash(user.id, purpose, (code or "").strip())):
        user.code_hash = user.code_purpose = user.code_expires = None
        user.code_attempts = 0
        return True
    user.code_attempts = (user.code_attempts or 0) + 1
    return False
