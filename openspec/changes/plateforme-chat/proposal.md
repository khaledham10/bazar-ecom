# Proposal

## Besoin

WhatsApp et Meta sont abandonnés. Il faut une plateforme de chat où un client ouvre une
réclamation sur une commande et envoie textes et médias au webhook `chat-webhook`.

## Ce qui change

- Le simulateur WhatsApp devient `services/chat-reclamation`, sans format ni secret Meta.
- Ouverture d'une réclamation par n° de commande vérifié, ou par nom + prénom puis choix de la commande.
- Envoi de texte, image, vidéo, audio, vocal enregistré et document (100 Mo max), signé HMAC, en HTTP/2.
- Statut sous chaque message, « renvoyer », conversations et médias gardés localement.
- Déploiement sur Cloud Run (`chat-reclamation`) ; image `bazar-ecom` reconstruite et redéployée.

## Hors périmètre

- Le webhook (change `reception-chat-reclamation` du dépôt `whatsapp-webhook`).
- Les réponses de l'agent dans le chat ; l'authentification du client.
- La persistance durable du chat sur Cloud Run (données perdues au redémarrage).
- La localisation, le téléphone.

## Capabilities

### New Capabilities
- `plateforme-chat`: chat de réclamation par commande, relié au webhook.

### Modified Capabilities

## Impact

- `services/whatsapp-simulator` renommé et réécrit ; README ; `.gitignore`, `pyproject.toml`.
- Lit `chat-shared-secret` (Secret Manager), appelle `bazar-ecom` et `chat-webhook`.
