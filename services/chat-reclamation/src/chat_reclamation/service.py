"""Cas d'usage du chat : ouvrir une réclamation, envoyer, renvoyer, vider."""

import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from chat_reclamation.backoffice_client import Customer, OrderDirectory, OrderSummary
from chat_reclamation.claim import JsonObject, claim_message, normalize_order_id
from chat_reclamation.media import Attachment, MediaKind, MediaStore, check_media
from chat_reclamation.store import Claim, Store, StoredMessage
from chat_reclamation.webhook_client import MessageSender

Clock = Callable[[], int]
"""Date d'envoi en millisecondes : deux messages de la même seconde restent ordonnés."""


class OrderNotFoundError(LookupError):
    """Le numéro de commande n'existe pas dans le back-office."""


class ClaimNotFoundError(LookupError):
    """Aucune réclamation ouverte pour cette commande."""


class MessageNotFoundError(LookupError):
    """Aucun message avec cet identifiant."""


@dataclass(frozen=True)
class MediaUpload:
    kind: MediaKind
    attachment: Attachment
    caption: str | None = None
    is_voice: bool = False


class ChatService:
    def __init__(
        self,
        store: Store,
        media_store: MediaStore,
        sender: MessageSender,
        orders: OrderDirectory,
        clock: Clock = lambda: int(time.time() * 1000),
    ) -> None:
        self._store = store
        self._media_store = media_store
        self._sender = sender
        self._orders = orders
        self._clock = clock

    def open_claim(self, raw_order_id: str) -> Claim:
        """Ouvre (ou rouvre) la réclamation d'une commande vérifiée dans le back-office."""
        order_id = normalize_order_id(raw_order_id)
        order = self._orders.find_order(order_id)
        if order is None:
            raise OrderNotFoundError(f"Commande {order_id} introuvable : vérifiez le numéro")
        claim = Claim(order_id=order.number, customer_name=order.customer_name)
        self._store.save_claim(claim)
        return claim

    def find_customers(self, first_name: str, last_name: str) -> list[Customer]:
        return self._orders.search_customers(first_name.strip(), last_name.strip())

    def customer_orders(self, customer_id: int) -> list[OrderSummary]:
        return self._orders.customer_orders(customer_id)

    def claims(self) -> list[Claim]:
        return self._store.list_claims()

    def messages(self, order_id: str) -> list[StoredMessage]:
        self._claim(order_id)
        return self._store.list_messages(order_id)

    def send_text(self, order_id: str, text: str) -> StoredMessage:
        self._claim(order_id)
        return self._send_new(claim_message(order_id, "text", self._clock(), text.strip()))

    def send_media(self, order_id: str, upload: MediaUpload) -> StoredMessage:
        self._claim(order_id)
        check_media(upload.kind, upload.attachment)
        message = claim_message(
            order_id,
            upload.kind,
            self._clock(),
            upload.caption,
            voice=upload.is_voice and upload.kind == MediaKind.AUDIO,
        )
        self._media_store.save(message["id"], upload.attachment.content)
        return self._send_new(message, upload.attachment)

    def resend(self, message_id: str) -> StoredMessage:
        """Retransmet le message tel qu'envoyé la première fois : même identifiant, même date."""
        message = self._message(message_id)
        attachment = self._attachment(message)
        result = self._sender.send(message.content, attachment)
        return self._store.record_delivery(message.id, result.is_accepted, result.detail)

    def media_file(self, message_id: str) -> tuple[Path, str]:
        message = self._message(message_id)
        if not message.has_media:
            raise MessageNotFoundError(f"Le message {message_id} n'a pas de média")
        return self._media_store.path(message_id), message.mime_type or ""

    def clear(self, order_id: str) -> None:
        self._claim(order_id)
        for message_id in self._store.clear_messages(order_id):
            self._media_store.delete(message_id)

    def _send_new(self, message: JsonObject, attachment: Attachment | None = None) -> StoredMessage:
        stored = StoredMessage(
            id=message["id"],
            order_id=message["order_id"],
            sent_at=message["sent_at"],
            content=message,
            is_accepted=None,
            status_detail="envoi en cours",
            mime_type=attachment.mime_type if attachment else None,
            filename=attachment.filename if attachment else None,
        )
        self._store.add_message(stored)
        result = self._sender.send(message, attachment)
        return self._store.record_delivery(stored.id, result.is_accepted, result.detail)

    def _attachment(self, message: StoredMessage) -> Attachment | None:
        if not message.has_media:
            return None
        return Attachment(
            content=self._media_store.read(message.id),
            mime_type=message.mime_type or "",
            filename=message.filename or "",
        )

    def _message(self, message_id: str) -> StoredMessage:
        message = self._store.get_message(message_id)
        if message is None:
            raise MessageNotFoundError(f"Aucun message {message_id}")
        return message

    def _claim(self, order_id: str) -> Claim:
        claim = self._store.get_claim(order_id)
        if claim is None:
            raise ClaimNotFoundError(f"Aucune réclamation pour la commande {order_id}")
        return claim
