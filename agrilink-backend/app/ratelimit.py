"""A small in-process fixed-window rate limiter.

Good enough to blunt brute-force on login / forgot-password / OTP in this
prototype. A multi-process or multi-host deployment would move this to Redis,
but the call sites stay the same.
"""
import os
import threading
import time
from collections import defaultdict

from fastapi import HTTPException, Request

_hits = defaultdict(list)
_lock = threading.Lock()


def _enabled() -> bool:
    # Read at call time so tests can toggle it. Off during the test suite
    # (set in tests/conftest.py) so repeated fixture logins aren't throttled.
    return os.getenv("AGRILINK_RATELIMIT", "on").lower() not in ("off", "0", "false")


def _trust_proxy() -> bool:
    return os.getenv("AGRILINK_TRUST_PROXY", "").lower() in ("1", "true", "on")


def _client_ip(request: Request) -> str:
    # X-Forwarded-For is client-controlled unless a trusted reverse proxy sets
    # it, so it is ignored by default; otherwise rotating the header would
    # give every attempt a fresh rate-limit bucket. Set AGRILINK_TRUST_PROXY=1
    # only when the API sits behind a proxy that overwrites the header.
    fwd = request.headers.get("x-forwarded-for") if _trust_proxy() else None
    if fwd:
        return fwd.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def limit(request: Request, bucket: str, max_hits: int, window_seconds: int, extra_key: str = ""):
    """Raise 429 if this (ip, bucket, extra_key) has exceeded max_hits in the
    last window_seconds. extra_key lets us also throttle per-email."""
    if not _enabled():
        return
    key = f"{bucket}:{_client_ip(request)}:{extra_key.lower()}"
    now = time.time()
    with _lock:
        recent = [t for t in _hits[key] if now - t < window_seconds]
        if len(recent) >= max_hits:
            retry = int(window_seconds - (now - recent[0])) + 1
            raise HTTPException(429, f"Too many attempts. Try again in {retry}s.")
        recent.append(now)
        _hits[key] = recent
