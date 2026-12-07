# Bazar Atlas

Agent de réclamation e-commerce. Ce dépôt contient pour l'instant le **back-office simulé** :
une API REST (FastAPI) sur des données factices (clients, commandes, factures, livraisons,
paiements), avec des actions de réclamation (remboursement, renvoi, avoir, annulation).

Le développement est piloté par les specs avec [OpenSpec](https://github.com/Fission-AI/OpenSpec) :
voir `openspec/` et `CLAUDE.md`.

## Prérequis

- [uv](https://docs.astral.sh/uv/) (installe Python 3.12 automatiquement si besoin)

## Démarrer

```bash
uv sync --all-packages                          # installe tout le workspace
uv run backoffice-seed --profile dev --reset    # génère ./backoffice.db
uv run uvicorn backoffice.main:app --reload     # API sur http://localhost:8000/docs
```

## Docker

L'image contient l'API et une base **profil prod** (2 000 clients, 20 000 commandes) générée au
build : l'API répond dès le démarrage. **Chaque démarrage repart de cette base** (y compris
`docker restart`) : les actions effectuées ne survivent pas à un redémarrage.

Construire et lancer en local (image `linux/amd64`, émulée sur Mac Apple Silicon) :

```bash
docker build --platform linux/amd64 -f services/backoffice/Dockerfile -t bazar-backoffice .
docker run --rm --platform linux/amd64 -p 8080:8080 bazar-backoffice   # http://localhost:8080/docs
```

Récupérer l'image publiée par la CI (dépôt privé : connexion requise, token avec `read:packages`) :

```bash
echo "$GITHUB_TOKEN" | docker login ghcr.io -u khaledham10 --password-stdin
docker run --rm --platform linux/amd64 -p 8080:8080 ghcr.io/khaledham10/bazar-ecom:latest
# ou une version précise : ghcr.io/khaledham10/bazar-ecom:snapshot-<sha court>
```

## Intégration continue

À chaque push sur `main`, `.github/workflows/ci.yml` lance `ruff check`, `ruff format --check`
et `pytest`, puis, si tout passe, construit l'image, la vérifie (`/health` et une commande) et la
publie sur GHCR avec les tags `snapshot-<sha court>` et `latest`.

## Données factices

| Profil | Clients | Commandes | Usage |
|---|---|---|---|
| `dev` | 50 | 300 | développement, tests |
| `prod` | 2 000 | 20 000 | volume réaliste (~8 s de génération) |

- Génération reproductible : même profil et même graine (`--seed`, 42 par défaut) donnent les
  mêmes données. Dates calculées à partir d'une date de référence fixe (1er décembre 2026).
- `--reset` efface toute la base, actions comprises, avant de régénérer. Sans `--reset`, la
  commande refuse d'écrire dans une base déjà remplie.
- Environ 12 % des commandes portent une **anomalie cachée** (retard, colis perdu, article
  défectueux, double prélèvement, montant prélevé supérieur à la facture). Elle est stockée dans
  la table `scenarios` et n'est jamais exposée par l'API.
- La base se choisit avec `BACKOFFICE_DATABASE_URL` (par défaut `sqlite:///./backoffice.db`).

## Qualité

```bash
uv run pytest
uv run ruff check . && uv run ruff format --check .
```

## Commandes uv utiles

Le dépôt est un **workspace uv** : un seul `uv.lock` et un seul `.venv` à la racine pour tous les
packages de `services/`. Inutile d'activer le venv : `uv run` l'utilise automatiquement.

**Installer / synchroniser**

```bash
uv sync --all-packages             # installe tout le workspace (après un git pull)
uv sync --all-packages --locked    # idem, échoue si uv.lock n'est plus à jour (CI)
```

> `uv sync` sans `--all-packages` n'installe que la racine et désinstalle les dépendances du
> back-office.

**Lancer**

```bash
uv run backoffice-seed --profile dev --reset            # (re)génère la base
uv run uvicorn backoffice.main:app --reload             # API : http://localhost:8000/docs
uv run pytest services/backoffice/tests/test_actions.py -k remboursement   # tests ciblés
uv run python                                           # shell Python du projet
```

**Qualité de code**

```bash
uv run ruff check . --fix    # lint + corrections automatiques
uv run ruff format .         # formatage
```

**Dépendances**

```bash
uv add <lib> --package backoffice     # dépendance du back-office
uv add --dev <lib>                    # outil de dev (racine)
uv remove <lib> --package backoffice
uv tree                               # arbre des dépendances
uv lock --upgrade-package <lib>       # met à jour une lib dans uv.lock
uv lock --upgrade                     # met tout à jour (dans les limites des pyproject.toml)
```

**Outils ponctuels et dépannage**

```bash
uvx datasette backoffice.db                  # explorer la base dans le navigateur
uv pip list                                  # paquets installés dans .venv
rm -rf .venv && uv sync --all-packages       # repartir d'un venv propre
uv cache clean                               # vider le cache global (~/.cache/uv)
uv self update                               # mettre uv à jour
```
