FROM python:3.11-slim

# Python runtime configuration
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# Application configuration
ENV APP_DATABASE_MODE=production \
    PORT=8000

WORKDIR /app

# Install pinned Python dependencies
COPY requirements.txt .

RUN python -m pip install --upgrade pip \
    && python -m pip install -r requirements.txt \
    && python -m pip check

# Create a non-root application user
RUN groupadd --system appgroup \
    && useradd --system \
       --gid appgroup \
       --create-home appuser

# Copy application files
COPY --chown=appuser:appgroup . .

# Prepare writable runtime directories
RUN mkdir -p \
        /app/data/processed \
        /app/outputs \
        /app/deployment \
    && chown appuser:appgroup /app \
    && chown -R appuser:appgroup \
        /app/data \
        /app/outputs \
        /app/deployment

# Run without root privileges
USER appuser

EXPOSE 8000

# Application health check
HEALTHCHECK --interval=30s \
    --timeout=10s \
    --start-period=60s \
    --retries=3 \
    CMD python -c "import os, urllib.request; urllib.request.urlopen('http://127.0.0.1:' + os.environ.get('PORT', '8000') + '/health', timeout=5).close()"

# Provision and validate before starting
CMD ["sh", "-c", "python scripts/download_production_bundle.py && python scripts/provision_production_data.py && python scripts/validate_production.py && exec python -m uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000} --workers 1 --no-proxy-headers"]
