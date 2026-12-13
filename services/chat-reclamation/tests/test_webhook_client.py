"""Le corps envoyé est signé et lisible comme un formulaire multipart standard."""

import hashlib
import hmac
import json
from email import policy
from email.parser import BytesParser

import httpx2
import pytest

from chat_reclamation.media import Attachment
from chat_reclamation.webhook_client import WebhookClient

SECRET = "shared-secret"
URL = "https://webhook.test/"
MESSAGE = {"id": "a" * 32, "sent_at": 1, "order_id": "BA-2026-000301", "type": "image"}
PHOTO = Attachment(b"\xff\xd8jpeg", "image/jpeg", 'photo "1".jpg')


def webhook_reads(request: httpx2.Request) -> dict[str, tuple[bytes, str, str | None]]:
    """Vérifie la signature puis lit les champs : nom → (contenu, type, nom de fichier)."""
    expected = hmac.new(SECRET.encode(), request.content, hashlib.sha256).hexdigest()
    assert hmac.compare_digest(request.headers["X-Signature-256"], f"sha256={expected}")
    header = f"Content-Type: {request.headers['Content-Type']}\r\n\r\n".encode()
    form = BytesParser(policy=policy.HTTP).parsebytes(header + request.content)
    return {
        part.get_param("name", header="content-disposition"): (
            part.get_payload(decode=True),
            part.get_content_type(),
            part.get_filename(),
        )
        for part in form.iter_parts()
    }


def client_answering(
    status_code: int, seen: list[httpx2.Request] | None = None, json_body: object = None
) -> WebhookClient:
    def handle(request: httpx2.Request) -> httpx2.Response:
        if seen is not None:
            seen.append(request)
        return httpx2.Response(status_code, json=json_body)

    return WebhookClient(URL, SECRET, httpx2.Client(transport=httpx2.MockTransport(handle)))


def test_media_message_is_signed_and_readable_by_the_webhook():
    seen: list[httpx2.Request] = []

    client_answering(200, seen).send(MESSAGE, PHOTO)

    fields = webhook_reads(seen[0])
    assert json.loads(fields["message"][0]) == MESSAGE
    assert fields["file"] == (b"\xff\xd8jpeg", "image/jpeg", "photo 1.jpg")


def test_text_message_has_no_file():
    seen: list[httpx2.Request] = []

    client_answering(200, seen).send({**MESSAGE, "type": "text", "text": "bonjour"}, None)

    fields = webhook_reads(seen[0])
    assert json.loads(fields["message"][0])["text"] == "bonjour"
    assert "file" not in fields


@pytest.mark.parametrize(
    ("status_code", "is_accepted", "detail"),
    [
        (200, True, "accepté (200)"),
        (401, False, "signature refusée (401)"),
        (400, False, "message refusé (400)"),
        (413, False, "fichier trop lourd (413)"),
        (500, False, "erreur du webhook (500)"),
    ],
)
def test_webhook_answer_becomes_a_delivery_status(status_code, is_accepted, detail):
    result = client_answering(status_code).send(MESSAGE, PHOTO)

    assert (result.is_accepted, result.detail) == (is_accepted, detail)


def test_unreachable_webhook_is_reported():
    def fail(request: httpx2.Request) -> httpx2.Response:
        raise httpx2.ConnectError("refused", request=request)

    client = WebhookClient(URL, SECRET, httpx2.Client(transport=httpx2.MockTransport(fail)))

    assert client.send(MESSAGE, None).detail == "webhook injoignable"


def test_accepted_media_gives_the_link_written_by_the_webhook():
    link = "gs://demo-chat-media/BA-2026-000301/m-1.jpg"

    result = client_answering(200, json_body={"gcs_uri": link}).send(MESSAGE, PHOTO)

    assert result.gcs_uri == link


@pytest.mark.parametrize("json_body", [None, {"gcs_uri": None}, {"gcs_uri": "https://x"}, ["x"]])
def test_answer_without_valid_link_gives_none(json_body):
    assert client_answering(200, json_body=json_body).send(MESSAGE, PHOTO).gcs_uri is None
