"""Persistance des réclamations et de leurs messages (Firestore).

Structure : `claims/{n° de commande}` puis `claims/{n° de commande}/messages/{id du message}`.
Aucun fichier n'est stocké : un média accepté est désigné par son lien `gs://` (webhook).
"""

from dataclasses import dataclass, replace
from datetime import UTC, datetime, timedelta
from typing import Any, Protocol

from google.cloud import firestore

CLAIMS = "claims"
MESSAGES = "messages"
RETENTION = timedelta(days=365)
"""Durée de vie d'un message : la politique TTL de Firestore supprime après `expire_at`."""


@dataclass(frozen=True)
class Claim:
    order_id: str
    customer_name: str


@dataclass(frozen=True)
class StoredMessage:
    id: str
    order_id: str
    sent_at: int
    content: dict[str, Any]
    is_accepted: bool | None
    status_detail: str
    mime_type: str | None = None
    filename: str | None = None
    gcs_uri: str | None = None

    @property
    def is_media(self) -> bool:
        return self.mime_type is not None


@dataclass(frozen=True)
class Delivery:
    is_accepted: bool
    detail: str
    gcs_uri: str | None = None


class ClaimStore(Protocol):
    def save_claim(self, claim: Claim) -> None: ...

    def get_claim(self, order_id: str) -> Claim | None: ...

    def list_claims(self) -> list[Claim]: ...

    def add_message(self, message: StoredMessage) -> None: ...

    def record_delivery(
        self, order_id: str, message_id: str, delivery: Delivery
    ) -> StoredMessage: ...

    def get_message(self, order_id: str, message_id: str) -> StoredMessage | None: ...

    def list_messages(self, order_id: str) -> list[StoredMessage]: ...

    def clear_messages(self, order_id: str) -> None: ...


def apply_delivery(message: StoredMessage, delivery: Delivery) -> StoredMessage:
    """Un renvoi accepté sans lien (texte) ne doit pas effacer un lien déjà connu."""
    return replace(
        message,
        is_accepted=delivery.is_accepted,
        status_detail=delivery.detail,
        gcs_uri=delivery.gcs_uri or message.gcs_uri,
    )


def to_document(message: StoredMessage, now: datetime) -> dict[str, Any]:
    document = {key: value for key, value in vars(message).items() if key != "id"}
    return {**document, "created_at": now, "expire_at": now + RETENTION}


def from_document(message_id: str, document: dict[str, Any]) -> StoredMessage:
    return StoredMessage(
        id=message_id,
        order_id=document["order_id"],
        sent_at=document["sent_at"],
        content=document["content"],
        is_accepted=document.get("is_accepted"),
        status_detail=document["status_detail"],
        mime_type=document.get("mime_type"),
        filename=document.get("filename"),
        gcs_uri=document.get("gcs_uri"),
    )


class FirestoreStore:
    def __init__(self, client: firestore.Client) -> None:
        self._claims = client.collection(CLAIMS)

    def save_claim(self, claim: Claim) -> None:
        document = self._claims.document(claim.order_id)
        document.set({"customer_name": claim.customer_name}, merge=True)
        if "created_at" not in (document.get().to_dict() or {}):
            document.set({"created_at": firestore.SERVER_TIMESTAMP}, merge=True)

    def get_claim(self, order_id: str) -> Claim | None:
        snapshot = self._claims.document(order_id).get()
        return _claim(snapshot.id, snapshot.to_dict()) if snapshot.exists else None

    def list_claims(self) -> list[Claim]:
        snapshots = self._claims.order_by("created_at").stream()
        return [_claim(snapshot.id, snapshot.to_dict() or {}) for snapshot in snapshots]

    def add_message(self, message: StoredMessage) -> None:
        self._message_ref(message.order_id, message.id).set(to_document(message, _now()))

    def record_delivery(self, order_id: str, message_id: str, delivery: Delivery) -> StoredMessage:
        stored = self.get_message(order_id, message_id)
        if stored is None:
            raise LookupError(f"Aucun message {message_id}")
        updated = apply_delivery(stored, delivery)
        self._message_ref(order_id, message_id).update(
            {
                "is_accepted": updated.is_accepted,
                "status_detail": updated.status_detail,
                "gcs_uri": updated.gcs_uri,
            }
        )
        return updated

    def get_message(self, order_id: str, message_id: str) -> StoredMessage | None:
        snapshot = self._message_ref(order_id, message_id).get()
        return from_document(snapshot.id, snapshot.to_dict() or {}) if snapshot.exists else None

    def list_messages(self, order_id: str) -> list[StoredMessage]:
        # Tri en mémoire : une conversation est courte, et deux tris Firestore exigeraient un index.
        messages = self._claims.document(order_id).collection(MESSAGES)
        documents = [(snapshot.id, snapshot.to_dict() or {}) for snapshot in messages.stream()]
        documents.sort(key=lambda item: (item[1]["sent_at"], item[1]["created_at"]))
        return [from_document(message_id, document) for message_id, document in documents]

    def clear_messages(self, order_id: str) -> None:
        messages = self._claims.document(order_id).collection(MESSAGES)
        for snapshot in messages.stream():
            snapshot.reference.delete()

    def _message_ref(self, order_id: str, message_id: str) -> Any:
        return self._claims.document(order_id).collection(MESSAGES).document(message_id)


def _claim(order_id: str, document: dict[str, Any]) -> Claim:
    return Claim(order_id=order_id, customer_name=document["customer_name"])


def _now() -> datetime:
    return datetime.now(UTC)
