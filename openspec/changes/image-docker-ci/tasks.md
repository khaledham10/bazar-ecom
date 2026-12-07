# Tâches

## 1. Image Docker

- [x] 1.1 Écrire `.dockerignore` à la racine (`.venv`, `.git`, caches, `*.db`, `openspec`, `.agents`, `.claude`, `.idea`) — le contexte envoyé à `docker build` ne contient pas ces dossiers
- [x] 1.2 Écrire `services/backoffice/Dockerfile` multi-étapes (deps en cache, base prod générée au build, utilisateur `app`, `PORT` 8080) — `docker build --platform linux/amd64 -f services/backoffice/Dockerfile .` réussit
- [x] 1.3 Vérifier l'image en local — `docker run` puis `/health` et `/orders/BA-2026-000001` répondent 200, un remboursement est accepté, un redémarrage le fait disparaître ; taille de l'image notée
- [ ] 1.4 Documenter le lancement Docker et le pull GHCR dans `README.md` — les commandes du README fonctionnent telles quelles

## 2. GitHub Actions

- [x] 2.1 Écrire le job `quality` de `.github/workflows/ci.yml` (push sur `main` : `uv sync --all-packages --locked`, ruff check, ruff format --check, pytest) — YAML valide (`actionlint` ou relecture) et commandes identiques à celles qui passent en local
- [x] 2.2 Écrire le job `image` (`needs: quality`, build amd64, smoke test `/health` + `/orders/BA-2026-000001`, push `snapshot-<sha7>` et `latest` sur GHCR via `GITHUB_TOKEN`) — YAML valide, smoke test rejoué en local

## 3. Vérification d'ensemble

- [ ] 3.1 Après le push sur `main` : le workflow est vert et l'image `snapshot-<sha7>` est visible et récupérable avec `docker pull` — vérifié via l'API GitHub et `docker pull`

## Suite du workflow

- Vérifier avec `/openspec-verify-change`, puis archiver avec `/openspec-archive-change`.
