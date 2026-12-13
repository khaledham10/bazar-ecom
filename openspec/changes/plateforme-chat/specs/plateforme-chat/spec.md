# Spec Delta

## Purpose

Permettre à un client d'ouvrir une réclamation sur une de ses commandes et d'envoyer au webhook
ses messages et médias.

## ADDED Requirements

### Requirement: Réclamation par n° de commande
Une réclamation SHALL être ouverte sur une commande existante dans le back-office ; un numéro
inconnu MUST être refusé. Rouvrir une commande reprend sa conversation.

#### Scenario: Commande connue
- **WHEN** le client saisit `BA-2026-000301`, présent dans le back-office
- **THEN** la conversation de cette commande s'ouvre

#### Scenario: Commande inconnue
- **WHEN** le client saisit un numéro absent du back-office
- **THEN** un message d'erreur s'affiche et aucune conversation n'est créée

### Requirement: Réclamation sans n° de commande
Sans numéro, le client SHALL saisir nom et prénom ; le chat liste les clients trouvés (avec leur
ville) puis leurs commandes, et le client en choisit une.

#### Scenario: Choix de la commande
- **WHEN** le client saisit son nom et prénom puis choisit une de ses commandes
- **THEN** la conversation de cette commande s'ouvre

#### Scenario: Aucun client
- **WHEN** aucun client ne correspond
- **THEN** le chat invite à vérifier l'orthographe et n'ouvre rien

#### Scenario: Back-office injoignable
- **WHEN** le back-office ne répond pas
- **THEN** une erreur s'affiche et aucune conversation n'est créée

### Requirement: Envoi au webhook
Chaque texte, image, vidéo, audio, vocal enregistré ou document SHALL être envoyé au webhook,
signé et rattaché au n° de commande ; plusieurs fichiers joints partent en un message chacun, dans
l'ordre. Un fichier hors type ou de plus de 100 Mo MUST être refusé avant envoi.

#### Scenario: Photo avec légende
- **WHEN** le client envoie une photo légendée
- **THEN** le webhook reçoit la photo, la légende et le n° de commande

#### Scenario: Plusieurs fichiers
- **WHEN** le client joint une vidéo et une image puis envoie
- **THEN** deux messages partent, la vidéo puis l'image

#### Scenario: Fichier trop lourd
- **WHEN** le client joint une vidéo de 101 Mo
- **THEN** elle est refusée avec la raison et rien n'est envoyé

### Requirement: Statut et renvoi
Chaque message SHALL afficher s'il a été accepté ou la raison du refus. « Renvoyer » MUST
retransmettre un texte avec le même identifiant ; un média refusé MUST être joint de nouveau.

#### Scenario: Texte en erreur puis renvoi
- **WHEN** un texte refusé (5xx) est renvoyé et accepté
- **THEN** il apparaît une seule fois, accepté

#### Scenario: Média refusé
- **WHEN** l'envoi d'une photo est refusé
- **THEN** le chat affiche la raison et invite à joindre de nouveau le fichier

### Requirement: Conservation
Conversations et messages SHALL survivre à un redémarrage et être supprimés après 1 an. Un média
accepté SHALL s'afficher depuis le stockage du webhook. « Vider » MUST effacer les messages d'une
seule conversation.

#### Scenario: Redémarrage
- **WHEN** le chat redémarre
- **THEN** les conversations, leurs messages et les médias acceptés sont toujours affichés
