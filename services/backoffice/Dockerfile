# syntax=docker/dockerfile:1
# Image du back-office simulé. Contexte de build : racine du dépôt (workspace uv).
#   docker build --platform linux/amd64 -f services/backoffice/Dockerfile -t bazar-backoffice .

# --- Étape 1 : dépendances, code et base de données prod -----------------------------------
FROM ghcr.io/astral-sh/uv:python3.12-bookworm-slim AS build

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never

WORKDIR /app

# Dépendances seules : cette couche reste en cache tant que uv.lock ne change pas.
COPY pyproject.toml uv.lock ./
COPY services/backoffice/pyproject.toml services/backoffice/pyproject.toml
RUN uv sync --frozen --no-dev --package backoffice --no-install-workspace

# Code du back-office, installé dans le venv (non éditable : le venv se suffit à lui-même).
COPY services/backoffice/src services/backoffice/src
RUN uv sync --frozen --no-dev --package backoffice --no-editable

# Base SQLite profil prod, générée une fois au build (graine fixe : reproductible).
RUN mkdir -p /app/seed \
 && BACKOFFICE_DATABASE_URL=sqlite:////app/seed/backoffice.db \
    /app/.venv/bin/backoffice-seed --profile prod --reset

# --- Étape 2 : image d'exécution, sans uv ni outils de build ------------------------------
FROM python:3.12-slim-bookworm

# Rattache le package GHCR au dépôt (droits et visibilité hérités du dépôt).
LABEL org.opencontainers.image.source="https://github.com/khaledham10/bazar-ecom" \
      org.opencontainers.image.description="Bazar Atlas : back-office e-commerce simulé"

RUN useradd --create-home --uid 1000 app \
 && mkdir -p /app/data && chown app:app /app/data
WORKDIR /app

COPY --from=build /app/.venv /app/.venv
# Base de référence, en lecture seule (propriétaire root) : jamais modifiée par l'API.
COPY --from=build /app/seed /app/seed

ENV PATH="/app/.venv/bin:$PATH" \
    PYTHONUNBUFFERED=1 \
    BACKOFFICE_DATABASE_URL=sqlite:////app/data/backoffice.db \
    PORT=8080

USER app
EXPOSE 8080

# À chaque démarrage (y compris `docker restart`), on repart de la base de référence.
CMD ["sh", "-c", "rm -f /app/data/backoffice.db* && cp /app/seed/backoffice.db /app/data/ && exec uvicorn backoffice.main:app --host 0.0.0.0 --port ${PORT}"]
