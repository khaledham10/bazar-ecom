# Proposal

## Besoin

Le futur agent de réclamation a besoin d'un SI e-commerce à interroger et sur lequel agir.
Il n'existe pas : on simule un back-office avec des données factices réalistes, dont certaines
commandes portent des problèmes, pour que les réclamations aient un fondement vérifiable.

## Ce qui change

- Nouveau back-office exposé en **API REST** (FastAPI), sans interface graphique.
- Données : clients, articles, commandes et lignes, factures, livraisons, paiements.
  Données françaises, montants en euros ; URL et champs en anglais.
- Générateur reproductible (graine fixe), profils **dev** (~50 clients, ~300 commandes) et
  **prod** (~2 000 clients, ~20 000 commandes), remise à zéro en une commande.
- ~10-15 % des commandes portent une **anomalie cachée** (vérité terrain, jamais exposée par l'API).
- Consultation : commande par numéro (vue complète), recherche de client par identité,
  commandes d'un client paginées.
- Actions avec garde-fous et historique : rembourser, renvoyer, émettre un avoir, annuler.

## Hors périmètre

- L'agent de réclamation et son adaptateur MCP.
- Déploiement GCP, PostgreSQL, authentification.
- Création ou modification de clients, articles ou commandes via l'API.
- Interface graphique.

## Capabilities

### New Capabilities
- `backoffice-donnees`: génération des données factices, profils, anomalies cachées, remise à zéro.
- `backoffice-consultation`: accès en lecture aux commandes et clients (numéro, recherche, listes).
- `backoffice-actions`: actions de résolution sur une commande, garde-fous et historique.

### Modified Capabilities

## Impact

- Nouveau code Python 3.12 (projet uv) : service FastAPI, base SQLite via SQLAlchemy.
- Nouvelles dépendances : FastAPI, SQLAlchemy, Pydantic, bibliothèque de données factices.
