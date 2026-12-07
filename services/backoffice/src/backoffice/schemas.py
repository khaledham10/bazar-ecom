"""Ce que l'API expose. Le champ `scenario` des commandes n'apparaît volontairement nulle part."""

from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field


class Lecture(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class ClientOut(Lecture):
    id: int
    prenom: str
    nom: str
    email: str
    telephone: str
    langue_preferee: str
    ville: str
    pays: str
    date_inscription: date


class ProduitOut(Lecture):
    id: int
    nom: str
    categorie: str
    prix_centimes: int
    garantie_mois: int
    delai_retour_jours: int
    stock: int


class LigneOut(Lecture):
    produit: ProduitOut
    quantite: int
    prix_unitaire_centimes: int


class CommandeResume(Lecture):
    id: int
    reference: str
    date_commande: date
    statut: str
    montant_total_centimes: int


class CommandeOut(CommandeResume):
    client_id: int
    adresse_livraison: str
    lignes: list[LigneOut]


class EvenementOut(Lecture):
    horodatage: datetime
    statut: str
    lieu: str


class ColisOut(Lecture):
    numero_suivi: str
    commande_id: int
    transporteur: str
    statut: str
    date_expedition: date | None
    date_livraison_prevue: date | None
    date_livraison: date | None
    preuve_livraison_url: str | None
    adresse_depot: str | None
    evenements: list[EvenementOut]


class PaiementOut(Lecture):
    date_paiement: datetime
    montant_centimes: int
    moyen: str


class FactureOut(Lecture):
    numero: str
    commande_id: int
    date_emission: date
    montant_centimes: int
    paiements: list[PaiementOut]


class RemboursementOut(Lecture):
    id: int
    commande_id: int
    montant_centimes: int
    motif: str
    statut: str
    date_creation: datetime
    valide_par: str | None


class RemboursementIn(BaseModel):
    commande_id: int
    montant_centimes: int = Field(gt=0)
    motif: str = Field(min_length=3, max_length=200)
    # Fournie par l'appelant : rejouer la même demande ne rembourse jamais deux fois.
    cle_idempotence: str = Field(min_length=8, max_length=80)
    valide_par: str | None = None
