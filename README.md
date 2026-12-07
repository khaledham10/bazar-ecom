# Bazar Atlas — agent de réclamations multicanal

Projet portfolio d'AI Engineer : un e-commerce fictif dont les clients se plaignent par chat web, e-mail et WhatsApp, en français, darija et arabe littéraire. Plan complet : `../plan-projet.md`.

## Structure

```text
bazar-atlas/
├── pyproject.toml            # workspace uv, ruff, pytest
├── uv.lock
├── cloudbuild.yaml           # push sur main : tests → image → migration → déploiement
├── cloudbuild-pr.yaml        # pull request : lint et tests
├── services/
│   └── backoffice/           # FastAPI, SQLAlchemy, Alembic
├── infra/terraform/          # tout l'environnement Google Cloud
└── docs/adr/                 # décisions d'architecture
```

## Back-office

Clients, produits, commandes, colis (avec un transporteur simulé), factures, paiements, remboursements. Montants en centimes.

Chaque commande porte un **scénario** caché (retard, colis perdu, livré à une mauvaise adresse, produit défectueux, double prélèvement…). C'est la vérité terrain du simulateur et du jeu d'or ; l'API ne l'expose jamais, et un test le vérifie.

Règles appliquées en code, que l'agent ne peut pas contourner :

- un remboursement ne dépasse jamais ce qui reste remboursable sur la commande ;
- au-delà de 150 € (`BACKOFFICE_PLAFOND_REMBOURSEMENT_AUTO_CENTIMES`), il faut un `valide_par` (un conseiller) ;
- la même `cle_idempotence` rejouée ne rembourse qu'une fois.

### En local

```bash
uv sync
cd services/backoffice
uv run backoffice-seed --reset                 # SQLite ./backoffice.db, données reproductibles
uv run uvicorn backoffice.main:app --reload    # http://localhost:8000/docs
uv run pytest
```

Avec Postgres : `BACKOFFICE_DATABASE_URL=postgresql+psycopg://user:mdp@localhost/backoffice`, puis `uv run alembic upgrade head && uv run backoffice-seed`.

## Déployer sur Google Cloud

Une seule fois :

```bash
gcloud auth login --update-adc
gcloud config set project MON_PROJET
gcloud storage buckets create gs://MON_PROJET-tfstate --location=europe-west1 --uniform-bucket-level-access
gcloud storage buckets update gs://MON_PROJET-tfstate --versioning

cd infra/terraform
cp terraform.tfvars.example terraform.tfvars   # à remplir
terraform init -backend-config="bucket=MON_PROJET-tfstate"
terraform apply
```

Puis connecter le dépôt GitHub à Cloud Build (console : Cloud Build > Dépôts), renseigner `github_owner` et refaire `terraform apply` pour créer les déclencheurs. Chaque push sur `main` déploie.

Consulter le back-office déployé (il n'est pas public) :

```bash
gcloud run services proxy backoffice --region europe-west1   # http://localhost:8080/docs
```

## Avancement du jalon 1

- [x] Dépôt uv, ruff, pytest, modèle d'ADR, ADR-0001
- [x] Back-office FastAPI, données de départ, migrations Alembic, 16 tests
- [x] Dockerfile, CI Cloud Build, Terraform (Cloud Run, Cloud SQL, Secret Manager, Artifact Registry, alerte de budget)
- [ ] Demande de quota GPU (L4, europe-west1)
- [ ] Simulateur de clients v1
- [ ] Jeu d'or de 100 réclamations annotées
- [ ] Mesure de départ de Gemini sur la darija
