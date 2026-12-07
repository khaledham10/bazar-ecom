"""Actions de réclamation. Validation des entrées par Pydantic (422), règles métier dans le
service (409), commande inconnue (404)."""

from decimal import Decimal
from typing import Annotated

from fastapi import APIRouter, Depends, status
from pydantic import BaseModel, Field, StringConstraints
from sqlalchemy.orm import Session

from backoffice.db import get_session
from backoffice.models import ActionLog
from backoffice.schemas import ActionOut, ErrorOut, euros
from backoffice.services import actions

router = APIRouter(
    prefix="/orders/{number}",
    tags=["actions"],
    responses={404: {"model": ErrorOut}, 409: {"model": ErrorOut}},
)

SessionDep = Annotated[Session, Depends(get_session)]
Reason = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]
Amount = Annotated[Decimal, Field(gt=0, decimal_places=2, description="Montant en euros")]


class ReasonIn(BaseModel):
    reason: Reason


class AmountIn(ReasonIn):
    amount: Amount


def _cents(amount: Decimal) -> int:
    return int(amount * 100)


def _out(action: ActionLog) -> ActionOut:
    return ActionOut(
        type=action.type,
        reason=action.reason,
        amount=None if action.amount_cents is None else euros(action.amount_cents),
        created_at=action.created_at,
    )


@router.post("/refunds", status_code=status.HTTP_201_CREATED)
def refund(number: str, body: AmountIn, session: SessionDep) -> ActionOut:
    """Rembourse tout ou partie de la commande, sans dépasser le montant payé."""
    return _out(actions.refund(session, number, _cents(body.amount), body.reason))


@router.post("/reshipments", status_code=status.HTTP_201_CREATED)
def reship(number: str, body: ReasonIn, session: SessionDep) -> ActionOut:
    """Renvoie une commande déjà expédiée (nouvelle livraison, sans nouveau paiement)."""
    return _out(actions.reship(session, number, body.reason))


@router.post("/credit-notes", status_code=status.HTTP_201_CREATED)
def credit_note(number: str, body: AmountIn, session: SessionDep) -> ActionOut:
    """Émet un avoir rattaché au client et à la commande."""
    return _out(actions.issue_credit_note(session, number, _cents(body.amount), body.reason))


@router.post("/cancellation", status_code=status.HTTP_201_CREATED)
def cancel(number: str, body: ReasonIn, session: SessionDep) -> ActionOut:
    """Annule une commande non expédiée et rembourse intégralement ce qui reste payé."""
    return _out(actions.cancel(session, number, body.reason))
