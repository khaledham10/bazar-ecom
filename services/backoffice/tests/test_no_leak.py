"""La vérité terrain (table scenarios) ne doit jamais sortir de l'API."""

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from backoffice.models import Scenario
from backoffice.seed import AnomalyKind

FORBIDDEN = (*AnomalyKind.ALL, "scenario", "anomal", "kind")


def _assert_clean(text: str) -> None:
    lowered = text.lower()
    for word in FORBIDDEN:
        assert word not in lowered, f"« {word} » apparaît dans une réponse de l'API"


def test_aucune_reponse_ne_contient_l_anomalie(client: TestClient, session: Session) -> None:
    scenarios = list(session.scalars(select(Scenario)))
    assert {s.kind for s in scenarios} == set(AnomalyKind.ALL)

    for scenario in scenarios:
        order, customer = scenario.order, scenario.order.customer
        _assert_clean(client.get(f"/orders/{order.number}").text)
        _assert_clean(client.get(f"/customers/{customer.id}/orders").text)
        params = {"first_name": customer.first_name, "last_name": customer.last_name}
        _assert_clean(client.get("/customers/search", params=params).text)

    _assert_clean(client.get("/openapi.json").text)
