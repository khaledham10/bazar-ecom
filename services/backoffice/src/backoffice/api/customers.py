from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from backoffice.db import get_session
from backoffice.schemas import CustomerOut, ErrorOut, OrderPage, OrderSummaryOut
from backoffice.services import queries

router = APIRouter(prefix="/customers", tags=["customers"])

SessionDep = Annotated[Session, Depends(get_session)]


@router.get("/search")
def search_customers(
    session: SessionDep,
    first_name: Annotated[str, Query(min_length=1)],
    last_name: Annotated[str, Query(min_length=1)],
    email: str | None = None,
    phone: str | None = None,
    postal_code: str | None = None,
) -> list[CustomerOut]:
    """Recherche par prénom et nom (sans casse ni accents) ; e-mail, téléphone ou code
    postal en option pour départager des homonymes."""
    customers = queries.search_customers(
        session, first_name, last_name, email=email, phone=phone, postal_code=postal_code
    )
    return [CustomerOut.build(c) for c in customers]


@router.get("/{customer_id}/orders", responses={404: {"model": ErrorOut}})
def customer_orders(
    customer_id: int,
    session: SessionDep,
    page: Annotated[int, Query(ge=1)] = 1,
    size: Annotated[int, Query(ge=1, le=100)] = 20,
) -> OrderPage:
    """Commandes d'un client, des plus récentes aux plus anciennes, paginées."""
    orders, total = queries.customer_orders(session, customer_id, page, size)
    return OrderPage(
        items=[OrderSummaryOut.build(o) for o in orders], total=total, page=page, size=size
    )
