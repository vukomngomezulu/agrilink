#!/bin/sh
# Container start-up for the AgriLink API.
set -e

# A stable secret is required: without it every restart would sign everyone out
# and invalidate all emailed codes.
if [ -z "$AGRILINK_SECRET_KEY" ]; then
  echo "ERROR: AGRILINK_SECRET_KEY is not set. Put a long random value in the .env file." >&2
  echo "       Generate one with:  python -c \"import secrets; print(secrets.token_urlsafe(48))\"" >&2
  exit 1
fi

mkdir -p "$AGRILINK_MEDIA_DIR" "$AGRILINK_OUTBOX_DIR"

# Optional demo data (admin / farmer / buyer / driver accounts and sample
# listings). seed.py only adds what is missing, so running it every start is safe.
if [ "${AGRILINK_SEED:-0}" = "1" ]; then
  python seed.py
fi

# ONE worker on purpose: the rate limiter, live updates (SSE) and the order
# time-limit sweep all live inside this single process.
exec python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 1 --root-path "${AGRILINK_ROOT_PATH:-}"
