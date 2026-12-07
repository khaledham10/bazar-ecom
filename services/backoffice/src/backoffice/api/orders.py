from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backoffice.db import get_session
from backoffice.schemas import ErrorOut, OrderOut
from backoffice.services import queries

router = APIRouter(prefix="/orders", tags=["orders"])

SessionDep = Annotated[Session, Depends(get_session)]


@router.get("/{number}", responses={404: {"model": ErrorOut}})
def get_order(number: str, session: SessionDep) -> OrderOut:
    """Vue complète d'une commande à partir de son numéro (ex. BA-2026-000123)."""
    return OrderOut.build(queries.get_order(session, number))
