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

## Services déployés (Cloud Run, europe-west1)

| Service | URL | Swagger |
|---|---|---|
| Back-office `bazar-ecom` | https://bazar-ecom-418465047217.europe-west1.run.app | [`/docs`](https://bazar-ecom-418465047217.europe-west1.run.app/docs) |
| Chat `chat-reclamation` | https://chat-reclamation-418465047217.europe-west1.run.app | [`/docs`](https://chat-reclamation-418465047217.europe-west1.run.app/docs) |

Le back-office garde sa base SQLite dans le conteneur : on la consulte par l'API (Swagger), et
elle repart de la base de démo à chaque démarrage. Le chat stocke ses réclamations dans
**Firestore** (console GCP → Firestore → `claims`), conservées 1 an.

```bash
U=https://chat-reclamation-418465047217.europe-west1.run.app
curl -sS $U/api/claims                                  # réclamations
curl -sS $U/api/claims/BA-2026-018977/messages          # messages d'une réclamation
```

Explorer la base du back-office en local : `uvx datasette backoffice.db`.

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

## Chat de réclamation

Page de chat où un client ouvre une réclamation sur une commande, puis envoie textes, photos,
vidéos, vocaux (micro du navigateur) et documents, jusqu'à 100 Mo par fichier. Chaque message part, signé, vers le
webhook `chat-webhook` (service Cloud Run, en HTTP/2). Celui-ci range les médias dans Cloud Storage sous le n° de
commande, puis publie le message dans Pub/Sub.

Il y a deux façons d'ouvrir une réclamation :
- avec un n° de commande, vérifié dans le back-office ;
- avec nom + prénom : on choisit le client, puis une de ses commandes.

```bash
uv run --all-packages uvicorn chat_reclamation.main:app --port 8001   # http://localhost:8001
```

- **Prérequis** : `gcloud auth application-default login`. Le secret `chat-shared-secret` est lu
  dans Secret Manager au démarrage ; en local aussi, le chat utilise la vraie base Firestore.
- **Réglages** (variables `CHAT_*`) : `WEBHOOK_URL`, `BACKOFFICE_URL` (Cloud Run par défaut),
  `GCP_PROJECT`, `SHARED_SECRET` (prioritaire).
- **Stockage** : réclamations et messages dans Firestore (`claims/{commande}/messages/{id}`),
  supprimés après 1 an. Aucune copie des fichiers : un média accepté s'affiche depuis son lien
  `gs://` (bucket du webhook) ; un média refusé doit être joint de nouveau.
- **Image** : `docker build --platform linux/amd64 -f services/chat-reclamation/Dockerfile -t chat-reclamation .`

### Déploiement sur Cloud Run

Page publique : https://chat-reclamation-418465047217.europe-west1.run.app

L'infrastructure est décrite dans `infra/terraform/` (état `gs://metal-calculus-508111-p8-tfstate/bazar-atlas`) :
base Firestore `(default)` (`europe-west1`, TTL sur `expire_at`), compte `chat-reclamation-run`
(lecteur du secret `chat-shared-secret` et du bucket des médias, utilisateur Firestore), service
`chat-reclamation` (port `h2c`, 3 instances, 1 Gio, 300 s) public. Le secret appartient au Terraform du dépôt
`whatsapp-webhook` : il est seulement lu ici.

```bash
cd infra/terraform
terraform init
terraform plan -out=tfplan    # relire
terraform apply tfplan
```

Terraform crée le service avec une image de démarrage et ignore ensuite l'image. Une nouvelle
version se déploie hors Terraform, depuis la racine du dépôt :

```bash
P=metal-calculus-508111-p8
R=europe-west1-docker.pkg.dev/$P/bazar
TAG=$(date +%Y%m%d-%H%M%S)
docker build --platform linux/amd64 -f services/chat-reclamation/Dockerfile -t $R/chat-reclamation:$TAG .
docker push $R/chat-reclamation:$TAG
gcloud run deploy chat-reclamation --image=$R/chat-reclamation:$TAG --region=europe-west1 --project=$P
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
