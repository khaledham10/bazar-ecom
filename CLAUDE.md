# Bazar Atlas

Développement d'un **agent de réclamation e-commerce**.

Pour cela, le projet **simule un back-office** e-commerce : clients, commandes, articles, etc.

Tout le reste (périmètre détaillé, stack, architecture, déploiement) sera défini au fil des
changements OpenSpec. Ne rien supposer qui n'ait pas été décidé dans un changement validé.

## Façon de travailler : OpenSpec

Le développement est piloté par les specs ([OpenSpec](https://github.com/Fission-AI/OpenSpec)).

- `openspec/specs/` : comportement actuel du système (source de vérité).
- `openspec/changes/<nom>/` : un changement en cours (proposal, design, tasks, deltas de specs).
- `openspec/changes/archive/` : changements terminés.
- `openspec/schemas/bazar/` : schéma custom (besoin → specs → conception technique avec
  Mermaid → tâches), concis. Activé dans `openspec/config.yaml`.

Cycle d'un changement :

1. L'utilisateur décrit ce qu'il faut faire.
   - **Explore** (`/openspec-explore`, optionnel) : **toujours** utiliser le skill `grilling`
     pour challenger l'utilisateur (rounds de questions numérotées, avec recommandation),
     jusqu'à ce qu'il confirme la compréhension partagée.
2. **Propose** (`/openspec-propose`) : si le besoin n'a pas déjà été challengé en explore
   dans la conversation, le challenger avec `grilling` d'abord ; puis rédiger le changement
   et le faire relire.
3. **Apply** (`/openspec-apply-change`) : implémenter seulement après validation, en suivant
   `tasks.md`. Quand toutes les tâches sont faites, lancer le skill `sync-architecture` pour
   mettre à jour le schéma global (`../architecture/README.md`).
4. **Archive** (`/openspec-archive-change`) : fusionner les deltas dans `openspec/specs/`.

## Règles pour l'agent de code

- L'utilisateur dit ce qu'il faut faire, l'agent le fait. Pas d'initiative hors périmètre.
- Aucun code hors d'un changement OpenSpec validé.
- Artefacts OpenSpec et documentation rédigés **en français**. Les titres structurels OpenSpec et
  les mots-clés SHALL/MUST restent en anglais.
- Ne pas committer ni pousser sans demande explicite.
- Qualité du code : appliquer les skills `clean-code` et `solid` à toute conception, implémentation
  et revue de code.
