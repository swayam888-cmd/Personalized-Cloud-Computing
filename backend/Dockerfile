# Personalized Cloud Computing — Backend Container Image
#
# WHY python:3.12-slim?
# - Small footprint (~150 MB vs ~1 GB full Debian image)
# - Mature prebuilt wheels for psycopg2-binary, bcrypt, cryptography, and psutil
#
# Build standalone:  docker build -t cloud-backend ./backend
# Or via Compose:    docker compose up --build

FROM python:3.12-slim

# Prevent .pyc clutter and flush logs immediately to Docker stdout/stderr
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

# Create a non-root user so the API process never runs with root privileges
RUN groupadd --system --gid 10001 appgroup \
    && useradd --system --uid 10001 --gid appgroup --create-home appuser

# Install Python dependencies first to leverage Docker layer caching
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

# Copy Alembic migration setup, application code, and startup script
COPY alembic.ini ./
COPY alembic ./alembic
COPY app ./app
COPY entrypoint.sh ./entrypoint.sh

# Pre-create storage directory with non-root ownership so fresh named volumes
# inherit writable permissions automatically
RUN chmod +x /app/entrypoint.sh \
    && mkdir -p /app/storage /app/backups \
    && chown -R appuser:appgroup /app

USER appuser

EXPOSE 8000

# Use Python stdlib so the slim image needs no extra curl/wget package
HEALTHCHECK --interval=15s --timeout=5s --start-period=20s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/api/health', timeout=3)" || exit 1

ENTRYPOINT ["/app/entrypoint.sh"]
