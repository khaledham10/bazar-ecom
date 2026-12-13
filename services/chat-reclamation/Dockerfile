# syntax=docker/dockerfile:1
# Image du chat de réclamation. Contexte de build : racine du dépôt (workspace uv).
#   docker build --platform linux/amd64 -f services/chat-reclamation/Dockerfile -t chat-reclamation .

# --- Étape 1 : dépendances et code ------------------------------------------------------
FROM ghcr.io/astral-sh/uv:python3.12-bookworm-slim AS build

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never

WORKDIR /app

COPY pyproject.toml uv.lock ./
COPY services/chat-reclamation/pyproject.toml services/chat-reclamation/pyproject.toml
RUN uv sync --frozen --no-dev --package chat-reclamation --no-install-workspace

COPY services/chat-reclamation/src services/chat-reclamation/src
RUN uv sync --frozen --no-dev --package chat-reclamation --no-editable

# --- Étape 2 : image d'exécution, sans uv ni outils de build ------------------------------
FROM python:3.12-slim-bookworm

RUN useradd --create-home --uid 1000 app \
 && mkdir -p /app/data && chown app:app /app/data
WORKDIR /app

COPY --from=build /app/.venv /app/.venv

# Le secret partagé arrive par CHAT_SHARED_SECRET (Secret Manager, injecté par Cloud Run).
# Données (SQLite et médias) dans le conteneur : perdues au redémarrage d'une instance.
ENV PATH="/app/.venv/bin:$PATH" \
    PYTHONUNBUFFERED=1 \
    CHAT_DATA_DIR=/app/data \
    PORT=8080

USER app
EXPOSE 8080

# HTTP/2 non chiffré (h2c) : Cloud Run transmet alors des envois de plus de 32 Mo.
CMD ["sh", "-c", "exec hypercorn --bind 0.0.0.0:${PORT} --access-logfile - chat_reclamation.main:app"]
