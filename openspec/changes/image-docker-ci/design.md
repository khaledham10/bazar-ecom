# Conception technique

## Contexte

- Workspace uv : `pyproject.toml` + `uv.lock` à la racine, package `services/backoffice`.
- Base SQLite choisie par `BACKOFFICE_DATABASE_URL` ; générateur `backoffice-seed --profile prod`
  (~8 s, graine 42, reproductible).
- Dépôt privé `khaledham10/bazar-ecom`, branche unique `main`. Besoin : voir `proposal.md`.

## Architecture

Pipeline GitHub Actions (`.github/workflows/ci.yml`) :

```mermaid
flowchart LR
    P[push sur main] --> Q[job quality<br/>uv sync --locked<br/>ruff check + format --check<br/>pytest]
    Q -- succès --> B[job image<br/>build linux/amd64]
    B --> S[smoke test<br/>docker run + curl]
    S -- succès --> G[(GHCR<br/>snapshot-sha7 + latest)]
    Q -- échec --> X[arrêt, rien publié]
    S -- échec --> X
```

Image multi-étapes (`services/backoffice/Dockerfile`, contexte de build = racine du dépôt) :

```mermaid
flowchart TB
    subgraph build["Étape build : ghcr.io/astral-sh/uv:python3.12-bookworm-slim"]
        D1[pyproject.toml + uv.lock] --> D2[uv sync --frozen --no-dev<br/>dépendances seules, couche en cache]
        D2 --> D3[code src/ + uv sync --no-editable]
        D3 --> D4[backoffice-seed --profile prod --reset<br/>→ /app/data/backoffice.db]
    end
    subgraph run["Étape finale : python:3.12-slim-bookworm"]
        R1[/app/.venv] --> R3[uvicorn backoffice.main:app<br/>0.0.0.0:$PORT, utilisateur app]
        R2[/app/seed/backoffice.db<br/>référence, lecture seule] -- copie à chaque démarrage --> R4[/app/data/backoffice.db]
        R4 --> R3
    end
    D3 -. copie .-> R1
    D4 -. copie .-> R2
```

## Décisions

- **Base générée au build, dans l'image** : disponible dès le `docker run`, gratuite.
  Écarté : volume ou Postgres (coût, hors périmètre).
- **Base propre à chaque démarrage** : la base de référence est rangée en lecture seule dans
  `/app/seed/`, et la commande de lancement la recopie dans `/app/data/` juste avant de démarrer
  l'API. Sans cela, `docker restart` conserverait les actions (la couche d'écriture d'un conteneur
  survit à son redémarrage), contrairement à un nouveau conteneur.
- **Deux étapes** : uv et les outils de build restent dans l'étape `build` ; l'image finale ne
  contient que Python, le venv et la base. Écarté : image unique (plus lourde, uv inutile au run).
- **Même base Python dans les deux étapes** (l'image uv `python3.12-bookworm-slim` dérive de
  `python:3.12-slim-bookworm`) : le venv copié pointe vers le même interpréteur. `UV_PYTHON_DOWNLOADS=never`
  l'impose.
- **Dépendances avant le code** (`--no-install-workspace` puis sync complet) : la couche des
  dépendances reste en cache tant que `uv.lock` ne change pas.
- **Utilisateur non-root `app`**, propriétaire de `/app/data` (SQLite doit pouvoir écrire le
  fichier et son journal dans le dossier).
- **Port lu dans `PORT`** (8080 par défaut) : convention Cloud Run, sans changement futur.
- **Deux jobs** `quality` puis `image` (`needs: quality`) : rien n'est construit si le lint ou les
  tests échouent. Écarté : tests dans le Dockerfile (allonge chaque build local).
- **Smoke test avant publication** : l'image est chargée localement dans le runner, lancée, puis
  `/health` et `/orders/BA-2026-000001` doivent répondre 200 ; sinon rien n'est poussé.
- **Tag `snapshot-${GITHUB_SHA::7}` + `latest`**, authentification GHCR par le `GITHUB_TOKEN` du
  workflow (`permissions: packages: write`), aucun secret à créer.
- **Cache de build GitHub Actions** (`cache-from/to: type=gha`) pour accélérer les builds suivants.

## Risques

- [Plusieurs instances plus tard → bases divergentes] → limiter à une instance dans le changement
  de déploiement.
- [Image lourde à cause de la base prod] → taille mesurée en tâche 1.3 ; acceptable sous ~100 Mo.
- [Sur Mac arm64, image amd64 émulée] → fonctionne, plus lent ; suffisant pour des démos.
