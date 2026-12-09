import hashlib
import hmac
import os
import re
import secrets
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Request
from jose import JWTError, jwt
from sqlalchemy import func
from sqlalchemy.orm import Session

from .. import models, schemas, auth, notify, ratelimit, mailer, codes, validators
from ..auth import utcnow
from ..database import get_db

router = APIRouter(prefix="/auth", tags=["auth"])

OTP_TTL_MIN = 10
OTP_MAX_ATTEMPTS = 5
# When set, the reset OTP and 2FA codes are returned in the API response so the sandbox UI can
# show it without email/SMS infrastructure. OFF by default: returning the OTP
# to the caller is an account-takeover hole, so it must be opted into explicitly.
EXPOSE_OTP = os.getenv("AGRILINK_EXPOSE_OTP") == "1"


def _norm_email(email: str) -> str:
    return (email or "").strip().lower()


def _find_by_email(db: Session, email: str):
    return db.query(models.User).filter(func.lower(models.User.email) == _norm_email(email)).first()


def _username_taken(db: Session, username: str, exclude_id=None) -> bool:
    q = db.query(models.User).filter(func.lower(models.User.username) == username.lower())
    if exclude_id:
        q = q.filter(models.User.id != exclude_id)
    return q.first() is not None


def _auto_username(db: Session, email: str) -> str:
    base = re.sub(r"[^A-Za-z0-9_.]", "", email.split("@")[0])[:24] or "user"
    if len(base) < 3:
        base = base + "user"
    candidate, n = base, 1
    while _username_taken(db, candidate):
        n += 1
        candidate = f"{base}{n}"
    return candidate


def _otp_hash(otp: str) -> str:
    return hashlib.sha256((auth.SECRET_KEY + otp).encode()).hexdigest()


@router.post("/register")
def register(payload: schemas.UserCreate, request: Request, db: Session = Depends(get_db)):
    """Self-registration. Every field is validated in schemas.UserCreate. The
    account is created *unverified* and a 6-digit code is emailed; entering it
    at /auth/register/verify verifies the account and signs the person in."""
    ratelimit.limit(request, "register", max_hits=10, window_seconds=600)
    existing = _find_by_email(db, payload.email)
    if existing and existing.email_verified is False:
        # Registered before but never entered the code: replace that attempt.
        db.delete(existing)
        db.flush()
    elif existing:
        raise HTTPException(400, "Email already registered")
    if payload.role not in ("farmer", "buyer", "transport"):
        raise HTTPException(400, "Role must be farmer, buyer, or transport (admin created separately)")
    if payload.username:
        if _username_taken(db, payload.username):
            raise HTTPException(400, "That username is already taken")
        username = payload.username
    else:
        username = _auto_username(db, payload.email)

    user = models.User(
        name=f"{payload.first_name} {payload.last_name}", first_name=payload.first_name, last_name=payload.last_name,
        email=payload.email, username=username, phone=payload.phone, address=payload.address,
        hashed_password=auth.hash_password(payload.password),
        role=payload.role, zone=payload.zone, gender=payload.gender, date_of_birth=payload.date_of_birth,
        email_verified=False, verified="unverified",
        vehicle_reg=payload.vehicle_reg, vehicle_type=payload.vehicle_type,
    )
    db.add(user)
    db.flush()
    return _start_email_check(db, user)


def _verify_token(user) -> str:
    return jwt.encode({"sub": user.id, "stage": "verify_email", "exp": utcnow() + timedelta(minutes=30)},
                      auth.SECRET_KEY, algorithm=auth.ALGORITHM)


def _start_email_check(db, user) -> dict:
    """Email a fresh verification code and hand back the token that pairs with it."""
    code = codes.issue(user, "verify_email")
    db.commit()
    mailer.send_email(user.email, "Your verification code",
                      f"Hi {user.first_name or user.name},\n\nWelcome to AgriLink! Your verification code is: {code}\n\n"
                      f"Enter it in the app to finish creating your account. It expires in {codes.TTL_MIN} minutes.\n"
                      "If you didn't sign up for AgriLink, ignore this email.")
    return _sandbox({"verification_required": True, "verify_token": _verify_token(user),
                     "sent_to": validators.mask_email(user.email)}, code)


def _user_from_verify_token(db, token: str):
    try:
        data = jwt.decode(token, auth.SECRET_KEY, algorithms=[auth.ALGORITHM])
    except JWTError:
        raise HTTPException(400, "This verification session expired - register or sign in again to get a new code")
    if data.get("stage") != "verify_email":
        raise HTTPException(400, "Invalid verification session")
    user = db.query(models.User).filter(models.User.id == data.get("sub")).first()
    if not user:
        raise HTTPException(400, "Invalid verification session")
    return user


