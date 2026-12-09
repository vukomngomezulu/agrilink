"""AgriLink email delivery for security codes and user notifications.

* Gmail (smtp.gmail.com): port 587 STARTTLS or 465 implicit SSL, with AUTH LOGIN
  preferred. Gmail sometimes closes the connection on the default AUTH PLAIN
  mechanism; choosing LOGIN also surfaces the actual Google 535 error.
* Other SMTP providers: standard smtplib automatic authentication by default.
* No configured SMTP host: local-development outbox, as in previous versions.
* A short retry is allowed only *before* message submission, to avoid knowingly
  duplicating an email if the server disconnects after accepting it.

An SMTP 535 BadCredentials response cannot be fixed in Python: the user must
provide a valid app password for the same Gmail account as AGRILINK_SMTP_USER.
"""
import os
import smtplib
import ssl
import threading
import time
from collections import deque
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from email.message import EmailMessage
from email.utils import formataddr
from pathlib import Path

SENT = deque(maxlen=200)  # compatibility with the existing test suite
_lock = threading.Lock()
_email_workers = ThreadPoolExecutor(max_workers=2, thread_name_prefix="agrilink-mail")
APP_NAME = "AgriLink"
LAST_ERROR = {"error": None}


def _is_gmail(host: str) -> bool:
    return host.lower().rstrip(".") == "smtp.gmail.com"


def _cfg():
    host = os.getenv("AGRILINK_SMTP_HOST", "").strip()
    user = os.getenv("AGRILINK_SMTP_USER", "").strip()
    password = os.getenv("AGRILINK_SMTP_PASSWORD", "")
    if _is_gmail(host):
        # Google's 16-character app passwords are sometimes displayed with spaces.
        password = "".join(password.split())
    sender = os.getenv("AGRILINK_MAIL_FROM", "").strip()
    if _is_gmail(host) and user and (not sender or "@agrilink.local" in sender.lower()):
        sender = formataddr((APP_NAME, user))
    return {
        "host": host,
        "port": int(os.getenv("AGRILINK_SMTP_PORT", "587") or 587),
        "user": user,
        "password": password,
        "tls": os.getenv("AGRILINK_SMTP_TLS", "on").lower() not in ("off", "0", "false"),
        "auth": os.getenv("AGRILINK_SMTP_AUTH", "login" if _is_gmail(host) else "auto").strip().lower(),
        "cafile": os.getenv("AGRILINK_SMTP_CAFILE") or None,
        "sender": sender or "AgriLink <no-reply@agrilink.local>",
        "outbox": Path(os.getenv("AGRILINK_OUTBOX_DIR", Path(__file__).resolve().parent.parent / "outbox")),
    }


def smtp_enabled() -> bool:
    return bool(_cfg()["host"])


def _deliverable(to: str) -> bool:
    return bool(to) and "@" in to and not to.endswith("@removed.local")


def _login(s, cfg):
    if not cfg["user"]:
        return  # anonymous SMTP is useful for local development relays
    if not cfg["password"]:
        raise ValueError("SMTP password is empty; set AGRILINK_SMTP_PASSWORD in .env")
    mode = cfg["auth"]
    if mode not in ("auto", "login", "plain"):
        raise ValueError("AGRILINK_SMTP_AUTH must be auto, login or plain")
    if mode == "auto":
        s.login(cfg["user"], cfg["password"])
        return
    # smtplib.login() chooses PLAIN before LOGIN by default. This changes ONLY
    # the advertised preference on this one SMTP connection, not its credentials.
    # Gmail-specific AUTH LOGIN was verified to elicit a useful 535 response.
    capabilities = s.esmtp_features.get("auth", "").upper().split()
    if mode.upper() not in capabilities:
        raise smtplib.SMTPNotSupportedError(f"SMTP server does not offer AUTH {mode.upper()}")
    s.esmtp_features["auth"] = mode.upper()
    s.login(cfg["user"], cfg["password"], initial_response_ok=False)


def _error_message(exc: Exception, cfg: dict, stage: str) -> str:
    if isinstance(exc, smtplib.SMTPAuthenticationError):
        code = exc.smtp_code
        if _is_gmail(cfg["host"]) and code == 535:
            return ("SMTPAuthenticationError (535): Gmail rejected the username/app password. "
                    "Create a new Google App Password while signed into AGRILINK_SMTP_USER "
                    "and update this project's .env. Do not use your regular Gmail password.")
        return f"SMTPAuthenticationError ({code}): {exc.smtp_error!r}"
    if isinstance(exc, smtplib.SMTPServerDisconnected):
        return (f"SMTPServerDisconnected during {stage}: connection closed unexpectedly"
                + ("; check the Gmail app password/account and SMTP AUTH method"
                   if stage == "authentication" and _is_gmail(cfg["host"]) else ""))
    return f"{type(exc).__name__} during {stage}: {exc}"


