import os
import secrets
import warnings
from datetime import datetime, timedelta, timezone
from typing import Optional
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from passlib.context import CryptContext
from sqlalchemy.orm import Session

from . import models
from .database import get_db


def utcnow() -> datetime:
    """Naive UTC 'now' (the DB columns are naive). Central helper so we stop
    sprinkling the deprecated datetime.utcnow() through the codebase."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


# SECRET_KEY is read from the environment. There is deliberately no committed
# default: a hard-coded secret in source means anyone with the repo can forge a
# token for any user. If the env var is missing we generate a random,
# process-local key and warn loudly - tokens then simply don't survive a
# restart, which is the safe failure mode for a prototype.
SECRET_KEY = os.getenv("AGRILINK_SECRET_KEY")
if not SECRET_KEY:
    SECRET_KEY = secrets.token_urlsafe(48)
    warnings.warn(
        "AGRILINK_SECRET_KEY is not set - using a random ephemeral key. "
        "Set it in the environment for stable sessions in production.",
        RuntimeWarning,
    )

ALGORITHM = "HS256"
# Access tokens are short-lived now (was 7 days). Override with
# AGRILINK_TOKEN_MINUTES if you need longer for a demo.
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("AGRILINK_TOKEN_MINUTES", 12 * 60))

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="auth/login")


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(plain: str, hashed: str) -> bool:
    return pwd_context.verify(plain, hashed)


def create_access_token(user: "models.User") -> str:
    """Encode the user id, expiry, and the user's current session version. The
    session version lets us invalidate every existing token for a user (on a
    password change or reset) by bumping it server-side - see get_current_user."""
    expire = utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode = {"sub": user.id, "sv": user.session_version or 0, "exp": expire}
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)


def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)) -> models.User:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id: Optional[str] = payload.get("sub")
        if user_id is None:
            raise credentials_exception
        # A 2FA challenge token (issued after the password step only) is not a
        # session. Real access tokens never carry a "stage" claim.
        if "stage" in payload:
            raise credentials_exception
    except JWTError:
        raise credentials_exception
    user = db.query(models.User).filter(models.User.id == user_id).first()
    if user is None:
        raise credentials_exception
    # Reject tokens issued before the user's last credential change.
    if int(payload.get("sv", 0)) != int(user.session_version or 0):
        raise credentials_exception
    return user


STREAM_TICKET_SECONDS = 60


def create_stream_ticket(user: "models.User") -> str:
    """A 60-second, single-purpose token for opening the SSE stream. EventSource
    can't send an Authorization header, so the stream URL carries a credential;
    using a short-lived ticket (not the real access token) keeps the long-lived
    session token out of URLs, server logs and browser history."""
    exp = utcnow() + timedelta(seconds=STREAM_TICKET_SECONDS)
    return jwt.encode({"sub": user.id, "sv": user.session_version or 0, "stage": "sse", "exp": exp},
                      SECRET_KEY, algorithm=ALGORITHM)


def user_from_stream_ticket(ticket: str, db: Session):
    """Resolve a user from an SSE ticket (only). Access tokens and 2FA challenge
    tokens are not accepted here. Returns None if invalid/expired/revoked."""
    try:
        payload = jwt.decode(ticket, SECRET_KEY, algorithms=[ALGORITHM])
    except JWTError:
        return None
    if payload.get("stage") != "sse":
        return None
    user = db.query(models.User).filter(models.User.id == payload.get("sub")).first()
    if not user or int(payload.get("sv", 0)) != int(user.session_version or 0):
        return None
    return user


def user_from_token(token: str, db: Session):
    """Resolve a user from a raw access-token string (no FastAPI dependency).
    Returns None if invalid/revoked."""
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
    except JWTError:
        return None
    if "stage" in payload:      # 2FA challenge tokens are not sessions
        return None
    user = db.query(models.User).filter(models.User.id == payload.get("sub")).first()
    if not user or int(payload.get("sv", 0)) != int(user.session_version or 0):
        return None
    return user


def require_role(*roles):
    def checker(user: models.User = Depends(get_current_user)) -> models.User:
        if user.role not in roles:
            raise HTTPException(status_code=403, detail=f"Requires role: {', '.join(roles)}")
        return user
    return checker
