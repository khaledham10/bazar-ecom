# Conception technique

## Contexte

- Code existant du simulateur WhatsApp (testé) : on garde le socle, on retire Meta.
- Back-office `bazar-ecom` (Cloud Run, public) : `GET /orders/{n}`, `/customers/search`,
  `/customers/{id}/orders`.
- Format et signature attendus par le webhook : `design.md` de `reception-chat-reclamation`.
- Monorepo `uv`, Python 3.12, FastAPI. Cloud Run : une instance peut s'arrêter à tout moment.
- Le webhook renvoie le lien `gs://` du média accepté (change `reponse-lien-media`).

## Architecture

```mermaid
flowchart LR
    page[Page de chat] <--> api[FastAPI · Cloud Run]
    api --> db[(Firestore<br/>réclamations · messages)]
    gcs[(GCS chat-media)] -. lecture des médias .-> api
    api -- commande · clients · commandes --> bo[bazar-ecom]
    sm[(Secret Manager)] -. chat-shared-secret .-> api
    api -- POST multipart signé · HTTP/2 --> wh[chat-webhook]
```

```mermaid
erDiagram
    CLAIM ||--o{ MESSAGE : "claims/{commande}/messages"
    CLAIM { string order_id PK
        string customer_name
        timestamp created_at }
    MESSAGE { string id PK
        int sent_at
        map content "message tel qu'envoyé"
        bool is_accepted
        string status_detail
        string filename
        string mime_type
        string gcs_uri "null si texte ou refusé"
        timestamp expire_at "TTL 1 an" }
```

Modules (`src/chat_reclamation/`) : `config`, `secret`, `claim` (message et validation),
`media`, `webhook_client`, `backoffice_client`, `store`, `service`, `main`, `static/`.
Supprimés : `meta_format`, `phone`.

## Décisions

- Conversation = n° de commande, message = UUID : même clé que le dossier GCS, sûr dans les URL.
- Commande vérifiée par le chat, pas par le webhook : le webhook ne dépend pas du back-office.
- 100 Mo, HTTP/2 partout (httpx2, hypercorn h2c) : envois de plus de 32 Mo via Cloud Run.
- Secret injecté par Cloud Run, compte `chat-reclamation-run` lecteur du seul secret ; jamais écrit.
- Firestore natif `europe-west1`, TTL sur `expire_at` ; 3 instances, 1 Gio : serverless, gratuit.
  Écarté : Cloud SQL (payant), Litestream (1 instance), GCS (ni requête ni mise à jour).
- Médias affichés depuis `gcs_uri`, lecture seule du bucket du webhook ; un média refusé est joint
  de nouveau. Écarté : copie dans un bucket du chat (doublons).
- Terraform `infra/terraform/` (état `…-tfstate/bazar-atlas`), image par `gcloud run deploy` ;
  tests sur doublure mémoire du `store`. Écarté : `gcloud` seul (non rejouable).

## Risques

- Homonymes : la ville peut ne pas suffire ; le client voit alors leurs commandes à tous.
- Back-office et chat publics : toute personne peut lister les commandes d'un nom (portfolio, accepté).
- « Vider » n'efface pas les médias de GCS : le chat n'a pas le droit de suppression (1 an).
