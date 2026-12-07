"""Lectures : commande par numéro, recherche de clients, commandes d'un client."""

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backoffice.models import Customer, Order
from backoffice.services.errors import NotFoundError
from backoffice.text import identity_key


def get_order(session: Session, number: str) -> Order:
    order = session.scalar(select(Order).where(Order.number == number))
    if order is None:
        raise NotFoundError(f"Commande {number} introuvable.")
    return order


def _digits(value: str) -> str:
    return "".join(c for c in value if c.isdigit())


def search_customers(
    session: Session,
    first_name: str,
    last_name: str,
    email: str | None = None,
    phone: str | None = None,
    postal_code: str | None = None,
) -> list[Customer]:
    """Clients dont le prénom et le nom correspondent (sans casse ni accents).

    Les critères optionnels servent à départager des homonymes. Ils s'appliquent sur les
    quelques clients déjà trouvés par l'identité : e-mail sans casse, téléphone sur les
    chiffres seulement, code postal exact.
    """
    query = select(Customer).where(Customer.search_key == identity_key(first_name, last_name))
    customers = list(session.scalars(query.order_by(Customer.id)))
    if email:
        customers = [c for c in customers if c.email.casefold() == email.strip().casefold()]
    if phone:
        customers = [c for c in customers if _digits(c.phone).endswith(_digits(phone)[-9:])]
    if postal_code:
        customers = [c for c in customers if c.postal_code == postal_code.strip()]
    return customers


def customer_orders(
    session: Session, customer_id: int, page: int, size: int
) -> tuple[list[Order], int]:
    """Commandes d'un client, des plus récentes aux plus anciennes, et leur nombre total."""
    if session.get(Customer, customer_id) is None:
        raise NotFoundError(f"Client {customer_id} introuvable.")
    total = session.scalar(
        select(func.count()).select_from(Order).where(Order.customer_id == customer_id)
    )
    orders = session.scalars(
        select(Order)
        .where(Order.customer_id == customer_id)
        .order_by(Order.placed_at.desc(), Order.id.desc())
        .offset((page - 1) * size)
        .limit(size)
    )
    return list(orders), total or 0
