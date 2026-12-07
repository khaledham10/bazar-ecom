"""Parcours complet : base fraîche, client retrouvé par son identité, commande consultée,
remboursement effectué puis visible dans l'historique."""

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from backoffice.models import Order, OrderStatus


def test_parcours_reclamation_sans_numero_de_commande(client: TestClient, session: Session) -> None:
    # Un client qui a une commande livrée, et ne se souvient que de son nom et code postal.
    order = session.scalars(select(Order).where(Order.status == OrderStatus.DELIVERED)).first()
    customer = order.customer

    found = client.get(
        "/customers/search",
        params={
            "first_name": customer.first_name.upper(),
            "last_name": customer.last_name.lower(),
            "postal_code": customer.postal_code,
        },
    ).json()
    assert [c["id"] for c in found] == [customer.id]

    page = client.get(f"/customers/{customer.id}/orders", params={"size": 100}).json()
    assert order.number in [item["number"] for item in page["items"]]

    detail = client.get(f"/orders/{order.number}").json()
    assert detail["customer"]["id"] == customer.id
    assert detail["actions"] == []

    refund = client.post(
        f"/orders/{order.number}/refunds", json={"amount": 5, "reason": "retard de livraison"}
    )
    assert refund.status_code == 201

    detail = client.get(f"/orders/{order.number}").json()
    assert detail["refunded_total"] == 5.0
    assert [(a["type"], a["reason"]) for a in detail["actions"]] == [
        ("refund", "retard de livraison")
    ]
