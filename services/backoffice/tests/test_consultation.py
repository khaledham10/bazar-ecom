from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backoffice.models import Customer, Order
from backoffice.text import identity_key


def _add_customer(session: Session, first: str, last: str, postal_code: str, n: int) -> Customer:
    customer = Customer(
        first_name=first,
        last_name=last,
        email=f"test{n}@example.fr",
        phone="+33 6 12 34 56 7" + str(n),
        address="1 rue de la Paix",
        postal_code=postal_code,
        city="Paris",
        search_key=identity_key(first, last),
    )
    session.add(customer)
    session.commit()
    return customer


def test_commande_par_numero_vue_complete(client: TestClient, session: Session) -> None:
    number = session.scalars(select(Order.number)).first()
    response = client.get(f"/orders/{number}")
    assert response.status_code == 200
    body = response.json()
    assert body["number"] == number
    for key in (
        "customer",
        "lines",
        "invoice",
        "shipments",
        "payments",
        "refunds",
        "credit_notes",
        "actions",
    ):
        assert key in body
    assert body["lines"] and body["payments"] and body["shipments"]
    assert isinstance(body["invoice"]["total"], float)


def test_commande_inconnue_404(client: TestClient) -> None:
    response = client.get("/orders/BA-1999-999999")
    assert response.status_code == 404
    assert "BA-1999-999999" in response.json()["detail"]


def test_recherche_insensible_aux_accents(client: TestClient, session: Session) -> None:
    _add_customer(session, "Hélène", "Dupré", "75011", 1)
    response = client.get(
        "/customers/search", params={"first_name": "helene", "last_name": "DUPRE"}
    )
    assert response.status_code == 200
    assert [(c["first_name"], c["last_name"]) for c in response.json()] == [("Hélène", "Dupré")]


def test_departager_des_homonymes(client: TestClient, session: Session) -> None:
    _add_customer(session, "Jean", "Zzhomonyme", "75011", 1)
    second = _add_customer(session, "Jean", "Zzhomonyme", "69003", 2)
    params = {"first_name": "Jean", "last_name": "Zzhomonyme"}
    assert len(client.get("/customers/search", params=params).json()) == 2

    response = client.get("/customers/search", params={**params, "postal_code": "69003"})
    assert [c["id"] for c in response.json()] == [second.id]

    response = client.get("/customers/search", params={**params, "email": "TEST2@example.fr"})
    assert [c["id"] for c in response.json()] == [second.id]

    response = client.get("/customers/search", params={**params, "phone": "06 12 34 56 72"})
    assert [c["id"] for c in response.json()] == [second.id]


def test_recherche_sans_resultat(client: TestClient) -> None:
    response = client.get(
        "/customers/search", params={"first_name": "Personne", "last_name": "Inconnu"}
    )
    assert response.status_code == 200
    assert response.json() == []


def test_commandes_d_un_client_paginees(client: TestClient, session: Session) -> None:
    customer_id, count = session.execute(
        select(Order.customer_id, func.count())
        .group_by(Order.customer_id)
        .order_by(func.count().desc())
    ).first()
    assert count > 2

    seen = []
    for page in range(1, count // 2 + 2):
        body = client.get(
            f"/customers/{customer_id}/orders", params={"page": page, "size": 2}
        ).json()
        assert body["total"] == count
        assert len(body["items"]) <= 2
        seen.extend(body["items"])
    assert len(seen) == count
    dates = [item["placed_at"] for item in seen]
    assert dates == sorted(dates, reverse=True)


def test_commandes_client_inconnu_404(client: TestClient) -> None:
    assert client.get("/customers/999999/orders").status_code == 404
