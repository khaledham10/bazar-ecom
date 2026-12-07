from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from backoffice.db import get_session
from backoffice.models import Client, Colis, Commande, Facture, LigneCommande, Produit
from backoffice.remboursements import RefusRemboursement, creer_remboursement
from backoffice.schemas import (
    ClientOut,
    ColisOut,
    CommandeOut,
    CommandeResume,
    FactureOut,
    ProduitOut,
    RemboursementIn,
    RemboursementOut,
)

router = APIRouter()
SessionDep = Annotated[Session, Depends(get_session)]


def _ou_404(objet, quoi: str):
    if objet is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"{quoi} introuvable")
    return objet


@router.get("/clients", response_model=list[ClientOut])
def chercher_clients(session: SessionDep, email: str | None = None, telephone: str | None = None):
    """Recherche exacte par e-mail ou téléphone : reconnaître un client d'un canal à l'autre."""
    if not email and not telephone:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "email ou telephone requis")
    requete = select(Client)
    if email:
        requete = requete.where(Client.email == email.lower())
    if telephone:
        requete = requete.where(Client.telephone == telephone)
    return session.scalars(requete).all()


@router.get("/clients/{client_id}", response_model=ClientOut)
def lire_client(client_id: int, session: SessionDep):
    return _ou_404(session.get(Client, client_id), "Client")


@router.get("/clients/{client_id}/commandes", response_model=list[CommandeResume])
def commandes_du_client(client_id: int, session: SessionDep):
    _ou_404(session.get(Client, client_id), "Client")
    return session.scalars(
        select(Commande).where(Commande.client_id == client_id).order_by(Commande.date_commande)
    ).all()


@router.get("/commandes/{reference}", response_model=CommandeOut)
def lire_commande(reference: str, session: SessionDep):
    commande = session.scalar(
        select(Commande)
        .where(Commande.reference == reference.upper())
        .options(selectinload(Commande.lignes).selectinload(LigneCommande.produit))
    )
    return _ou_404(commande, "Commande")


@router.get("/commandes/{reference}/colis", response_model=list[ColisOut])
def colis_de_la_commande(reference: str, session: SessionDep):
    commande = _ou_404(
        session.scalar(select(Commande).where(Commande.reference == reference.upper())),
        "Commande",
    )
    return session.scalars(
        select(Colis)
        .where(Colis.commande_id == commande.id)
        .options(selectinload(Colis.evenements))
    ).all()


@router.get("/colis/{numero_suivi}", response_model=ColisOut)
def suivre_colis(numero_suivi: str, session: SessionDep):
    colis = session.scalar(
        select(Colis)
        .where(Colis.numero_suivi == numero_suivi.upper())
        .options(selectinload(Colis.evenements))
    )
    return _ou_404(colis, "Colis")


@router.get("/commandes/{reference}/factures", response_model=list[FactureOut])
def factures_de_la_commande(reference: str, session: SessionDep):
    commande = _ou_404(
        session.scalar(select(Commande).where(Commande.reference == reference.upper())),
        "Commande",
    )
    return session.scalars(
        select(Facture)
        .where(Facture.commande_id == commande.id)
        .options(selectinload(Facture.paiements))
    ).all()


@router.get("/commandes/{reference}/remboursements", response_model=list[RemboursementOut])
def remboursements_de_la_commande(reference: str, session: SessionDep):
    commande = _ou_404(
        session.scalar(select(Commande).where(Commande.reference == reference.upper())),
        "Commande",
    )
    return commande.remboursements


@router.get("/produits/{produit_id}", response_model=ProduitOut)
def lire_produit(produit_id: int, session: SessionDep):
    return _ou_404(session.get(Produit, produit_id), "Produit")


@router.post(
    "/remboursements",
    response_model=RemboursementOut,
    status_code=status.HTTP_201_CREATED,
    responses={200: {"description": "Demande déjà traitée (même clé d'idempotence)"}},
)
def demander_remboursement(
    demande: RemboursementIn,
    session: SessionDep,
    response: Response,
):
    try:
        remboursement, cree = creer_remboursement(session, demande)
    except RefusRemboursement as refus:
        code = (
            status.HTTP_404_NOT_FOUND
            if refus.code == "commande_inconnue"
            else status.HTTP_409_CONFLICT
            if refus.code == "cle_reutilisee"
            else status.HTTP_422_UNPROCESSABLE_ENTITY
        )
        raise HTTPException(code, {"code": refus.code, "message": refus.message}) from refus
    if not cree:
        response.status_code = status.HTTP_200_OK
    return remboursement
