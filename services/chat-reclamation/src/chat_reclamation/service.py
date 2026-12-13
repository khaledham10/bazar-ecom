"""Cas d'usage du chat : ouvrir une réclamation, envoyer, renvoyer, vider."""

import time
from collections.abc import Callable, Iterator
from dataclasses import dataclass

from chat_reclamation.backoffice_client import Customer, OrderDirectory, OrderSummary
from chat_reclamation.claim import JsonObject, claim_message, normalize_order_id
from chat_reclamation.media import (
    Attachment,
    MediaKind,
    MediaReader,
    MediaUnavailableError,
    check_media,
)
from chat_reclamation.store import Claim, ClaimStore, Delivery, StoredMessage
from chat_reclamation.webhook_client import DeliveryResult, MessageSender

Clock = Callable[[], int]
"""Date d'envoi en millisecondes : deux messages de la même seconde restent ordonnés."""


class OrderNotFoundError(LookupError):
    """Le numéro de commande n'existe pas dans le back-office."""


class ClaimNotFoundError(LookupError):
    """Aucune réclamation ouverte pour cette commande."""


class MessageNotFoundError(LookupError):
    """Aucun message avec cet identifiant."""


class MediaResendError(ValueError):
    """Aucune copie des fichiers : un média refusé doit être joint de nouveau."""


@dataclass(frozen=True)
class MediaUpload:
    kind: MediaKind
    attachment: Attachment
    caption: str | None = None
    is_voice: bool = False


class ChatService:
    def __init__(
        self,
        store: ClaimStore,
        media: MediaReader,
        sender: MessageSender,
        orders: OrderDirectory,
        clock: Clock = lambda: int(time.time() * 1000),
    ) -> None:
        self._store = store
        self._media = media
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
        return self._send_new(message, upload.attachment)

    def resend(self, order_id: str, message_id: str) -> StoredMessage:
        """Retransmet un texte tel qu'envoyé la première fois : même identifiant, même date."""
        message = self._message(order_id, message_id)
        if message.is_media:
            raise MediaResendError(
                "Joignez de nouveau le fichier : il n'est pas conservé par le chat"
            )
        result = self._sender.send(message.content, None)
        return self._store.record_delivery(order_id, message.id, _delivery(result))

    def media(self, order_id: str, message_id: str) -> tuple[Iterator[bytes], str]:
        """Contenu d'un média accepté, lu dans le bucket du webhook, et son type MIME."""
        message = self._message(order_id, message_id)
        if message.gcs_uri is None:
            raise MediaUnavailableError(f"Le message {message_id} n'a pas de média enregistré")
        return self._media.read(message.gcs_uri), message.mime_type or "application/octet-stream"

    def clear(self, order_id: str) -> None:
        """Efface le fil ; les médias restent dans Cloud Storage (supprimés après 1 an)."""
        self._claim(order_id)
        self._store.clear_messages(order_id)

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
        return self._store.record_delivery(stored.order_id, stored.id, _delivery(result))

    def _message(self, order_id: str, message_id: str) -> StoredMessage:
        message = self._store.get_message(order_id, message_id)
        if message is None:
            raise MessageNotFoundError(f"Aucun message {message_id}")
        return message

    def _claim(self, order_id: str) -> Claim:
        claim = self._store.get_claim(order_id)
        if claim is None:
            raise ClaimNotFoundError(f"Aucune réclamation pour la commande {order_id}")
        return claim


def _delivery(result: DeliveryResult) -> Delivery:
    return Delivery(result.is_accepted, result.detail, result.gcs_uri)
