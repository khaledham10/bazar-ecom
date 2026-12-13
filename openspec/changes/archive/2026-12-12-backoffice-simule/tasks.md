# Tâches

## 1. Socle du projet

- [x] 1.1 Créer le workspace uv (racine + `services/backoffice`, deps FastAPI, SQLAlchemy, pydantic-settings, Faker ; dev : pytest, httpx, ruff) — `uv sync --all-packages` réussit
- [x] 1.2 Créer `config.py`, `db.py` et `main.py` avec une route `/health` — `uv run uvicorn backoffice.main:app` répond 200 sur `/health` et `/docs` s'affiche
- [x] 1.3 Configurer ruff et pytest, ajouter un test `/health` — `uv run ruff check .` et `uv run pytest` passent

## 2. Modèle de données

- [x] 2.1 Écrire les modèles SQLAlchemy de l'`erDiagram` (montants en centimes, `search_key`, table `scenarios`) — test : création des tables sur une base vide
- [x] 2.2 Écrire la normalisation de `search_key` (minuscules, sans accents) — test unitaire « Hélène Dupré » → « helene dupre »

## 3. Générateur de données

- [x] 3.1 Générer clients, articles, commandes, lignes, factures, livraisons, paiements avec Faker `fr_FR` et une graine — test : facture = somme des lignes pour toutes les commandes
- [x] 3.2 Ajouter les profils `dev` et `prod` — test : volumes dev ; génération prod vérifiée manuellement (durée et volumes)
- [x] 3.3 Injecter 10-15 % d'anomalies cohérentes avec les faits et les enregistrer dans `scenarios` — tests : proportion, et double prélèvement = deux paiements réussis identiques
- [x] 3.4 Exposer la CLI `backoffice-seed --profile dev|prod --reset` — test : deux générations identiques ; reset efface les actions
- [x] 3.5 Documenter installation, génération et lancement dans `README.md` — les commandes du README fonctionnent telles quelles

## 4. Consultation

- [x] 4.1 Écrire les schémas Pydantic de sortie (champs anglais, euros, sans anomalie) et `GET /orders/{number}` — tests : vue complète, 404 sur numéro inconnu
- [x] 4.2 Écrire `GET /customers/search` — tests : insensible aux accents, départage par code postal, liste vide
- [x] 4.3 Écrire `GET /customers/{id}/orders` paginé — tests : taille de page, ordre décroissant, total, 404 client inconnu
- [x] 4.4 Test transversal : aucune réponse de l'API ne contient le `kind` d'une anomalie

## 5. Actions

- [x] 5.1 Écrire le service d'actions (transaction unique, `ACTION_LOG`, erreur métier → 409) et la validation du motif — test : action sans motif → 422, rien modifié
- [x] 5.2 Remboursement `POST /orders/{number}/refunds` — tests : partiel accepté, dépassement refusé (409)
- [x] 5.3 Renvoi `POST /orders/{number}/reshipments` — tests : nouvelle livraison sans paiement, refus si non expédiée
- [x] 5.4 Avoir `POST /orders/{number}/credit-notes` — tests : avoir rattaché, montant nul refusé (422)
- [x] 5.5 Annulation `POST /orders/{number}/cancellation` — tests : remboursement intégral, refus si expédiée ou déjà annulée
- [x] 5.6 Historique visible dans `GET /orders/{number}` et 404 sur commande inconnue — tests correspondants

## 6. Vérification d'ensemble

- [x] 6.1 Parcours complet en profil dev : reset, recherche client, consultation, remboursement, historique — `uv run pytest` et `uv run ruff check .` passent

## Suite du workflow

- Vérifier avec `/openspec-verify-change`, puis archiver avec `/openspec-archive-change`.
