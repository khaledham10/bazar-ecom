"""Données de départ réalistes et reproductibles (même graine → mêmes données).

Chaque commande reçoit un *scénario* : la vérité terrain que le simulateur de clients et le jeu
d'or utiliseront (retard, colis perdu, double prélèvement...). L'API ne l'expose jamais.
"""

import argparse
import random
from datetime import date, datetime, time, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from backoffice.config import settings
from backoffice.db import Base, SessionLocal, engine
from backoffice.models import (
    Client,
    Colis,
    Commande,
    EvenementColis,
    Facture,
    LigneCommande,
    Paiement,
    Produit,
    Remboursement,
    StatutColis,
    StatutCommande,
    StatutRemboursement,
)

SCENARIOS: dict[str, float] = {
    "normal_livree": 0.48,
    "en_preparation": 0.05,
    "en_transit": 0.08,
    "retard": 0.10,
    "perdu": 0.04,
    "livre_mauvaise_adresse": 0.05,
    "produit_defectueux": 0.09,
    "double_prelevement": 0.05,
    "deja_rembourse": 0.03,
    "annulee": 0.03,
}

PRENOMS_FR = [
    "Camille",
    "Julien",
    "Sophie",
    "Thomas",
    "Léa",
    "Nicolas",
    "Chloé",
    "Antoine",
    "Manon",
    "Hugo",
    "Élodie",
    "Mathieu",
    "Inès",
    "Lucas",
    "Sarah",
    "Maxime",
]
NOMS_FR = [
    "Martin",
    "Bernard",
    "Dubois",
    "Durand",
    "Lefebvre",
    "Moreau",
    "Laurent",
    "Simon",
    "Michel",
    "Garcia",
    "Roux",
    "Fournier",
    "Girard",
    "Bonnet",
    "Mercier",
    "Blanc",
]
PRENOMS_MAGHREB = [
    "Yacine",
    "Amina",
    "Karim",
    "Nadia",
    "Sofiane",
    "Leïla",
    "Mehdi",
    "Yasmine",
    "Rachid",
    "Samira",
    "Walid",
    "Imane",
    "Bilal",
    "Khadija",
    "Nassim",
    "Salma",
    "Youssef",
    "Meriem",
    "Hamza",
    "Fatima Zahra",
]
NOMS_MAGHREB = [
    "Benali",
    "Bouzid",
    "Haddad",
    "Mansouri",
    "El Amrani",
    "Cherif",
    "Belkacem",
    "Saidi",
    "Bennani",
    "Ait Ahmed",
    "Kaci",
    "Ziani",
    "Tazi",
    "Benmoussa",
    "Boudiaf",
    "Alaoui",
    "Meziane",
    "Chaoui",
]
VILLES = {
    "FR": [
        ("Paris", "75011"),
        ("Lyon", "69003"),
        ("Marseille", "13005"),
        ("Lille", "59000"),
        ("Toulouse", "31000"),
        ("Nice", "06000"),
        ("Saint-Denis", "93200"),
        ("Montpellier", "34000"),
        ("Strasbourg", "67000"),
        ("Nantes", "44000"),
    ],
    "DZ": [
        ("Alger", "16000"),
        ("Oran", "31000"),
        ("Constantine", "25000"),
        ("Annaba", "23000"),
        ("Tlemcen", "13000"),
        ("Sétif", "19000"),
    ],
    "MA": [
        ("Casablanca", "20000"),
        ("Rabat", "10000"),
        ("Marrakech", "40000"),
        ("Fès", "30000"),
        ("Tanger", "90000"),
        ("Agadir", "80000"),
    ],
}
RUES = [
    "rue de la République",
    "avenue Jean Jaurès",
    "rue Victor Hugo",
    "boulevard Pasteur",
    "rue des Oliviers",
    "avenue Mohammed V",
    "rue Didouche Mourad",
    "rue de la Liberté",
    "boulevard Zerktouni",
    "rue Larbi Ben M'hidi",
]
INDICATIFS = {"FR": "+336", "DZ": "+2135", "MA": "+2126"}
LANGUES = {  # (fr, darija, ar) selon le pays
    "FR": (0.70, 0.25, 0.05),
    "DZ": (0.30, 0.55, 0.15),
    "MA": (0.30, 0.55, 0.15),
}
PRODUITS = [  # nom, catégorie, prix en euros, garantie (mois), délai de retour (jours)
    ("Smartphone Atlas X2", "téléphonie", 329, 24, 30),
    ("Écouteurs sans fil Pulse", "téléphonie", 59, 12, 30),
    ("Coque renforcée X2", "téléphonie", 19, 0, 14),
    ("Chargeur rapide 65 W", "téléphonie", 35, 12, 30),
    ("Montre connectée Zen", "téléphonie", 149, 24, 30),
    ("Ordinateur portable Nomade 14", "informatique", 799, 24, 30),
    ("Souris ergonomique", "informatique", 39, 12, 30),
    ("Écran 27 pouces", "informatique", 249, 24, 30),
    ("Disque SSD externe 1 To", "informatique", 89, 24, 30),
    ("Clavier mécanique", "informatique", 79, 12, 30),
    ("Robot cuiseur Saveurs", "électroménager", 279, 24, 30),
    ("Machine à café expresso", "électroménager", 189, 24, 30),
    ("Aspirateur sans fil Vent", "électroménager", 219, 24, 30),
    ("Bouilloire inox", "électroménager", 39, 24, 30),
    ("Friteuse sans huile", "électroménager", 99, 24, 30),
    ("Caftan brodé", "mode", 129, 0, 14),
    ("Djellaba en lin", "mode", 89, 0, 14),
    ("Baskets Urbain", "mode", 79, 0, 30),
    ("Sac à main cuir", "mode", 119, 0, 30),
    ("Veste d'hiver", "mode", 149, 0, 30),
    ("Service à thé en verre", "maison", 45, 0, 14),
    ("Tapis berbère 160 x 230", "maison", 259, 0, 14),
    ("Lampe en cuivre ciselé", "maison", 69, 12, 14),
    ("Parure de lit coton", "maison", 59, 0, 30),
    ("Tajine en terre cuite", "maison", 35, 0, 14),
    ("Huile d'argan bio", "beauté", 25, 0, 14),
    ("Savon noir et gant", "beauté", 15, 0, 14),
    ("Sèche-cheveux ionique", "beauté", 69, 24, 30),
    ("Coffret parfum musc", "beauté", 55, 0, 14),
    ("Lisseur céramique", "beauté", 49, 24, 30),
]
TRANSPORTEURS = [("Colis Rapide", "CR"), ("AtlasExpress", "AX"), ("Relais Plus", "RP")]
MOYENS = ["carte", "paypal", "virement", "paiement_livraison"]

