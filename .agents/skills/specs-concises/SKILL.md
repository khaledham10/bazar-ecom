---
name: specs-concises
description: Règles de concision pour les artefacts OpenSpec (proposal, specs, design, tasks) de ce projet. Utiliser à chaque rédaction ou mise à jour d'un artefact OpenSpec (propose, continue, ff, update), et quand l'utilisateur trouve un change trop long, trop verbeux ou « trop de choses à lire ».
---

Le lecteur doit comprendre un change en **2 minutes**. Chaque ligne doit apprendre quelque chose
qui n'est écrit nulle part ailleurs. En cas de doute : couper.

## Règles communes

- Phrases courtes, sans parenthèses explicatives ni « afin de », « il convient de », « notamment ».
- **Ne jamais répéter** : une information vit dans un seul artefact, les autres y renvoient.
  - proposal = **quoi et pourquoi** ; specs = **comportement observable** ; design = **comment** ;
    tasks = **ordre de travail**.
- Tableaux et listes plutôt que paragraphes.
- Pas d'exemples si le sens est clair sans eux ; un seul exemple sinon.
- Les hypothèses et détails mineurs : une ligne dans le design, jamais dans les specs.

## Proposal — 20 lignes max

- **Besoin** : 2 phrases.
- **Ce qui change** : 3 à 6 puces, une ligne chacune.
- **Hors périmètre** : puces d'une ligne, seulement ce qu'on pourrait croire inclus.
- **Impact** : une ligne par élément touché, sans justification.

## Specs

- **Exigence** : 1 à 2 phrases, 300 caractères max. Un comportement, pas une liste de règles.
- **Scénarios** : 1 à 3 par exigence. Le cas nominal, puis seulement les cas limites qui
  changent le comportement. Pas de scénario qui reformule l'exigence.
- WHEN et THEN : une ligne chacun. `AND` seulement si indispensable.
- Regrouper deux exigences qui se testent ensemble ; viser **6 exigences max** par capability.
- Rien sur l'implémentation (noms de modules, librairies, formats internes).

## Design — 1 page

- **Contexte** : 3 à 5 puces, uniquement les contraintes qui orientent la conception.
- **Diagrammes** : 1 ou 2 au total. `erDiagram` seulement si le modèle de données est nouveau
  ou change. Pas de diagramme qui redit un tableau.
- **Décisions** : une ligne par décision → « choix : raison. Écarté : alternative ». 6 max.
- **Risques** : 3 max, une ligne chacun. Questions ouvertes : seulement les vraies.

## Tasks

- Une ligne par tâche, 120 caractères max, vérification comprise (`— test X`, `— essai manuel`).
- 3 à 5 groupes, 15 tâches max. Pas de sous-tâches.

## Avant de rendre la main

1. Chaque artefact respecte sa limite de longueur.
2. Aucune information n'apparaît dans deux artefacts.
3. Chaque phrase retirée ne ferait-elle rien perdre ? Alors la retirer.
4. `openspec validate <change>` passe toujours.
