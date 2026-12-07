# ADR-0001 — Monorepo uv, Python 3.12, région europe-west1

- **Date** : 2026-12-07
- **Statut** : accepté
- **Jalon** : 1

## Contexte

Le projet contient des agents, des services classiques (back-office, webhooks, chat, console), du ML et de l'infra. Tout est en Python.

## Options

| Option | Pour | Contre |
|---|---|---|
| Un dépôt par service | isolation totale | versions et outils dupliqués, changements transverses pénibles |
| **Monorepo, workspace uv** | un seul lockfile, une seule CI, changements atomiques | il faut une image Docker par service |

Région : **europe-west1** plutôt qu'europe-west9 (Paris), parce qu'elle propose Cloud Run GPU, Agent Runtime et les modèles Gemini dont le projet a besoin.

## Décision

Monorepo géré par un workspace uv ; un dossier par service sous `services/`, chacun avec son `pyproject.toml` et son Dockerfile. Python 3.12. Région europe-west1.

## Conséquences

- Les montants sont toujours stockés en **centimes (entiers)**, jamais en flottants.
- À revoir si un service doit vivre ailleurs (autre équipe, autre cadence).
