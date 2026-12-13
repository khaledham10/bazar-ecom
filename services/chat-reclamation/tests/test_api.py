import pytest
from chat_doubles import ORDER_ID, FakeBackoffice, make_service
from fastapi.testclient import TestClient

from chat_reclamation.main import create_app
from chat_reclamation.webhook_client import DeliveryResult


@pytest.fixture
def client(service):
    with TestClient(create_app(service)) as test_client:
        yield test_client


def open_claim(client: TestClient) -> None:
    assert client.post("/api/claims", json={"order_id": ORDER_ID}).status_code == 201


def test_chat_page_is_served(client):
    assert "Chat de réclamation" in client.get("/").text


def test_unknown_order_is_not_found(client):
    response = client.post("/api/claims", json={"order_id": "BA-2026-999999"})

    assert response.status_code == 404
    assert "introuvable" in response.json()["detail"]


def test_malformed_order_is_a_validation_error(client):
    assert client.post("/api/claims", json={"order_id": "301"}).status_code == 422


def test_customer_search_then_orders(client):
    [customer] = client.get("/api/backoffice/customers?first_name=Yasmine&last_name=Benali").json()
    orders = client.get(f"/api/backoffice/customers/{customer['id']}/orders").json()

    assert customer["city"] == "Lyon"
    assert [order["number"] for order in orders] == [ORDER_ID, "BA-2026-000302"]


def test_text_round_trip(client):
    open_claim(client)

    sent = client.post(f"/api/claims/{ORDER_ID}/messages/text", json={"text": "bonjour"})

    assert sent.status_code == 201
    assert sent.json()["status_detail"] == "accepté (200)"
    assert [m["type"] for m in client.get(f"/api/claims/{ORDER_ID}/messages").json()] == ["text"]


def test_uploaded_photo_can_be_downloaded(client):
    open_claim(client)

    sent = client.post(
        f"/api/claims/{ORDER_ID}/messages/media",
        data={"kind": "image", "caption": "colis abîmé"},
        files={"file": ("photo.jpg", b"jpeg-bytes", "image/jpeg")},
    ).json()

    assert sent["content"]["text"] == "colis abîmé"
    assert client.get(sent["media_url"]).content == b"jpeg-bytes"


def test_voice_note_upload(client):
    open_claim(client)

    sent = client.post(
        f"/api/claims/{ORDER_ID}/messages/media",
        data={"kind": "audio", "is_voice": "true"},
        files={"file": ("vocal.webm", b"opus", "audio/webm;codecs=opus")},
    ).json()

    assert sent["content"]["voice"] is True


def test_resend_keeps_the_id(client):
    open_claim(client)
    sent = client.post(f"/api/claims/{ORDER_ID}/messages/text", json={"text": "a"}).json()

    resent = client.post(f"/api/claims/{ORDER_ID}/messages/{sent['id']}/resend")

    assert resent.json()["id"] == sent["id"]


def test_refused_media_resend_is_refused(client, sender):
    open_claim(client)
    sender.result = DeliveryResult(is_accepted=False, detail="erreur du webhook (500)")
    sent = client.post(
        f"/api/claims/{ORDER_ID}/messages/media",
        data={"kind": "image"},
        files={"file": ("photo.jpg", b"jpeg", "image/jpeg")},
    ).json()

    resent = client.post(f"/api/claims/{ORDER_ID}/messages/{sent['id']}/resend")

    assert sent["media_url"] is None
    assert resent.status_code == 422
    assert "Joignez de nouveau" in resent.json()["detail"]


def test_clear_claim(client):
    open_claim(client)
    client.post(f"/api/claims/{ORDER_ID}/messages/text", json={"text": "a"})

    assert client.delete(f"/api/claims/{ORDER_ID}/messages").status_code == 204
    assert client.get(f"/api/claims/{ORDER_ID}/messages").json() == []


def test_unreachable_backoffice_is_a_bad_gateway(store, sender):
    service = make_service(store, sender, FakeBackoffice(is_down=True))
    with TestClient(create_app(service)) as client:
        response = client.post("/api/claims", json={"order_id": ORDER_ID})

    assert response.status_code == 502
    assert response.json()["detail"] == "back-office injoignable"
