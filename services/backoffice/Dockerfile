# Construit depuis la racine du dépôt : docker build -f services/backoffice/Dockerfile .
# Étape 1 : uv installe les dépendances figées par uv.lock dans un venv.
FROM ghcr.io/astral-sh/uv:python3.12-bookworm-slim AS build
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=0
WORKDIR /app

# Les dépendances d'abord : cette couche reste en cache tant que uv.lock ne change pas.
COPY pyproject.toml uv.lock ./
COPY services/backoffice/pyproject.toml services/backoffice/pyproject.toml
RUN uv sync --frozen --no-dev --package backoffice --no-install-workspace

COPY services/backoffice services/backoffice
RUN uv sync --frozen --no-dev --package backoffice --no-editable

# Étape 2 : image d'exécution, sans uv ni outils de build, utilisateur non root.
FROM python:3.12-slim-bookworm
RUN useradd --create-home --uid 10001 app
WORKDIR /app
COPY --from=build --chown=app /app/.venv /app/.venv
COPY --chown=app services/backoffice/alembic.ini services/backoffice/alembic.ini
COPY --chown=app services/backoffice/migrations services/backoffice/migrations
ENV PATH="/app/.venv/bin:$PATH" PYTHONUNBUFFERED=1
USER app
EXPOSE 8080
CMD ["sh", "-c", "exec uvicorn backoffice.main:app --host 0.0.0.0 --port ${PORT:-8080}"]