@router.post("/register/verify")
def verify_email(payload: schemas.VerifyEmailIn, request: Request, db: Session = Depends(get_db)):
    """Enter the emailed code: the account becomes verified and is signed in."""
    ratelimit.limit(request, "verify-email", max_hits=10, window_seconds=300)
    user = _user_from_verify_token(db, payload.verify_token)
    if user.email_verified is not False:
        raise HTTPException(400, "This account is already verified - sign in instead")
    ok = codes.check(user, "verify_email", payload.code)
    if not ok:
        db.commit()                      # keep the failed-attempt count
        raise HTTPException(400, "That code is incorrect or has expired")
    user.email_verified = True
    user.email_verified_at = user.verified_at = utcnow()
    user.verified = "verified"
    what = {"farmer": "list your produce, seeds and livestock",
            "transport": "see the delivery queue and accept deliveries",
            "buyer": "order fresh produce from local farmers"}.get(user.role, "use AgriLink")
    notify.notify(db, user.id, "verification", "Your AgriLink account is verified",
                  f"Your email address is confirmed and your account is verified. You can now {what}.")
    db.commit()
    db.refresh(user)
    return _session(user)


@router.post("/register/resend")
def resend_verification(payload: schemas.VerifyTokenIn, request: Request, db: Session = Depends(get_db)):
    ratelimit.limit(request, "verify-resend", max_hits=3, window_seconds=600)
    user = _user_from_verify_token(db, payload.verify_token)
    if user.email_verified is not False:
        raise HTTPException(400, "This account is already verified - sign in instead")
    return _start_email_check(db, user)


def _session(user):
    return {"access_token": auth.create_access_token(user), "token_type": "bearer",
            "user": schemas.UserOut.model_validate(user).model_dump(mode="json")}


def _challenge_token(user) -> str:
    return jwt.encode({"sub": user.id, "stage": "2fa", "exp": utcnow() + timedelta(minutes=10)},
                      auth.SECRET_KEY, algorithm=auth.ALGORITHM)


def _sandbox(extra: dict, code: str) -> dict:
    if EXPOSE_OTP:
        extra["sandbox_code"] = code
    return extra


@router.post("/login")
def login(payload: schemas.UserLogin, request: Request, db: Session = Depends(get_db)):
    ident = (payload.email or "").strip()
    # Throttle brute force: per-IP and per-identifier.
    ratelimit.limit(request, "login", max_hits=10, window_seconds=300, extra_key=ident)
    user = _find_by_email(db, ident)
    if not user and ident:
        user = db.query(models.User).filter(func.lower(models.User.username) == ident.lower()).first()
    if not user or not auth.verify_password(payload.password, user.hashed_password):
        raise HTTPException(401, "Incorrect email or password")
    if user.email_verified is False:
        # Registered but never entered the emailed code: send a fresh one.
        return _start_email_check(db, user)
    if user.email_2fa_enabled:
        # Password OK but 2FA is on: email a 6-digit code and hand back a
        # short-lived challenge token, NOT a session. Completed at /auth/login/2fa.
        code = codes.issue(user, "login")
        db.commit()
        _email_login_code(user, code)
        return _sandbox({"twofa_required": True, "login_token": _challenge_token(user),
                         "sent_to": validators.mask_email(user.email)}, code)
    return _session(user)


def _email_login_code(user, code):
    mailer.send_email(user.email, "Your sign-in code",
                      f"Hi {user.first_name or user.name},\n\nYour AgriLink sign-in code is: {code}\n\n"
                      f"It expires in {codes.TTL_MIN} minutes. If you didn't try to sign in, change your password.")


def _user_from_challenge(db, token: str):
    try:
        data = jwt.decode(token, auth.SECRET_KEY, algorithms=[auth.ALGORITHM])
    except JWTError:
        raise HTTPException(400, "Your sign-in session expired - sign in again")
    if data.get("stage") != "2fa":
        raise HTTPException(400, "Invalid sign-in session")
    user = db.query(models.User).filter(models.User.id == data.get("sub")).first()
    if not user or not user.email_2fa_enabled:
        raise HTTPException(400, "Two-factor is not set up for this account")
    return user


@router.post("/login/2fa")
def login_2fa(payload: schemas.TwoFactorLoginIn, request: Request, db: Session = Depends(get_db)):
    """Second step of a 2FA login: the challenge token + the emailed code."""
    ratelimit.limit(request, "login-2fa", max_hits=10, window_seconds=300)
    user = _user_from_challenge(db, payload.login_token)
    ok = codes.check(user, "login", payload.code)
    db.commit()
    if not ok:
        raise HTTPException(400, "That code is incorrect or has expired")
    return _session(user)


