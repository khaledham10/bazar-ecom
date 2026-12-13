# Tâches

## 1. Migration

- [x] 1.1 Renommer en `services/chat-reclamation` (`chat_reclamation`), retirer Meta et téléphone — `uv sync`
- [x] 1.2 `config` et `secret` sur `chat-shared-secret` — tests existants adaptés

## 2. Réclamation et envoi

- [x] 2.1 `backoffice_client` : commande, clients, commandes d'un client — tests trouvé, aucun, injoignable
- [x] 2.2 `claim` et `media` : message, types, 100 Mo — test « Fichier trop lourd »
- [x] 2.3 `webhook_client` : multipart signé — test signature vérifiée comme le webhook
- [x] 2.4 `store` et `service` par commande — tests des scénarios de la spec
- [x] 2.5 Routes FastAPI — tests `TestClient`

## 3. Page de chat

- [ ] 3.1 Ouverture en 2 onglets (n° de commande, nom + prénom → choix) — essai manuel
- [ ] 3.2 Fil, statuts, renvoyer, vider, envoi de chaque type, plusieurs fichiers, vocal — essai manuel

## 4. Déploiement et bout en bout

- [x] 4.1 Image `bazar-ecom` reconstruite, poussée dans `bazar`, service redéployé — `/health` répond
- [x] 4.2 `Dockerfile` du chat (hypercorn h2c), image poussée ; Terraform `infra/terraform/` (compte, secret,
  service 1 instance) relu puis appliqué ; image déployée par `gcloud run deploy` — page servie
- [x] 4.3 Un média de chaque type depuis le chat déployé — objets dans `gs://…/<commande>/`
- [x] 4.4 README, ruff et pytest verts

## Suite du workflow

- `sync-architecture`, puis archivage.