NB_CLIENTS = 80
NB_COMMANDES = 260


def _date(ref: date, jours_avant: int) -> date:
    return ref - timedelta(days=jours_avant)


def _horodatage(jour: date, rng: random.Random) -> datetime:
    return datetime.combine(jour, time(rng.randint(7, 20), rng.randint(0, 59)))


def _adresse(rng: random.Random, pays: str) -> tuple[str, str]:
    ville, cp = rng.choice(VILLES[pays])
    return f"{rng.randint(1, 180)} {rng.choice(RUES)}, {cp} {ville}", ville


def creer_clients(session: Session, rng: random.Random, ref: date) -> list[Client]:
    clients = []
    for i in range(1, NB_CLIENTS + 1):
        pays = rng.choices(["FR", "DZ", "MA"], weights=[0.6, 0.22, 0.18])[0]
        maghreb = pays != "FR" or rng.random() < 0.45
        prenom = rng.choice(PRENOMS_MAGHREB if maghreb else PRENOMS_FR)
        nom = rng.choice(NOMS_MAGHREB if maghreb else NOMS_FR)
        langue = rng.choices(["fr", "darija", "ar"], weights=LANGUES[pays])[0]
        if not maghreb:
            langue = "fr"
        _, ville = _adresse(rng, pays)
        email_local = f"{prenom}.{nom}".lower().replace(" ", "").replace("'", "")
        for a, b in (("é", "e"), ("è", "e"), ("ï", "i"), ("ë", "e")):
            email_local = email_local.replace(a, b)
        client = Client(
            prenom=prenom,
            nom=nom,
            email=f"{email_local}{i}@exemple.test",
            telephone=f"{INDICATIFS[pays]}{rng.randint(10_000_000, 99_999_999)}",
            langue_preferee=langue,
            ville=ville,
            pays=pays,
            date_inscription=_date(ref, rng.randint(100, 900)),
        )
        clients.append(client)
    session.add_all(clients)
    return clients


