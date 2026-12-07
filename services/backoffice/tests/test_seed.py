from collections import Counter

from sqlalchemy import select
from sqlalchemy.orm import sessionmaker

from backoffice.db import Base, make_engine
from backoffice.models import Colis, Commande, Facture
from backoffice.seed import NB_COMMANDES, SCENARIOS, charger


def _empreinte(graine: int) -> list[tuple]:
    eng = make_engine("sqlite://")
    Base.metadata.create_all(eng)
    with sessionmaker(bind=eng)() as s:
        charger(s, graine=graine)
        return [
            (c.reference, c.scenario, c.montant_total_centimes)
            for c in s.scalars(select(Commande).order_by(Commande.id))
        ]


def test_meme_graine_memes_donnees():
    assert _empreinte(42) == _empreinte(42)
    assert _empreinte(42) != _empreinte(7)


def test_tous_les_scenarios_presents(session):
    compte = Counter(session.scalars(select(Commande.scenario)))
    assert sum(compte.values()) == NB_COMMANDES
    assert set(compte) == set(SCENARIOS)


def test_montant_commande_egal_somme_des_lignes(session):
    for commande in session.scalars(select(Commande)):
        total = sum(ligne.quantite * ligne.prix_unitaire_centimes for ligne in commande.lignes)
        assert commande.montant_total_centimes == total


def test_les_sequences_restent_utilisables(session):
    # Les identifiants viennent de la base : un nouvel enregistrement ne doit pas entrer en conflit.
    from backoffice.models import Client

    nouveau = Client(
        prenom="A",
        nom="B",
        email="a.b@exemple.test",
        telephone="+33600000000",
        langue_preferee="fr",
        ville="Lyon",
        pays="FR",
        date_inscription=session.scalar(select(Commande.date_commande)),
    )
    session.add(nouveau)
    session.flush()
    assert nouveau.id is not None


def test_double_prelevement_a_deux_paiements(session):
    for facture in session.scalars(select(Facture).join(Commande)):
        attendu = 2 if facture.commande.scenario == "double_prelevement" else 1
        assert len(facture.paiements) == attendu


def test_mauvaise_adresse_depot_differente(session):
    requete = select(Colis).join(Commande).where(Commande.scenario == "livre_mauvaise_adresse")
    for colis in session.scalars(requete):
        assert colis.adresse_depot != colis.commande.adresse_livraison
        assert colis.preuve_livraison_url
