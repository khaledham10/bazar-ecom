# backoffice-consultation Specification

## Purpose

Permettre de retrouver une commande, par son numéro ou à partir de l'identité du client, et
d'en obtenir tout le contexte nécessaire au traitement d'une réclamation.

## Requirements

### Requirement: Commande par numéro
L'API SHALL renvoyer une commande à partir de son numéro, sans autre vérification.
Un numéro inconnu MUST produire une erreur 404 explicite.

#### Scenario: Numéro existant
- **WHEN** on demande la commande d'un numéro existant
- **THEN** l'API renvoie cette commande avec le statut 200

#### Scenario: Numéro inconnu
- **WHEN** on demande la commande d'un numéro qui n'existe pas
- **THEN** l'API renvoie une erreur 404 avec un message explicite

### Requirement: Vue complète de la commande
La vue d'une commande SHALL inclure son client, ses lignes avec les articles, sa facture, ses
livraisons, ses paiements, ses remboursements, ses avoirs et l'historique de ses actions.

#### Scenario: Contexte en un appel
- **WHEN** on demande une commande par son numéro
- **THEN** la réponse contient client, lignes, facture, livraisons, paiements, remboursements, avoirs et historique

### Requirement: Recherche de client par identité
L'API SHALL rechercher des clients par nom et prénom, avec en option l'e-mail, le téléphone ou
le code postal pour départager. La recherche MUST ignorer la casse et les accents.

#### Scenario: Recherche insensible aux accents
- **GIVEN** une cliente nommée « Hélène Dupré »
- **WHEN** on recherche le prénom « helene » et le nom « dupre »
- **THEN** elle figure dans les résultats

#### Scenario: Départager des homonymes
- **GIVEN** deux clients portant les mêmes nom et prénom avec des codes postaux différents
- **WHEN** on recherche ces nom et prénom avec le code postal de l'un d'eux
- **THEN** seul ce client est renvoyé

#### Scenario: Aucun résultat
- **WHEN** on recherche une identité qui ne correspond à aucun client
- **THEN** l'API renvoie une liste vide avec le statut 200

### Requirement: Commandes d'un client
L'API SHALL lister les commandes d'un client, des plus récentes aux plus anciennes, avec
pagination. Un client inconnu MUST produire une erreur 404.

#### Scenario: Liste paginée
- **GIVEN** un client ayant plus de commandes que la taille de page
- **WHEN** on demande ses commandes page par page
- **THEN** chaque page respecte la taille demandée, l'ordre est du plus récent au plus ancien et le total est indiqué

#### Scenario: Client inconnu
- **WHEN** on demande les commandes d'un client qui n'existe pas
- **THEN** l'API renvoie une erreur 404

### Requirement: Conventions de l'API
Les URL et les noms de champs de l'API SHALL être en anglais. Les montants MUST être exprimés
en euros. L'API est accessible sans authentification.

#### Scenario: Champs en anglais
- **WHEN** on consulte une commande
- **THEN** les champs de la réponse sont nommés en anglais (par exemple `customer`, `invoice`)
