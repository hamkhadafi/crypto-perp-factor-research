FROM python:3.12-slim AS build
COPY --from=ghcr.io/astral-sh/uv:0.9.10 /uv /bin/uv
WORKDIR /app
COPY pyproject.toml uv.lock ./
# Only the serving group: the API does not need pandas or the rest of the research stack.
RUN uv sync --locked --only-group serve --no-install-project --compile-bytecode

FROM python:3.12-slim
WORKDIR /app
COPY --from=build /app/.venv .venv
COPY src/perpfactors/__init__.py src/perpfactors/api.py src/perpfactors/
COPY serving/snapshot.json serving/
ENV PATH=/app/.venv/bin:$PATH PYTHONPATH=/app/src PYTHONUNBUFFERED=1 PORT=8000

RUN useradd --uid 1000 api
USER api
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=3s --start-period=5s CMD ["python", "-c", \
    "import os, urllib.request as r; r.urlopen(f'http://127.0.0.1:{os.environ[\"PORT\"]}/health')"]
# exec makes uvicorn the main process, so it receives the stop signal.
CMD ["sh", "-c", "exec uvicorn --factory perpfactors.api:create_app --host 0.0.0.0 --port $PORT"]
