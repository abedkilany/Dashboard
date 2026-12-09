FROM ghcr.io/astral-sh/uv:0.8.22@sha256:9874eb7afe5ca16c363fe80b294fe700e460df29a55532bbfea234a0f12eddb1 AS uv
FROM python:3.12.11-slim-bookworm@sha256:519591d6871b7bc437060736b9f7456b8731f1499a57e22e6c285135ae657bf7

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_CACHE_DIR=/tmp/uv-cache \
    PYTHONPATH=/app/src \
    PATH="/app/.venv/bin:${PATH}"

COPY --from=uv /uv /uvx /bin/

WORKDIR /app
COPY pyproject.toml uv.lock ./
COPY src/ ./src/
COPY migrations/ ./migrations/
COPY analytics_migrations/ ./analytics_migrations/
COPY alembic.ini ./
COPY analytics_alembic.ini ./

RUN uv sync --frozen --no-dev \
    && rm -rf "$UV_CACHE_DIR" \
    && chown -R 65532:65532 /app

USER 65532:65532
EXPOSE 8000
CMD ["uvicorn", "dashboard_api.main:app", "--host", "0.0.0.0", "--port", "8000", "--no-access-log"]
