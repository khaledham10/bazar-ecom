"""Règles métier du remboursement, appliquées en code : l'agent ne peut pas les contourner."""

from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backoffice.config import settings
from backoffice.models import Commande, Remboursement, StatutRemboursement
from backoffice.schemas import RemboursementIn


class RefusRemboursement(Exception):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


def deja_rembourse(session: Session, commande_id: int) -> int:
    total = session.scalar(
        select(func.coalesce(func.sum(Remboursement.montant_centimes), 0)).where(
            Remboursement.commande_id == commande_id,
            Remboursement.statut == StatutRemboursement.EFFECTUE,
        )
    )
    return int(total or 0)


def creer_remboursement(session: Session, demande: RemboursementIn) -> tuple[Remboursement, bool]:
    """Renvoie (remboursement, cree). `cree` vaut False si la clé d'idempotence existait déjà."""
    existant = session.scalar(
        select(Remboursement).where(Remboursement.cle_idempotence == demande.cle_idempotence)
    )
    if existant is not None:
        if existant.commande_id != demande.commande_id or (
            existant.montant_centimes != demande.montant_centimes
        ):
            raise RefusRemboursement(
                "cle_reutilisee", "Cette clé d'idempotence a déjà servi pour une autre demande."
            )
        return existant, False

    commande = session.get(Commande, demande.commande_id)
    if commande is None:
        raise RefusRemboursement("commande_inconnue", "Commande inconnue.")

    reste = commande.montant_total_centimes - deja_rembourse(session, commande.id)
    if demande.montant_centimes > reste:
        raise RefusRemboursement(
            "depasse_montant_commande",
            f"Le montant dépasse ce qui reste remboursable ({reste} centimes).",
        )

    if demande.montant_centimes > settings.plafond_remboursement_auto_centimes and not (
        demande.valide_par
    ):
        raise RefusRemboursement(
            "validation_humaine_requise",
            "Au-delà du plafond automatique, un conseiller doit valider (champ valide_par).",
        )

    remboursement = Remboursement(
        commande_id=commande.id,
        montant_centimes=demande.montant_centimes,
        motif=demande.motif,
        statut=StatutRemboursement.EFFECTUE,
        date_creation=datetime.now(),
        cle_idempotence=demande.cle_idempotence,
        valide_par=demande.valide_par,
    )
    session.add(remboursement)
    session.commit()
    return remboursement, True
