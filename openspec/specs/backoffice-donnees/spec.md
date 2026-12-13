# backoffice-donnees Specification

## Purpose

Fournir au back-office simulé des données e-commerce factices, réalistes et reproductibles,
dont une partie porte des anomalies cachées servant de vérité terrain aux réclamations.

## Requirements

### Requirement: Modèle de données e-commerce
Le back-office SHALL stocker des clients, des articles, des commandes avec leurs lignes
(article, quantité, prix unitaire), une facture par commande, des livraisons et des paiements.
Chaque commande MUST avoir un numéro unique lisible, distinct de son identifiant interne.

#### Scenario: Commande complète
- **GIVEN** une base générée
- **WHEN** on consulte une commande quelconque
- **THEN** elle a un client, au moins une ligne, une facture, au moins un paiement et un numéro unique

### Requirement: Données françaises en euros
Les données générées SHALL être françaises (noms, adresses, téléphones) et tous les montants
MUST être exprimés en euros, au centime près.

#### Scenario: Montants cohérents
- **GIVEN** une commande générée
- **WHEN** on compare le total de sa facture à la somme de ses lignes
- **THEN** les deux montants sont égaux au centime près

### Requirement: Génération reproductible
Le générateur SHALL produire des données identiques à chaque exécution pour un même profil
et une même graine.

#### Scenario: Deux générations identiques
- **WHEN** on génère deux fois la base avec le profil dev et la graine par défaut
- **THEN** les deux bases contiennent exactement les mêmes enregistrements

### Requirement: Profils de volume
Le générateur SHALL proposer un profil `dev` (environ 50 clients et 300 commandes) et un
profil `prod` (environ 2 000 clients et 20 000 commandes).

#### Scenario: Profil dev
- **WHEN** on génère la base avec le profil dev
- **THEN** elle contient environ 50 clients et 300 commandes

#### Scenario: Profil prod
- **WHEN** on génère la base avec le profil prod
- **THEN** elle contient environ 2 000 clients et 20 000 commandes

### Requirement: Anomalies cachées
Entre 10 % et 15 % des commandes générées SHALL porter une anomalie connue (par exemple
livraison en retard, colis perdu, article défectueux, double prélèvement, facture erronée).
Les données observables de la commande MUST être cohérentes avec son anomalie.

#### Scenario: Proportion d'anomalies
- **WHEN** on génère la base avec un profil quelconque
- **THEN** entre 10 % et 15 % des commandes portent une anomalie

#### Scenario: Double prélèvement observable
- **GIVEN** une commande dont l'anomalie est un double prélèvement
- **WHEN** on consulte ses paiements
- **THEN** elle a deux paiements réussis du même montant

### Requirement: Vérité terrain non exposée
L'anomalie d'une commande MUST NOT être exposée par l'API. Elle SHALL rester consultable
hors API, pour les tests et l'évaluation.

#### Scenario: API sans anomalie
- **GIVEN** une commande portant une anomalie
- **WHEN** on la consulte via n'importe quelle route de l'API
- **THEN** aucune réponse ne contient l'anomalie ni d'indice direct de celle-ci

### Requirement: Remise à zéro
Une seule commande SHALL effacer toute la base, y compris les actions effectuées, puis la
régénérer à l'identique pour le profil demandé.

#### Scenario: Retour à l'état initial
- **GIVEN** une base générée sur laquelle des actions ont été effectuées
- **WHEN** on lance la remise à zéro avec le même profil
- **THEN** la base est identique à une base fraîchement générée et ne contient aucune action
