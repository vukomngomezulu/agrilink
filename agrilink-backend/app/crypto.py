"""At-rest encryption for sensitive blobs (verification documents).

The SRS (3.3.2) states that uploaded identification/licence documents are
stored encrypted. This provides that: Fernet (AES-128-CBC + HMAC) with a key
derived from AGRILINK_DOC_KEY, or, if that isn't set, from the app secret so a
single configured secret still yields encrypted-at-rest storage rather than
plaintext.
"""
import base64
import hashlib
import os

from cryptography.fernet import Fernet, InvalidToken

from .auth import SECRET_KEY

_PREFIX = "enc:v1:"


def _fernet() -> Fernet:
    raw = os.getenv("AGRILINK_DOC_KEY") or SECRET_KEY
    key = base64.urlsafe_b64encode(hashlib.sha256(raw.encode()).digest())
    return Fernet(key)


def encrypt(plaintext: str) -> str:
    token = _fernet().encrypt(plaintext.encode()).decode()
    return _PREFIX + token


def decrypt(stored: str) -> str:
    """Decrypt a value written by encrypt(). Values without the prefix are
    returned as-is so documents saved by an older build still open."""
    if not stored or not stored.startswith(_PREFIX):
        return stored
    try:
        return _fernet().decrypt(stored[len(_PREFIX):].encode()).decode()
    except InvalidToken:
        return ""
