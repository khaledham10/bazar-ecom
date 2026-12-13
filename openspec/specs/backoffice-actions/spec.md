# backoffice-actions Specification

## Purpose

Permettre d'appliquer à une commande les résolutions classiques d'une réclamation (remboursement,
renvoi, avoir, annulation), avec des garde-fous métier et un historique consultable.

## Requirements

### Requirement: Motif obligatoire
Toute action SHALL exiger un motif non vide. Une action sans motif MUST être refusée avec une
erreur de validation.

#### Scenario: Action sans motif
- **WHEN** on demande une action quelconque sur une commande sans motif
- **THEN** l'API refuse l'action avec une erreur de validation et rien n'est modifié

### Requirement: Remboursement
L'API SHALL permettre de rembourser tout ou partie d'une commande. Le cumul des remboursements
d'une commande MUST NOT dépasser le montant payé.

#### Scenario: Remboursement partiel
- **GIVEN** une commande payée 100,00 € sans remboursement
- **WHEN** on rembourse 30,00 € avec un motif
- **THEN** un remboursement de 30,00 € est enregistré

#### Scenario: Dépassement du montant payé
- **GIVEN** une commande payée 100,00 € déjà remboursée de 80,00 €
- **WHEN** on demande un remboursement de 30,00 €
- **THEN** l'API refuse avec une erreur explicite et rien n'est modifié

### Requirement: Renvoi
L'API SHALL permettre de renvoyer une commande déjà expédiée, ce qui crée une nouvelle
livraison sans nouveau paiement. Le renvoi d'une commande non expédiée MUST être refusé.

#### Scenario: Renvoi d'une commande expédiée
- **GIVEN** une commande expédiée
- **WHEN** on demande un renvoi avec un motif
- **THEN** une nouvelle livraison est créée et aucun paiement n'est ajouté

#### Scenario: Renvoi d'une commande non expédiée
- **GIVEN** une commande pas encore expédiée
- **WHEN** on demande un renvoi
- **THEN** l'API refuse avec une erreur explicite

### Requirement: Avoir
L'API SHALL permettre d'émettre un avoir d'un montant strictement positif, rattaché au client
et à la commande concernée.

#### Scenario: Avoir valide
- **WHEN** on émet un avoir de 15,00 € sur une commande avec un motif
- **THEN** un avoir de 15,00 € est rattaché au client et à la commande

#### Scenario: Montant nul ou négatif
- **WHEN** on émet un avoir de 0,00 €
- **THEN** l'API refuse avec une erreur de validation

### Requirement: Annulation
L'API SHALL permettre d'annuler une commande non expédiée ; l'annulation rembourse
intégralement ce qui reste payé. L'annulation d'une commande expédiée ou déjà annulée MUST
être refusée.

#### Scenario: Annulation avant expédition
- **GIVEN** une commande payée 50,00 €, non expédiée
- **WHEN** on l'annule avec un motif
- **THEN** la commande est annulée et un remboursement de 50,00 € est enregistré

#### Scenario: Annulation après expédition
- **GIVEN** une commande expédiée
- **WHEN** on demande son annulation
- **THEN** l'API refuse avec une erreur explicite et rien n'est modifié

### Requirement: Historique des actions
Chaque action acceptée SHALL être enregistrée avec son type, son motif, son montant éventuel
et sa date, et MUST apparaître dans l'historique de la commande. Une action refusée MUST NOT
modifier les données.

#### Scenario: Action historisée
- **WHEN** on effectue un remboursement accepté sur une commande
- **THEN** l'historique de la commande contient ce remboursement avec son motif, son montant et sa date

### Requirement: Commande inconnue
Une action sur un numéro de commande inconnu MUST produire une erreur 404.

#### Scenario: Action sur commande inexistante
- **WHEN** on demande un remboursement sur un numéro de commande qui n'existe pas
- **THEN** l'API renvoie une erreur 404
