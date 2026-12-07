"""Modèle de données. Les montants sont en centimes (entiers), jamais en flottants."""

from datetime import date, datetime
from enum import StrEnum

from sqlalchemy import ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backoffice.db import Base


class Langue(StrEnum):
    FR = "fr"
    DARIJA = "darija"
    ARABE = "ar"


class StatutCommande(StrEnum):
    EN_PREPARATION = "en_preparation"
    EXPEDIEE = "expediee"
    LIVREE = "livree"
    ANNULEE = "annulee"


class StatutColis(StrEnum):
    PREPARE = "prepare"
    EN_TRANSIT = "en_transit"
    EN_RETARD = "en_retard"
    LIVRE = "livre"
    PERDU = "perdu"


class StatutRemboursement(StrEnum):
    EFFECTUE = "effectue"
    REFUSE = "refuse"


class Client(Base):
    __tablename__ = "clients"

    id: Mapped[int] = mapped_column(primary_key=True)
    prenom: Mapped[str] = mapped_column(String(80))
    nom: Mapped[str] = mapped_column(String(80))
    email: Mapped[str] = mapped_column(String(160), unique=True, index=True)
    telephone: Mapped[str] = mapped_column(String(32), unique=True, index=True)
    langue_preferee: Mapped[Langue] = mapped_column(String(10))
    ville: Mapped[str] = mapped_column(String(80))
    pays: Mapped[str] = mapped_column(String(2))
    date_inscription: Mapped[date]

    commandes: Mapped[list["Commande"]] = relationship(back_populates="client")


class Produit(Base):
    __tablename__ = "produits"

    id: Mapped[int] = mapped_column(primary_key=True)
    nom: Mapped[str] = mapped_column(String(120))
    categorie: Mapped[str] = mapped_column(String(60))
    prix_centimes: Mapped[int]
    garantie_mois: Mapped[int]
    delai_retour_jours: Mapped[int]
    stock: Mapped[int]


class Commande(Base):
    __tablename__ = "commandes"

    id: Mapped[int] = mapped_column(primary_key=True)
    reference: Mapped[str] = mapped_column(String(20), unique=True, index=True)
    client_id: Mapped[int] = mapped_column(ForeignKey("clients.id"), index=True)
    date_commande: Mapped[date]
    statut: Mapped[StatutCommande] = mapped_column(String(20))
    montant_total_centimes: Mapped[int]
    adresse_livraison: Mapped[str] = mapped_column(String(200))
    # Vérité terrain des données simulées (retard, colis perdu, double prélèvement...).
    # Sert au simulateur et au jeu d'or ; elle n'est JAMAIS exposée par l'API.
    scenario: Mapped[str] = mapped_column(String(40))

    client: Mapped[Client] = relationship(back_populates="commandes")
    lignes: Mapped[list["LigneCommande"]] = relationship(back_populates="commande")
    colis: Mapped[list["Colis"]] = relationship(back_populates="commande")
    factures: Mapped[list["Facture"]] = relationship(back_populates="commande")
    remboursements: Mapped[list["Remboursement"]] = relationship(back_populates="commande")


class LigneCommande(Base):
    __tablename__ = "lignes_commande"

    id: Mapped[int] = mapped_column(primary_key=True)
    commande_id: Mapped[int] = mapped_column(ForeignKey("commandes.id"), index=True)
    produit_id: Mapped[int] = mapped_column(ForeignKey("produits.id"))
    quantite: Mapped[int]
    prix_unitaire_centimes: Mapped[int]

    commande: Mapped[Commande] = relationship(back_populates="lignes")
    produit: Mapped[Produit] = relationship()


class Colis(Base):
    __tablename__ = "colis"

    id: Mapped[int] = mapped_column(primary_key=True)
    numero_suivi: Mapped[str] = mapped_column(String(30), unique=True, index=True)
    commande_id: Mapped[int] = mapped_column(ForeignKey("commandes.id"), index=True)
    transporteur: Mapped[str] = mapped_column(String(40))
    statut: Mapped[StatutColis] = mapped_column(String(20))
    date_expedition: Mapped[date | None]
    date_livraison_prevue: Mapped[date | None]
    date_livraison: Mapped[date | None]
    # Photo de dépôt prise par le livreur, et adresse où le colis a réellement été déposé.
    preuve_livraison_url: Mapped[str | None] = mapped_column(String(300))
    adresse_depot: Mapped[str | None] = mapped_column(String(200))

    commande: Mapped[Commande] = relationship(back_populates="colis")
    evenements: Mapped[list["EvenementColis"]] = relationship(
        back_populates="colis", order_by="EvenementColis.horodatage"
    )


class EvenementColis(Base):
    __tablename__ = "evenements_colis"

    id: Mapped[int] = mapped_column(primary_key=True)
    colis_id: Mapped[int] = mapped_column(ForeignKey("colis.id"), index=True)
    horodatage: Mapped[datetime]
    statut: Mapped[str] = mapped_column(String(40))
    lieu: Mapped[str] = mapped_column(String(80))

    colis: Mapped[Colis] = relationship(back_populates="evenements")


class Facture(Base):
    __tablename__ = "factures"

    id: Mapped[int] = mapped_column(primary_key=True)
    numero: Mapped[str] = mapped_column(String(20), unique=True, index=True)
    commande_id: Mapped[int] = mapped_column(ForeignKey("commandes.id"), index=True)
    date_emission: Mapped[date]
    montant_centimes: Mapped[int]

    commande: Mapped[Commande] = relationship(back_populates="factures")
    paiements: Mapped[list["Paiement"]] = relationship(back_populates="facture")


class Paiement(Base):
    __tablename__ = "paiements"

    id: Mapped[int] = mapped_column(primary_key=True)
    facture_id: Mapped[int] = mapped_column(ForeignKey("factures.id"), index=True)
    date_paiement: Mapped[datetime]
    montant_centimes: Mapped[int]
    moyen: Mapped[str] = mapped_column(String(20))

    facture: Mapped[Facture] = relationship(back_populates="paiements")


class Remboursement(Base):
    __tablename__ = "remboursements"
    __table_args__ = (UniqueConstraint("cle_idempotence"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    commande_id: Mapped[int] = mapped_column(ForeignKey("commandes.id"), index=True)
    montant_centimes: Mapped[int]
    motif: Mapped[str] = mapped_column(String(200))
    statut: Mapped[StatutRemboursement] = mapped_column(String(20))
    date_creation: Mapped[datetime]
    cle_idempotence: Mapped[str] = mapped_column(String(80))
    # Identifiant du conseiller qui a validé, obligatoire au-delà du plafond automatique.
    valide_par: Mapped[str | None] = mapped_column(String(80))

    commande: Mapped[Commande] = relationship(back_populates="remboursements")