def creer_produits(session: Session, rng: random.Random) -> list[Produit]:
    produits = [
        Produit(
            nom=nom,
            categorie=cat,
            prix_centimes=prix * 100 - 1,  # 328,99 €, 58,99 €...
            garantie_mois=garantie,
            delai_retour_jours=retour,
            stock=rng.randint(0, 120),
        )
        for nom, cat, prix, garantie, retour in PRODUITS
    ]
    session.add_all(produits)
    return produits


def _evenements(colis: Colis, rng: random.Random, ville: str, ref: date) -> list[EvenementColis]:
    evts = []
    if colis.date_expedition is None:
        return [
            EvenementColis(
                horodatage=_horodatage(_date(ref, 1), rng),
                statut="préparation en entrepôt",
                lieu="Entrepôt Marseille",
            )
        ]
    jour = colis.date_expedition
    evts.append(
        EvenementColis(
            horodatage=_horodatage(jour, rng), statut="pris en charge", lieu="Entrepôt Marseille"
        )
    )
    jour += timedelta(days=1)
    evts.append(
        EvenementColis(
            horodatage=_horodatage(jour, rng), statut="en transit", lieu="Plateforme régionale"
        )
    )
    if colis.statut == StatutColis.EN_RETARD:
        evts.append(
            EvenementColis(
                horodatage=_horodatage(jour + timedelta(days=2), rng),
                statut="retard : incident d'acheminement",
                lieu="Plateforme régionale",
            )
        )
    elif colis.statut == StatutColis.PERDU:
        evts.append(
            EvenementColis(
                horodatage=_horodatage(jour + timedelta(days=1), rng),
                statut="anomalie : colis non localisé",
                lieu="Plateforme régionale",
            )
        )
    elif colis.statut == StatutColis.LIVRE and colis.date_livraison:
        evts.append(
            EvenementColis(
                horodatage=_horodatage(colis.date_livraison, rng),
                statut="en cours de livraison",
                lieu=ville,
            )
        )
        evts.append(
            EvenementColis(
                horodatage=_horodatage(colis.date_livraison, rng), statut="livré", lieu=ville
            )
        )
    return evts


