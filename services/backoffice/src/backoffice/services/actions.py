"""Actions de réclamation sur une commande, avec leurs garde-fous métier.

Chaque action vérifie ses règles AVANT d'écrire quoi que ce soit, puis enregistre son effet et
son entrée d'historique dans une seule transaction : une action refusée ne modifie rien.
"""

import random
from datetime import datetime, timedelta

from sqlalchemy.orm import Session

from backoffice.models import (
    ActionLog,
    ActionType,
    CreditNote,
    Order,
    OrderStatus,
    Refund,
    Shipment,
    ShipmentStatus,
)
from backoffice.schemas import euros
from backoffice.services.errors import BusinessRuleError
from backoffice.services.queries import get_order


def _log(
    session: Session, order: Order, type_: ActionType, reason: str, amount_cents: int | None
) -> ActionLog:
    action = ActionLog(
        order_id=order.id,
        type=type_,
        reason=reason,
        amount_cents=amount_cents,
        created_at=datetime.now(),
    )
    order.actions.append(action)
    session.add(action)
    return action


def _commit(session: Session, action: ActionLog) -> ActionLog:
    session.commit()
    session.refresh(action)
    return action


def refund(session: Session, number: str, amount_cents: int, reason: str) -> ActionLog:
    order = get_order(session, number)
    remaining = order.paid_cents - order.refunded_cents
    if amount_cents > remaining:
        raise BusinessRuleError(
            f"Remboursement de {euros(amount_cents)} € refusé : il reste au plus "
            f"{euros(remaining)} € remboursables sur la commande {number}."
        )
    order.refunds.append(
        Refund(order_id=order.id, amount_cents=amount_cents, created_at=datetime.now())
    )
    return _commit(session, _log(session, order, ActionType.REFUND, reason, amount_cents))


def reship(session: Session, number: str, reason: str) -> ActionLog:
    order = get_order(session, number)
    if not order.is_shipped:
        raise BusinessRuleError(
            f"Renvoi refusé : la commande {number} n'a pas été expédiée (statut {order.status})."
        )
    carrier = order.shipments[-1].carrier
    today = datetime.now().date()
    order.shipments.append(
        Shipment(
            order_id=order.id,
            carrier=carrier,
            tracking_number=f"{carrier[:2].upper()}{random.randint(10**9, 10**10 - 1)}",
            status=ShipmentStatus.PREPARING,
            shipped_at=None,
            expected_at=today + timedelta(days=3),
            delivered_at=None,
            is_reshipment=True,
        )
    )
    return _commit(session, _log(session, order, ActionType.RESHIPMENT, reason, None))


def issue_credit_note(session: Session, number: str, amount_cents: int, reason: str) -> ActionLog:
    order = get_order(session, number)
    order.credit_notes.append(
        CreditNote(
            order_id=order.id,
            customer_id=order.customer_id,
            amount_cents=amount_cents,
            created_at=datetime.now(),
        )
    )
    return _commit(session, _log(session, order, ActionType.CREDIT_NOTE, reason, amount_cents))


def cancel(session: Session, number: str, reason: str) -> ActionLog:
    order = get_order(session, number)
    if order.status == OrderStatus.CANCELLED:
        raise BusinessRuleError(f"Annulation refusée : la commande {number} est déjà annulée.")
    if order.is_shipped:
        raise BusinessRuleError(
            f"Annulation refusée : la commande {number} est déjà expédiée (statut {order.status})."
        )
    remaining = order.paid_cents - order.refunded_cents
    if remaining > 0:
        order.refunds.append(
            Refund(order_id=order.id, amount_cents=remaining, created_at=datetime.now())
        )
    order.status = OrderStatus.CANCELLED
    return _commit(session, _log(session, order, ActionType.CANCELLATION, reason, remaining))
