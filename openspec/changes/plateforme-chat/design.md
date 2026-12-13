# Conception technique

## Contexte

- Code existant du simulateur WhatsApp (testé) : on garde le socle, on retire Meta.
- Back-office `bazar-ecom` (Cloud Run, public) : `GET /orders/{n}`, `/customers/search`,
  `/customers/{id}/orders`.
- Format et signature attendus par le webhook : `design.md` de `reception-chat-reclamation`.
- Monorepo `uv`, Python 3.12, FastAPI. Exécution locale, port `8001`.

## Architecture

```mermaid
flowchart LR
    page[Page de chat] <--> api[FastAPI local]
    api --> db[(SQLite + médias<br/>.data/)]
    api -- commande · clients · commandes --> bo[bazar-ecom]
    sm[(Secret Manager)] -. chat-shared-secret .-> api
    api -- POST multipart signé · HTTP/2 --> wh[chat-webhook]
```

```mermaid
erDiagram
    CONVERSATION ||--o{ MESSAGE : contient
    MESSAGE |o--o| MEDIA : joint
    CONVERSATION { string order_id PK
        string customer_name }
    MESSAGE { string id PK
        string order_id FK
        int sent_at
        json content "message tel qu'envoyé"
        string status_detail }
    MEDIA { string message_id PK
        string mime_type
        string filename }
```

Modules (`src/chat_reclamation/`) : `config`, `secret`, `claim` (message et validation),
`media`, `webhook_client`, `backoffice_client`, `store`, `service`, `main`, `static/`.
Supprimés : `meta_format`, `phone`.

## Décisions

- Conversation = n° de commande : le dossier GCS et la conversation ont la même clé.
- Id de message = UUID : sûr dans les URL. Écarté : `wamid` base64.
- Commande vérifiée par le chat, pas par le webhook : le webhook ne dépend pas du back-office.
- Plafond unique 100 Mo, types par famille (image, vidéo, audio, document) : limite du webhook.
- HTTP/2 partout (client httpx2, serveur hypercorn h2c) : envois de plus de 32 Mo via Cloud Run.
- Secret lu dans Secret Manager au démarrage, `CHAT_SHARED_SECRET` prioritaire ; jamais écrit.
- Données `.data/` du simulateur effacées à la migration : format incompatible.
- Cloud Run, 1 instance max, SQLite dans le conteneur : simple pour une démo. Écarté : Cloud SQL.
- Secret injecté par Cloud Run (`CHAT_SHARED_SECRET`), compte `chat-reclamation-run` lecteur du seul secret.
- Infra du chat en Terraform (`infra/terraform/`, état `gs://…-tfstate/bazar-atlas`) : compte, droit
  sur le secret, service public. Image déployée par `gcloud run deploy`, ignorée par Terraform
  (même modèle que `chat-webhook`). Écarté : `gcloud` seul (non rejouable). `bazar-ecom` hors périmètre.
- 2 Gio de mémoire : les médias gardés dans le conteneur occupent la mémoire de l'instance.

## Risques

- Homonymes : la ville peut ne pas suffire ; le client voit alors leurs commandes à tous.
- Back-office et chat publics : toute personne peut lister les commandes d'un nom (portfolio, accepté).
- Redémarrage d'instance Cloud Run : conversations du chat perdues ; les médias restent dans GCS.