def creer_commandes(
    session: Session, rng: random.Random, ref: date, clients: list[Client], produits: list[Produit]
) -> None:
    # Quotas fixes plutôt que tirage libre : chaque scénario est présent, dans les proportions
    # prévues, quelle que soit la graine.
    tirage = [
        nom for nom, part in SCENARIOS.items() for _ in range(max(3, round(part * NB_COMMANDES)))
    ]
    tirage = (tirage * 2)[:NB_COMMANDES]
    rng.shuffle(tirage)
    for i, scenario in enumerate(tirage, start=1):
        client = rng.choice(clients)
        anciennete = {
            "en_preparation": rng.randint(0, 1),
            "en_transit": rng.randint(2, 4),
            "retard": rng.randint(8, 15),
            "perdu": rng.randint(18, 30),
        }.get(scenario, rng.randint(6, 90))
        date_commande = _date(ref, anciennete)
        adresse, ville = _adresse(rng, client.pays)

        lignes = []
        for produit in rng.sample(produits, k=rng.choices([1, 2, 3], weights=[6, 3, 1])[0]):
            lignes.append(
                LigneCommande(
                    produit_id=produit.id,
                    quantite=rng.choice([1, 1, 1, 2]),
                    prix_unitaire_centimes=produit.prix_centimes,
                )
            )
        montant = sum(ligne.quantite * ligne.prix_unitaire_centimes for ligne in lignes)

        statut_commande = {
            "en_preparation": StatutCommande.EN_PREPARATION,
            "en_transit": StatutCommande.EXPEDIEE,
            "retard": StatutCommande.EXPEDIEE,
            "perdu": StatutCommande.EXPEDIEE,
            "annulee": StatutCommande.ANNULEE,
        }.get(scenario, StatutCommande.LIVREE)

        commande = Commande(
            reference=f"BA-{2026}{i:05d}",
            client_id=client.id,
            date_commande=date_commande,
            statut=statut_commande,
            montant_total_centimes=montant,
            adresse_livraison=adresse,
            scenario=scenario,
            lignes=lignes,
        )
        session.add(commande)

        if scenario != "annulee":
            nom_t, prefixe = rng.choice(TRANSPORTEURS)
            expedie = None if scenario == "en_preparation" else date_commande + timedelta(days=1)
            prevue = None if expedie is None else expedie + timedelta(days=3)
            statut_colis = {
                "en_preparation": StatutColis.PREPARE,
                "en_transit": StatutColis.EN_TRANSIT,
                "retard": StatutColis.EN_RETARD,
                "perdu": StatutColis.PERDU,
            }.get(scenario, StatutColis.LIVRE)
            livre = None
            if statut_colis == StatutColis.LIVRE and prevue is not None:
                livre = min(prevue + timedelta(days=rng.randint(-1, 1)), ref)
            colis = Colis(
                numero_suivi=f"{prefixe}{i:08d}",
                commande=commande,
                transporteur=nom_t,
                statut=statut_colis,
                date_expedition=expedie,
                date_livraison_prevue=prevue,
                date_livraison=livre,
            )
            if livre is not None:
                colis.preuve_livraison_url = (
                    f"https://preuves.exemple.test/{colis.numero_suivi}.jpg"
                )
                colis.adresse_depot = adresse
                if scenario == "livre_mauvaise_adresse":
                    autre, _ = _adresse(rng, client.pays)
                    colis.adresse_depot = autre
            colis.evenements = _evenements(colis, rng, ville, ref)
            session.add(colis)

        facture = Facture(
            numero=f"F-{2026}{i:05d}",
            commande=commande,
            date_emission=date_commande,
            montant_centimes=montant,
        )
        moyen = rng.choice(MOYENS if client.pays != "FR" else MOYENS[:3])
        paye_le = _horodatage(date_commande, rng)
        facture.paiements = [Paiement(date_paiement=paye_le, montant_centimes=montant, moyen=moyen)]
        if scenario == "double_prelevement":
            facture.paiements.append(
                Paiement(
                    date_paiement=paye_le + timedelta(minutes=rng.randint(1, 3)),
                    montant_centimes=montant,
                    moyen=moyen,
                )
            )
        session.add(facture)

        if scenario in ("deja_rembourse", "annulee"):
            session.add(
                Remboursement(
                    commande=commande,
                    montant_centimes=montant,
                    motif="annulation" if scenario == "annulee" else "produit retourné",
                    statut=StatutRemboursement.EFFECTUE,
                    date_creation=_horodatage(
                        date_commande + timedelta(days=rng.randint(1, 5)), rng
                    ),
                    cle_idempotence=f"seed-{i}",
                    valide_par="seed",
                )
            )


def charger(session: Session, graine: int | None = None, ref: date | None = None) -> None:
    rng = random.Random(settings.graine if graine is None else graine)
    ref = ref or settings.date_reference
    clients = creer_clients(session, rng, ref)
    produits = creer_produits(session, rng)
    session.flush()
    creer_commandes(session, rng, ref, clients, produits)
    session.commit()


def main() -> None:
    parser = argparse.ArgumentParser(description="Charge les données de départ du back-office.")
    parser.add_argument(
        "--reset",
        action="store_true",
        help="supprime et recrée toutes les tables (développement uniquement)",
    )
    args = parser.parse_args()
    if args.reset:
        Base.metadata.drop_all(engine)
        Base.metadata.create_all(engine)
    with SessionLocal() as session:
        if session.scalar(select(Client.id).limit(1)) is not None:
            print("La base contient déjà des données : rien à faire (utiliser --reset en local).")
            return
        charger(session)
        print(f"{NB_CLIENTS} clients, {len(PRODUITS)} produits, {NB_COMMANDES} commandes chargés.")


if __name__ == "__main__":
    main()
