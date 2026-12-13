# Tâches

## 1. Migration

- [x] 1.1 Renommer en `services/chat-reclamation` (`chat_reclamation`), retirer Meta et téléphone — `uv sync`
- [x] 1.2 `config` et `secret` sur `chat-shared-secret` — tests existants adaptés

## 2. Réclamation et envoi

- [x] 2.1 `backoffice_client` : commande, clients, commandes d'un client — tests trouvé, aucun, injoignable
- [x] 2.2 `claim`, `media`, `webhook_client` : 100 Mo, multipart signé — tests trop lourd, signature
- [x] 2.3 `store`, `service`, routes FastAPI par commande — tests des scénarios, `TestClient`

## 3. Page de chat

- [ ] 3.1 2 onglets, fil, statuts, renvoyer, vider, chaque type, plusieurs fichiers, vocal — essai manuel (déployé)

## 4. Déploiement et bout en bout

- [x] 4.1 Image `bazar-ecom` reconstruite, poussée dans `bazar`, service redéployé — `/health` répond
- [x] 4.2 `Dockerfile` du chat (hypercorn h2c), image poussée ; Terraform `infra/terraform/` (compte, secret,
  service 1 instance) relu puis appliqué ; image déployée par `gcloud run deploy` — page servie
- [x] 4.3 Un média de chaque type depuis le chat déployé — objets dans `gs://…/<commande>/`
- [x] 4.4 README, ruff et pytest verts

## 5. Stockage durable

- [x] 5.1 `store` sur Firestore (réclamations, messages, `expire_at` 1 an) — tests doublure mémoire, ruff
- [x] 5.2 Médias sans copie : `gcs_uri` du webhook, lecture GCS ; média refusé à rejoindre — tests service, API
- [x] 5.3 Terraform : Firestore `europe-west1`, TTL, droits Firestore et lecture bucket, 3 instances — plan relu
- [x] 5.4 Politique de confidentialité (messages 1 an) poussée, puis apply et image déployée
- [x] 5.5 Instance redémarrée de force — fil et médias toujours affichés

## Suite du workflow

- `sync-architecture`, puis archivage.
