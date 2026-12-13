"""Envoi d'un message signé au webhook (multipart) et lecture du résultat."""

import hashlib
import hmac
import json
import uuid
from dataclasses import dataclass
from http import HTTPStatus
from typing import Protocol

import httpx2

from chat_reclamation.claim import JsonObject
from chat_reclamation.media import Attachment

SIGNATURE_HEADER = "X-Signature-256"

REFUSAL_REASONS = {
    HTTPStatus.UNAUTHORIZED: "signature refusée",
    HTTPStatus.BAD_REQUEST: "message refusé",
    HTTPStatus.METHOD_NOT_ALLOWED: "méthode refusée",
    HTTPStatus.REQUEST_ENTITY_TOO_LARGE: "fichier trop lourd",
}


@dataclass(frozen=True)
class DeliveryResult:
    is_accepted: bool
    detail: str
    gcs_uri: str | None = None
    """Lien du média écrit par le webhook ; absent pour un texte ou un refus."""


class MessageSender(Protocol):
    def send(self, message: JsonObject, attachment: Attachment | None) -> DeliveryResult: ...


def sign(body: bytes, secret: str) -> str:
    return "sha256=" + hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()


def describe_status(status_code: int) -> DeliveryResult:
    if status_code == HTTPStatus.OK:
        return DeliveryResult(is_accepted=True, detail="accepté (200)")
    if status_code >= HTTPStatus.INTERNAL_SERVER_ERROR:
        return DeliveryResult(is_accepted=False, detail=f"erreur du webhook ({status_code})")
    try:
        reason = REFUSAL_REASONS.get(HTTPStatus(status_code), "réponse inattendue")
    except ValueError:
        reason = "réponse inattendue"
    return DeliveryResult(is_accepted=False, detail=f"{reason} ({status_code})")


def multipart_body(message: JsonObject, attachment: Attachment | None) -> tuple[bytes, str]:
    """Corps construit ici, octet par octet : c'est exactement ce qui est signé puis envoyé."""
    boundary = uuid.uuid4().hex
    parts = [
        _part(boundary, 'name="message"', "application/json", _json(message)),
    ]
    if attachment is not None:
        filename = attachment.filename.replace('"', "").replace("\r", "").replace("\n", "")
        disposition = f'name="file"; filename="{filename or "fichier"}"'
        parts.append(_part(boundary, disposition, attachment.mime_type, attachment.content))
    body = b"".join(parts) + f"--{boundary}--\r\n".encode()
    return body, f"multipart/form-data; boundary={boundary}"


def _json(message: JsonObject) -> bytes:
    return json.dumps(message, ensure_ascii=False, separators=(",", ":")).encode()


def _part(boundary: str, disposition: str, content_type: str, content: bytes) -> bytes:
    header = (
        f"--{boundary}\r\nContent-Disposition: form-data; {disposition}\r\n"
        f"Content-Type: {content_type}\r\n\r\n"
    )
    return header.encode() + content + b"\r\n"


class WebhookClient:
    def __init__(self, url: str, secret: str, http: httpx2.Client) -> None:
        self._url = url
        self._secret = secret
        self._http = http

    def send(self, message: JsonObject, attachment: Attachment | None) -> DeliveryResult:
        body, content_type = multipart_body(message, attachment)
        headers = {"Content-Type": content_type, SIGNATURE_HEADER: sign(body, self._secret)}
        try:
            response = self._http.post(self._url, content=body, headers=headers)
        except httpx2.HTTPError:
            return DeliveryResult(is_accepted=False, detail="webhook injoignable")
        result = describe_status(response.status_code)
        if not result.is_accepted:
            return result
        return DeliveryResult(True, result.detail, gcs_uri=_gcs_uri(response))


def _gcs_uri(response: httpx2.Response) -> str | None:
    """Réponse 200 du webhook : `{"gcs_uri": "gs://…" | null}`."""
    try:
        gcs_uri = response.json().get("gcs_uri")
    except (ValueError, AttributeError):
        return None
    return gcs_uri if isinstance(gcs_uri, str) and gcs_uri.startswith("gs://") else None
