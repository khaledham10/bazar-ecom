# Conception technique

## Contexte

- Dépôt vide hors OpenSpec ; Python 3.12 (`.python-version`), uv installé.
- Exécution locale uniquement. Déploiement GCP, Postgres et authentification : changements ultérieurs.
- Besoin et comportements : voir `proposal.md` et `specs/`.

## Architecture

Projet uv en **workspace** : le back-office est un package dans `services/backoffice/`,
l'agent viendra plus tard dans `services/` à côté.

```mermaid
flowchart LR
    C[Client HTTP<br/>Swagger, curl, futur agent] --> R[Routers FastAPI<br/>api/]
    R --> S[Schémas Pydantic<br/>schemas.py]
    R --> SV[Services métier<br/>services/]
    SV --> M[Modèles SQLAlchemy<br/>models.py]
    M --> DB[(SQLite<br/>backoffice.db)]
    G[Générateur CLI<br/>seed.py + Faker] --> M
    G -. vérité terrain .-> SC[(Table scenarios)]
    SC --- DB
```

Arborescence :

```
services/backoffice/
  src/backoffice/
    main.py          # app FastAPI, montage des routers
    config.py        # réglages (URL de base, profil) via pydantic-settings
    db.py            # engine, session, dépendance get_session
    models.py        # tables SQLAlchemy
    schemas.py       # modèles Pydantic d'entrée/sortie (sans anomalie)
    api/             # orders.py, customers.py, actions.py
    services/        # search.py, actions.py (règles métier)
    seed.py          # générateur + CLI backoffice-seed
  tests/
```

Modèle de données :

```mermaid
erDiagram
    CUSTOMER ||--o{ ORDER : passe
    ORDER ||--|{ ORDER_LINE : contient
    PRODUCT ||--o{ ORDER_LINE : "référencé par"
    ORDER ||--|| INVOICE : facture
    ORDER ||--o{ SHIPMENT : livre
    ORDER ||--o{ PAYMENT : paie
    ORDER ||--o{ REFUND : rembourse
    ORDER ||--o{ CREDIT_NOTE : "avoir sur"
    CUSTOMER ||--o{ CREDIT_NOTE : reçoit
    ORDER ||--o{ ACTION_LOG : historise
    ORDER ||--o| SCENARIO : "anomalie cachée"

    CUSTOMER { int id string first_name string last_name string email string phone string postal_code string search_key }
    PRODUCT { int id string sku string name int price_cents }
    ORDER { int id string number string status datetime placed_at }
    ORDER_LINE { int id int quantity int unit_price_cents }
    INVOICE { int id string number int total_cents }
    SHIPMENT { int id string carrier string status date expected_at date delivered_at }
    PAYMENT { int id string method string status int amount_cents }
    REFUND { int id int amount_cents }
    CREDIT_NOTE { int id int amount_cents }
    ACTION_LOG { int id string type string reason int amount_cents datetime created_at }
    SCENARIO { int id string kind }
```

Exécution d'une action :

```mermaid
sequenceDiagram
    participant A as Client HTTP
    participant R as Router actions
    participant S as Service actions
    participant DB as SQLite
    A->>R: POST /orders/{number}/refunds {amount, reason}
    R->>R: Validation Pydantic (motif, montant > 0)
    R->>S: refund(order, amount, reason)
    S->>DB: charge commande, paiements, remboursements
    alt garde-fou violé
        S-->>R: BusinessRuleError
        R-->>A: 409 + message
    else OK
        S->>DB: REFUND + ACTION_LOG (une transaction)
        R-->>A: 201 + remboursement
    end
```

Routes :

| Méthode | Route | Rôle |
|---|---|---|
| GET | `/orders/{number}` | Vue complète d'une commande |
| GET | `/customers/search?first_name&last_name[&email&phone&postal_code]` | Recherche par identité |
| GET | `/customers/{id}/orders?page&size` | Commandes d'un client, paginées |
| POST | `/orders/{number}/refunds` | Rembourser |
| POST | `/orders/{number}/reshipments` | Renvoyer |
| POST | `/orders/{number}/credit-notes` | Émettre un avoir |
| POST | `/orders/{number}/cancellation` | Annuler |

## Décisions

- **Couches routers → services → modèles** : les routers gèrent HTTP, les services les règles métier
  (testables sans HTTP). Écarté : logique dans les routes, illisible dès quatre actions.
- **Montants en centimes entiers** en base, exposés en euros décimaux (`Decimal`) par Pydantic.
  Écarté : `float` (erreurs d'arrondi) et `Numeric` (approximatif sous SQLite).
- **Anomalie dans une table `scenarios` séparée**, jamais référencée par `schemas.py`, plus un test
  qui vérifie son absence des réponses. Écarté : colonne sur `orders` (fuite trop facile).
- **Clé de recherche normalisée** (`search_key` : minuscules, sans accents) calculée à l'écriture.
  Écarté : fonction `unaccent`, absente de SQLite.
- **Génération Faker `fr_FR` + `random.Random(seed)`** : reproductible et réaliste.
- **`Base.metadata.create_all` + reset par `drop_all`/`create_all`** (fonctionne quel que soit le
  moteur, contrairement à la suppression du fichier). Écarté pour l'instant : Alembic, utile
  seulement avec une base persistante en prod (changement de déploiement).
- **Date de référence fixe** (1er décembre 2026) pour toutes les dates générées : la
  reproductibilité ne dépend pas du jour de génération.
- **Anomalies générées** : `late_delivery`, `lost_parcel`, `defective_product`, `double_charge`,
  `overcharge` (prélèvement supérieur à la facture ; la facture reste égale à la somme des lignes).
- **Erreurs** : 404 ressource inconnue, 422 validation (natif FastAPI), 409 garde-fou métier.
- **Numéro de commande** lisible `BA-<année>-<6 chiffres>`, distinct de l'`id`.
- **Tests** : pytest + `TestClient` FastAPI sur une base SQLite temporaire générée en profil dev.

## Risques

- [Différences SQLite / Postgres découvertes au déploiement] → SQL standard via l'ORM ; test sur Postgres
  ajouté dans le changement de déploiement.
- [Génération prod lente (~20 000 commandes)] → insertions par lots dans une seule transaction.
- [Fuite d'indice d'anomalie (ex. statut « lost » trop explicite)] → l'anomalie se lit dans les faits
  (dates, statuts transporteur, paiements), et un test vérifie qu'aucune réponse ne contient le `kind`.
