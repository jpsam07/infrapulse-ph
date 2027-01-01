# Multi-stage production Dockerfile for InfraPulse PH API & CLI
FROM python:3.15-slim AS builder

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy

RUN pip install --no-cache-dir uv

WORKDIR /app

COPY pyproject.toml uv.lock README.md LICENSE ./
COPY src ./src
COPY dbt ./dbt
COPY eval ./eval
COPY contracts ./contracts
COPY alembic ./alembic
COPY alembic.ini ./

# postgres is needed when INFRAPULSE_POSTGRES_DSN is set. Dagster adds "--group orchestration".
ARG UV_GROUPS="--group postgres"
RUN uv sync --frozen --no-dev ${UV_GROUPS}

FROM python:3.15-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/app/.venv/bin:$PATH" \
    INFRAPULSE_DB_PATH="/app/data/warehouse/infrapulse.duckdb" \
    INFRAPULSE_REQUIRE_API_KEY="1" \
    DAGSTER_HOME="/app/.dagster" \
    HOME="/home/infrapulse"

RUN groupadd --system infrapulse && useradd --system --gid infrapulse --create-home infrapulse

WORKDIR /app

COPY --from=builder --chown=infrapulse:infrapulse /app/.venv /app/.venv
COPY --from=builder --chown=infrapulse:infrapulse /app/src /app/src
COPY --from=builder --chown=infrapulse:infrapulse /app/dbt /app/dbt
COPY --from=builder --chown=infrapulse:infrapulse /app/eval /app/eval
COPY --from=builder --chown=infrapulse:infrapulse /app/contracts /app/contracts
COPY --from=builder --chown=infrapulse:infrapulse /app/alembic /app/alembic
COPY --from=builder --chown=infrapulse:infrapulse /app/alembic.ini /app/alembic.ini

RUN mkdir -p /app/data/raw /app/data/warehouse /app/data/exports /app/.dagster && \
    chown -R infrapulse:infrapulse /app/data /app/.dagster && \
    chmod -R a+rwX /app/data /app/.dagster /app/dbt /home/infrapulse # Compose may run this image as the host user

USER infrapulse

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=3)"

# The migration does nothing without INFRAPULSE_POSTGRES_DSN. If it fails, the API does not start.
CMD ["sh", "-c", "python -m infrapulse.stores.migrate && exec uvicorn infrapulse.api:app --host 0.0.0.0 --port 8000"]
