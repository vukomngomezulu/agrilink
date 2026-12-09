"""Load settings from agrilink-backend/.env so they don't have to be typed into
the terminal every time the server starts.

* Each line is NAME=value (blank lines and lines starting with # are ignored;
  quotes around the value are optional).
* A variable that is already set in the terminal wins over the file.
* On the very first start, if there is no .env yet, one is created from
  .env.example with a random AGRILINK_SECRET_KEY filled in, so sessions and codes
  survive restarts. To use Gmail, add a Gmail App Password (from the SMTP user account).
* Set AGRILINK_ENV_FILE to use a different file, or to "none" to skip it (the
  test suite does this).

.env holds secrets (including your Gmail app password). Don't share it or put it in the zip you
send to other people - they create their own.
"""
import os
import secrets
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
EXAMPLE = BACKEND_DIR / ".env.example"
PLACEHOLDER_SECRET = "change-me-to-a-long-random-text"

loaded_from = None      # path of the file that was read, for the startup message
created_now = False


def _parse(text: str) -> dict:
    values = {}
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        if line.startswith("export "):
            line = line[len("export "):]
        name, _, value = line.partition("=")
        name, value = name.strip(), value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        elif " #" in value:                      # allow trailing comments on unquoted values
            value = value.split(" #", 1)[0].rstrip()
        if name:
            values[name] = value
    return values


def load_env() -> None:
    global loaded_from, created_now
    choice = os.getenv("AGRILINK_ENV_FILE", "")
    if choice.lower() == "none":
        return
    path = Path(choice) if choice else BACKEND_DIR / ".env"
    if not path.exists() and not choice and EXAMPLE.exists():
        text = EXAMPLE.read_text(encoding="utf-8").replace(PLACEHOLDER_SECRET, secrets.token_urlsafe(48))
        try:
            path.write_text(text, encoding="utf-8")
            created_now = True
        except OSError:
            return
    if not path.exists():
        return
    for name, value in _parse(path.read_text(encoding="utf-8")).items():
        if value != "" and name not in os.environ:   # the terminal wins; empty lines in the file are "not set"
            os.environ[name] = value
    loaded_from = path


def startup_summary() -> str:
    """One line for the server log saying where settings and email are going."""
    host = os.getenv("AGRILINK_SMTP_HOST", "").strip()
    parts = []
    if created_now:
        parts.append(f"created {loaded_from.name} with a new secret key - configure Gmail SMTP to send real email")
    elif loaded_from:
        parts.append(f"settings loaded from {loaded_from}")
    if host:
        key = os.getenv("AGRILINK_SMTP_PASSWORD", "")
        hint = "" if key.startswith("re_") or "resend" not in host else " (WARNING: Resend API keys start with re_)"
        parts.append(f"email: via {host}:{os.getenv('AGRILINK_SMTP_PORT', '587')} from "
                     f"{os.getenv('AGRILINK_MAIL_FROM', 'AgriLink <no-reply@agrilink.local>')}{hint}")
    else:
        parts.append("email: NOT configured - emails are printed here and saved to outbox/ "
                     "(set AGRILINK_SMTP_* in .env to send real email)")
    if os.getenv("AGRILINK_EXPOSE_OTP") == "1":
        parts.append("codes are also shown on screen (AGRILINK_EXPOSE_OTP=1)")
    return "[agrilink] " + " | ".join(parts)