@router.post("/login/2fa/resend")
def login_2fa_resend(payload: schemas.LoginTokenIn, request: Request, db: Session = Depends(get_db)):
    ratelimit.limit(request, "login-2fa-resend", max_hits=3, window_seconds=600)
    user = _user_from_challenge(db, payload.login_token)
    code = codes.issue(user, "login")
    db.commit()
    _email_login_code(user, code)
    return _sandbox({"ok": True, "sent_to": validators.mask_email(user.email)}, code)


# ------------------------------------------------- 2FA by email: turn on / off
@router.post("/2fa/start")
def twofa_start(request: Request, user: models.User = Depends(auth.get_current_user), db: Session = Depends(get_db)):
    """Step 1 of turning 2FA on: email a code to prove the address works."""
    ratelimit.limit(request, "2fa-start", max_hits=5, window_seconds=600, extra_key=user.id)
    if user.email_2fa_enabled:
        raise HTTPException(400, "Two-factor is already on")
    code = codes.issue(user, "enable_2fa")
    db.commit()
    mailer.send_email(user.email, "Confirm two-factor sign-in",
                      f"Hi {user.first_name or user.name},\n\nEnter this code in AgriLink to turn on two-factor "
                      f"sign-in: {code}\n\nIt expires in {codes.TTL_MIN} minutes.")
    return _sandbox({"ok": True, "sent_to": validators.mask_email(user.email)}, code)


@router.post("/2fa/enable")
def twofa_enable(payload: schemas.CodeIn, user: models.User = Depends(auth.get_current_user),
                 db: Session = Depends(get_db)):
    ok = codes.check(user, "enable_2fa", payload.code)
    if ok:
        user.email_2fa_enabled = True
    db.commit()
    if not ok:
        raise HTTPException(400, "That code is incorrect or has expired")
    notify.notify(db, user.id, "security", "Two-factor sign-in turned on",
                  "From now on we'll email you a code each time you sign in.")
    db.commit()
    return {"ok": True, "email_2fa_enabled": True}


@router.post("/2fa/disable")
def twofa_disable(payload: schemas.PasswordIn, user: models.User = Depends(auth.get_current_user),
                  db: Session = Depends(get_db)):
    if not auth.verify_password(payload.password, user.hashed_password):
        raise HTTPException(400, "Your password is incorrect")
    user.email_2fa_enabled = False
    user.code_hash = user.code_purpose = user.code_expires = None
    notify.notify(db, user.id, "security", "Two-factor sign-in turned off",
                  "Signing in now only needs your password. If this wasn't you, change your password.")
    db.commit()
    return {"ok": True, "email_2fa_enabled": False}


@router.get("/me", response_model=schemas.UserOut)
def me(user: models.User = Depends(auth.get_current_user)):
    return user


@router.put("/me", response_model=schemas.UserOut)
def update_me(payload: schemas.ProfileUpdate, user: models.User = Depends(auth.get_current_user),
              db: Session = Depends(get_db)):
    data = payload.model_dump(exclude_unset=True)
    if data.get("email") is not None:
        other = _find_by_email(db, data["email"])
        if other and other.id != user.id:
            raise HTTPException(400, "That email is already in use")
        user.email = data["email"]
    if data.get("username") is not None:
        if _username_taken(db, data["username"], exclude_id=user.id):
            raise HTTPException(400, "That username is already taken")
        user.username = data["username"]
    if user.role != "transport":
        data.pop("vehicle_reg", None)
        data.pop("vehicle_type", None)
    for field in ("first_name", "last_name", "phone", "address", "zone", "vehicle_reg", "vehicle_type"):
        if data.get(field) is not None:
            setattr(user, field, data[field])
    if "first_name" in data or "last_name" in data:
        full = " ".join(x for x in (user.first_name, user.last_name) if x).strip()
        if full:
            user.name = full
    db.commit()
    db.refresh(user)
    return user


@router.post("/change-password")
def change_password(payload: schemas.ChangePasswordRequest, user: models.User = Depends(auth.get_current_user),
                    db: Session = Depends(get_db)):
    if not auth.verify_password(payload.current_password, user.hashed_password):
        raise HTTPException(400, "Your current password is incorrect")
    user.hashed_password = auth.hash_password(payload.new_password)
    user.session_version = (user.session_version or 0) + 1   # invalidate other sessions
    db.commit()
    db.refresh(user)
    return {"ok": True, "access_token": auth.create_access_token(user)}


