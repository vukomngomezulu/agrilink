# AgriLink API image (FastAPI + SQLite). Build context: agrilink-backend/
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

# Dependencies first, so rebuilding after a code change reuses this cached layer.
COPY requirements.txt .
RUN pip install --timeout 300 --retries 10 -r requirements.txt

COPY . .

# Run as a normal user, not root. /data is the only place the app writes to.
RUN useradd --create-home --uid 10001 agrilink \
 && mkdir -p /data \
 && sed -i 's/\r$//' docker-entrypoint.sh \
 && chown -R agrilink:agrilink /app /data
USER agrilink

# Settings that make the app container-friendly. Everything else (secret key,
# email, origins) comes from the .env file through docker-compose.
#  - AGRILINK_ENV_FILE=none : never try to create/read a .env inside the container
#  - the database, product photos and the email outbox live in the /data volume
ENV AGRILINK_ENV_FILE=none \
    AGRILINK_DATABASE_URL=sqlite:////data/agrilink.db \
    AGRILINK_MEDIA_DIR=/data/media \
    AGRILINK_OUTBOX_DIR=/data/outbox

VOLUME ["/data"]
EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=30s --retries=3 \
  CMD python -c "import sys,urllib.request; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8000/', timeout=4).status == 200 else 1)"

ENTRYPOINT ["sh", "./docker-entrypoint.sh"]
