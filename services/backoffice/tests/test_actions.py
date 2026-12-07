import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from backoffice.models import Order, OrderStatus


def _order(session: Session, *statuses: OrderStatus) -> Order:
    order = session.scalars(select(Order).where(Order.status.in_(statuses))).first()
    assert order is not None, f"aucune commande au statut {statuses} dans les données dev"
    return order


def _reload(session: Session, number: str) -> Order:
    session.expire_all()
    return session.scalars(select(Order).where(Order.number == number)).one()


def _snapshot(client: TestClient, number: str) -> dict:
    return client.get(f"/orders/{number}").json()


# --- 5.1 motif obligatoire -------------------------------------------------------------------


@pytest.mark.parametrize(
    ("path", "body"),
    [
        ("refunds", {"amount": 10}),
        ("reshipments", {}),
        ("credit-notes", {"amount": 10}),
        ("cancellation", {"reason": "   "}),
    ],
)
def test_action_sans_motif_refusee(
    client: TestClient, session: Session, path: str, body: dict
) -> None:
    number = _order(session, OrderStatus.PAID).number
    before = _snapshot(client, number)
    response = client.post(f"/orders/{number}/{path}", json=body)
    assert response.status_code == 422
    assert _snapshot(client, number) == before


# --- 5.2 remboursement -----------------------------------------------------------------------


def test_remboursement_partiel(client: TestClient, session: Session) -> None:
    number = _order(session, OrderStatus.DELIVERED).number
    response = client.post(
        f"/orders/{number}/refunds", json={"amount": 30.0, "reason": "article abîmé"}
    )
    assert response.status_code == 201
    assert response.json()["amount"] == 30.0
    assert [r.amount_cents for r in _reload(session, number).refunds] == [3000]


def test_remboursement_au_dela_du_paye_refuse(client: TestClient, session: Session) -> None:
    order = _order(session, OrderStatus.DELIVERED)
    number, paid = order.number, order.paid_cents
    first = client.post(
        f"/orders/{number}/refunds", json={"amount": (paid - 1000) / 100, "reason": "geste"}
    )
    assert first.status_code == 201

    before = _snapshot(client, number)
    response = client.post(f"/orders/{number}/refunds", json={"amount": 30, "reason": "encore"})
    assert response.status_code == 409
    assert "10" in response.json()["detail"]
    assert _snapshot(client, number) == before


# --- 5.3 renvoi ------------------------------------------------------------------------------


def test_renvoi_commande_expediee(client: TestClient, session: Session) -> None:
    order = _order(session, OrderStatus.SHIPPED, OrderStatus.DELIVERED)
    number, shipments, payments = order.number, len(order.shipments), len(order.payments)
    response = client.post(f"/orders/{number}/reshipments", json={"reason": "colis perdu"})
    assert response.status_code == 201
    order = _reload(session, number)
    assert len(order.shipments) == shipments + 1
    assert order.shipments[-1].is_reshipment
    assert len(order.payments) == payments


def test_renvoi_commande_non_expediee_refuse(client: TestClient, session: Session) -> None:
    number = _order(session, OrderStatus.PAID).number
    response = client.post(f"/orders/{number}/reshipments", json={"reason": "colis perdu"})
    assert response.status_code == 409


# --- 5.4 avoir -------------------------------------------------------------------------------


def test_avoir_rattache_au_client_et_a_la_commande(client: TestClient, session: Session) -> None:
    order = _order(session, OrderStatus.DELIVERED)
    number, customer_id = order.number, order.customer_id
    response = client.post(
        f"/orders/{number}/credit-notes", json={"amount": 15, "reason": "retard"}
    )
    assert response.status_code == 201
    notes = _reload(session, number).credit_notes
    assert [(n.amount_cents, n.customer_id) for n in notes] == [(1500, customer_id)]


@pytest.mark.parametrize("amount", [0, -5, 10.001])
def test_avoir_montant_invalide(client: TestClient, session: Session, amount: float) -> None:
    number = _order(session, OrderStatus.DELIVERED).number
    response = client.post(
        f"/orders/{number}/credit-notes", json={"amount": amount, "reason": "retard"}
    )
    assert response.status_code == 422


# --- 5.5 annulation --------------------------------------------------------------------------


def test_annulation_avant_expedition_rembourse_tout(client: TestClient, session: Session) -> None:
    order = _order(session, OrderStatus.PAID)
    number, paid = order.number, order.paid_cents
    response = client.post(f"/orders/{number}/cancellation", json={"reason": "changé d'avis"})
    assert response.status_code == 201
    order = _reload(session, number)
    assert order.status == OrderStatus.CANCELLED
    assert sum(r.amount_cents for r in order.refunds) == paid

    again = client.post(f"/orders/{number}/cancellation", json={"reason": "encore"})
    assert again.status_code == 409


def test_annulation_apres_expedition_refusee(client: TestClient, session: Session) -> None:
    number = _order(session, OrderStatus.SHIPPED, OrderStatus.DELIVERED).number
    before = _snapshot(client, number)
    response = client.post(f"/orders/{number}/cancellation", json={"reason": "trop tard"})
    assert response.status_code == 409
    assert _snapshot(client, number) == before


# --- 5.6 historique et commande inconnue -----------------------------------------------------


def test_action_historisee(client: TestClient, session: Session) -> None:
    number = _order(session, OrderStatus.DELIVERED).number
    client.post(f"/orders/{number}/refunds", json={"amount": 12.5, "reason": "article abîmé"})
    actions = _snapshot(client, number)["actions"]
    assert len(actions) == 1
    assert actions[0]["type"] == "refund"
    assert actions[0]["reason"] == "article abîmé"
    assert actions[0]["amount"] == 12.5
    assert actions[0]["created_at"]


@pytest.mark.parametrize(
    ("path", "body"),
    [
        ("refunds", {"amount": 10, "reason": "x"}),
        ("reshipments", {"reason": "x"}),
        ("credit-notes", {"amount": 10, "reason": "x"}),
        ("cancellation", {"reason": "x"}),
    ],
)
def test_action_sur_commande_inconnue(client: TestClient, path: str, body: dict) -> None:
    assert client.post(f"/orders/BA-1999-999999/{path}", json=body).status_code == 404