@router.get("/preferences")
def get_preferences(user: models.User = Depends(auth.get_current_user)):
    return notify.get_prefs(user)


@router.put("/preferences")
def put_preferences(payload: schemas.PreferencesIn, user: models.User = Depends(auth.get_current_user),
                    db: Session = Depends(get_db)):
    prefs = notify.save_prefs(user, payload.language, payload.notifications)
    db.commit()
    return prefs


# ---------------------------------------------------------------------------
# Forgot password: email -> one-time code (OTP) -> new password
#   1. POST /auth/forgot-password  {email}          issues a 6-digit code
#   2. POST /auth/verify-otp       {email, otp}     swaps a correct code for a reset token
#   3. POST /auth/reset-password   {token, new_password}
# "Resend" in the app simply calls step 1 again (the old code stops working).
# ---------------------------------------------------------------------------
@router.post("/forgot-password")
def forgot_password(payload: schemas.ForgotPasswordRequest, request: Request, db: Session = Depends(get_db)):
    """Issue a one-time reset code.

    SECURITY: the code is NEVER returned in the API response by default, and
    the reply is identical whether or not the email is registered (so this
    endpoint can't be used to enumerate accounts or to reset someone else's
    password just by knowing their address). The code is delivered out-of-band
    (email/SMS in production). With no such infrastructure in this prototype,
    the code is emailed (see app/mailer.py - printed in the terminal when no
    SMTP server is configured); set AGRILINK_EXPOSE_OTP=1 to also return it in
    the response for local sandbox testing only."""
    ratelimit.limit(request, "forgot", max_hits=5, window_seconds=600, extra_key=payload.email or "")
    generic = {"ok": True, "message": "If that account exists, a reset code has been sent."}
    if EXPOSE_OTP:
        generic["sandbox_otp"] = None   # keep a stable response shape in sandbox mode
    user = _find_by_email(db, payload.email)
    if not user:
        return generic
    otp = f"{secrets.randbelow(10 ** 6):06d}"
    user.reset_otp = _otp_hash(otp)
    user.reset_otp_expires = utcnow() + timedelta(minutes=OTP_TTL_MIN)
    user.reset_otp_attempts = 0
    user.reset_token = None
    user.reset_token_expires = None
    db.commit()
    mailer.send_email(user.email, "Your password reset code",
                      f"Hi {user.first_name or user.name},\n\nYour AgriLink password reset code is: {otp}\n\n"
                      f"It expires in {OTP_TTL_MIN} minutes. If you didn't ask to reset your password, ignore this email.")
    if EXPOSE_OTP:
        return {**generic, "sandbox_otp": otp, "expires_in_minutes": OTP_TTL_MIN}
    return generic


@router.post("/verify-otp")
def verify_otp(payload: schemas.VerifyOtpRequest, request: Request, db: Session = Depends(get_db)):
    ratelimit.limit(request, "verify-otp", max_hits=10, window_seconds=600, extra_key=payload.email or "")
    user = _find_by_email(db, payload.email)
    bad = HTTPException(400, "That code is incorrect or has expired")
    if not user or not user.reset_otp or not user.reset_otp_expires or user.reset_otp_expires < utcnow():
        raise bad
    if (user.reset_otp_attempts or 0) >= OTP_MAX_ATTEMPTS:
        raise HTTPException(400, "Too many attempts - request a new code")
    if not hmac.compare_digest(user.reset_otp, _otp_hash(payload.otp.strip())):
        user.reset_otp_attempts = (user.reset_otp_attempts or 0) + 1
        db.commit()
        raise bad
    token = secrets.token_urlsafe(24)
    user.reset_otp = None
    user.reset_otp_expires = None
    user.reset_otp_attempts = 0
    user.reset_token = token
    user.reset_token_expires = utcnow() + timedelta(minutes=15)
    db.commit()
    return {"ok": True, "reset_token": token}


@router.post("/reset-password")
def reset_password(payload: schemas.ResetPasswordRequest, db: Session = Depends(get_db)):
    user = db.query(models.User).filter(models.User.reset_token == payload.token).first()
    if not user or not user.reset_token_expires or user.reset_token_expires < utcnow():
        raise HTTPException(400, "This reset link is invalid or has expired")
    user.hashed_password = auth.hash_password(payload.new_password)
    user.reset_token = None
    user.reset_token_expires = None
    user.session_version = (user.session_version or 0) + 1   # invalidate all existing sessions
    db.commit()
    return {"ok": True}