def _send_smtp(cfg, msg: EmailMessage) -> bool:
    """Submit an email, returning True only after SMTP accepts it.

    Do not retry after submission starts: a disconnect during DATA can occur
    after the remote server has accepted the message, so retries could duplicate.
    """
    stage = "configuration"
    try:
        if _is_gmail(cfg["host"]) and cfg["port"] not in (465, 587):
            raise ValueError("Gmail SMTP requires port 587 (STARTTLS) or 465 (SSL)")
        if _is_gmail(cfg["host"]) and cfg["port"] == 587 and not cfg["tls"]:
            raise ValueError("Gmail port 587 requires AGRILINK_SMTP_TLS=on")
        if _is_gmail(cfg["host"]) and not cfg["user"]:
            raise ValueError("AGRILINK_SMTP_USER must be the Gmail address")
        ctx = ssl.create_default_context(cafile=cfg["cafile"])
    except Exception as exc:
        error = _error_message(exc, cfg, stage)
        LAST_ERROR["error"] = error
        print(f"[mail] to {msg['To']}: {error}", flush=True)
        return False

    for attempt in (1, 2):
        stage = "connection"
        try:
            if cfg["port"] in (465, 2465):
                conn = smtplib.SMTP_SSL(cfg["host"], cfg["port"], timeout=20, context=ctx)
            else:
                conn = smtplib.SMTP(cfg["host"], cfg["port"], timeout=20)
            with conn as s:
                if cfg["port"] not in (465, 2465) and cfg["tls"]:
                    stage = "STARTTLS"
                    s.starttls(context=ctx)
                if _is_gmail(cfg["host"]) and hasattr(s, "ehlo"):
                    s.ehlo()  # re-advertise AUTH capabilities after TLS
                stage = "authentication"
                _login(s, cfg)
                stage = "message submission"
                s.send_message(msg)
            LAST_ERROR["error"] = None
            print(f"[mail] sent {msg['Subject']!r} to {msg['To']} via {cfg['host']}", flush=True)
            return True
        except Exception as exc:
            # Authentication rejection is final; a retry will not fix bad credentials.
            # Retry transient connection drops once *before* send_message is called.
            transient = (not isinstance(exc, smtplib.SMTPResponseException)
                         and isinstance(exc, (smtplib.SMTPServerDisconnected, TimeoutError, ConnectionError, OSError)))
            if attempt == 1 and transient and stage != "message submission":
                print(f"[mail] temporary SMTP failure at {stage}; retrying once", flush=True)
                time.sleep(0.5)
                continue
            error = _error_message(exc, cfg, stage)
            LAST_ERROR["error"] = error
            print(f"[mail] SMTP send to {msg['To']} failed: {error}", flush=True)
            return False
    return False


def _write_outbox(cfg, to: str, subject: str, body: str):
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S-%f")
    safe_to = "".join(c if c.isalnum() or c in "@._-" else "_" for c in to)
    try:
        cfg["outbox"].mkdir(parents=True, exist_ok=True)
        out = cfg["outbox"] / f"{stamp}_{safe_to}.txt"
        out.write_text(f"To: {to}\nSubject: {subject}\n\n{body}\n", encoding="utf-8")
        out.chmod(0o600)  # login and password-reset codes are confidential
    except Exception as exc:
        print(f"[mail] could not write outbox file: {exc}", flush=True)
    bar = "-" * 64
    print(f"\n{bar}\n[mail] To: {to}\n[mail] Subject: {subject}\n\n{body}\n{bar}\n", flush=True)


def send_email(to: str, subject: str, body: str, wait: bool = False):
    """Send (or in no-SMTP mode, locally save) a text email.

    For asynchronous delivery, True means *queued in this process*, not delivered.
    In-app notifications are saved separately by app.notify and remain available
    even if SMTP is unavailable. For a deterministic delivery check use wait=True.
    """
    if not _deliverable(to):
        return False
    subject = f"{APP_NAME}: {subject}"
    body = body.rstrip() + f"\n\n- The {APP_NAME} team\n(This is an automated message.)"
    with _lock:
        SENT.append({"to": to, "subject": subject, "body": body})
    cfg = _cfg()
    if cfg["host"]:
        msg = EmailMessage()
        msg["From"], msg["To"], msg["Subject"] = cfg["sender"], to, subject
        msg.set_content(body)
        if wait:
            return _send_smtp(cfg, msg)
        _email_workers.submit(_send_smtp, cfg, msg)
    else:
        _write_outbox(cfg, to, subject, body)
    return True


def last_to(address: str):
    """Most recent message dispatched to an address (tests)."""
    for m in reversed(SENT):
        if m["to"] == address:
            return m
    return None
