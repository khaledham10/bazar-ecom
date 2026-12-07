# Proposal

## Besoin

Le back-office ne tourne qu'en local avec uv. Il faut une image Docker prête à l'emploi, avec des
données de volume prod, construite et publiée automatiquement après vérification du code, sans
payer de base de données.

## Ce qui change

- `Dockerfile` du back-office, cible `linux/amd64`, avec une base SQLite **profil prod générée au
  build** : l'API répond dès le `docker run`.
- Écritures éphémères : chaque démarrage du conteneur repart de la base de l'image.
- GitHub Action déclenchée à chaque push sur `main` : `ruff check`, `ruff format --check`,
  `pytest`, puis build et publication de l'image **seulement si tout passe**.
- Publication sur GHCR : `ghcr.io/khaledham10/bazar-ecom:snapshot-<sha court 7>` et `:latest`.
  Image privée, comme le dépôt.

## Hors périmètre

- Déploiement GCP (Cloud Run, limitation à une instance) et authentification.
- Persistance des écritures (volume, Postgres).
- Image multi-architecture, déclenchement sur PR ou autres branches.
- Changement de comportement de l'API (pas de génération automatique au démarrage).

## Capabilities

### New Capabilities
<!-- Aucune : outillage uniquement, comportement de l'API inchangé (skip_specs). -->

### Modified Capabilities
<!-- Aucune. -->

## Impact

- Nouveaux fichiers : `services/backoffice/Dockerfile`, `.dockerignore`,
  `.github/workflows/ci.yml`.
- README : lancement via Docker.
- Aucun changement du code Python.
