"""Doublures de test du chat (nom de module unique dans le monorepo)."""

from collections.abc import Iterator
from dataclasses import replace

from chat_reclamation.backoffice_client import (
    BackofficeUnavailableError,
    Customer,
    Order,
    OrderSummary,
)
from chat_reclamation.claim import JsonObject
from chat_reclamation.media import Attachment, MediaUnavailableError
from chat_reclamation.service import ChatService
from chat_reclamation.store import Claim, Delivery, StoredMessage, apply_delivery
from chat_reclamation.webhook_client import DeliveryResult

FIXED_TIMESTAMP = 1765540000000
BUCKET = "demo-chat-media"
ORDER_ID = "BA-2026-000301"
OTHER_ORDER_ID = "BA-2026-000302"
CUSTOMER = Customer(id=7, first_name="Yasmine", last_name="Benali", city="Lyon")
CUSTOMER_ORDERS = [
    OrderSummary(ORDER_ID, "delivered", "2026-11-10T21:05:50", 89.9),
    OrderSummary(OTHER_ORDER_ID, "shipped", "2026-11-21T19:40:21", 12.5),
]


class RecordingSender:
    """Faux webhook : garde chaque envoi ; accepté, il « écrit » le fichier comme dans GCS."""

    def __init__(self) -> None:
        self.sent: list[tuple[JsonObject, Attachment | None]] = []
        self.objects: dict[str, bytes] = {}
        self.result = DeliveryResult(is_accepted=True, detail="accepté (200)")

    def send(self, message: JsonObject, attachment: Attachment | None) -> DeliveryResult:
        self.sent.append((message, attachment))
        if not self.result.is_accepted or attachment is None:
            return self.result
        gcs_uri = f"gs://{BUCKET}/{message['order_id']}/{message['id']}"
        self.objects[gcs_uri] = attachment.content
        return replace(self.result, gcs_uri=gcs_uri)

    @property
    def last_message(self) -> JsonObject:
        return self.sent[-1][0]

    @property
    def last_attachment(self) -> Attachment | None:
        return self.sent[-1][1]


class FakeBackoffice:
    def __init__(self, *, is_down: bool = False) -> None:
        self._is_down = is_down

    def _check(self) -> None:
        if self._is_down:
            raise BackofficeUnavailableError("back-office injoignable")

    def find_order(self, number: str) -> Order | None:
        self._check()
        known = {order.number for order in CUSTOMER_ORDERS}
        return Order(number, CUSTOMER.full_name) if number in known else None

    def search_customers(self, first_name: str, last_name: str) -> list[Customer]:
        self._check()
        matches = (first_name.lower(), last_name.lower()) == ("yasmine", "benali")
        return [CUSTOMER] if matches else []

    def customer_orders(self, customer_id: int) -> list[OrderSummary]:
        self._check()
        return CUSTOMER_ORDERS if customer_id == CUSTOMER.id else []


class InMemoryStore:
    """Même contrat que `FirestoreStore`, en mémoire ; partagé, il simule un redémarrage."""

    def __init__(self) -> None:
        self.claims: dict[str, Claim] = {}
        self.messages: dict[tuple[str, str], StoredMessage] = {}

    def save_claim(self, claim: Claim) -> None:
        self.claims[claim.order_id] = claim

    def get_claim(self, order_id: str) -> Claim | None:
        return self.claims.get(order_id)

    def list_claims(self) -> list[Claim]:
        return list(self.claims.values())

    def add_message(self, message: StoredMessage) -> None:
        self.messages[(message.order_id, message.id)] = message

    def record_delivery(self, order_id: str, message_id: str, delivery: Delivery) -> StoredMessage:
        updated = apply_delivery(self.messages[(order_id, message_id)], delivery)
        self.messages[(order_id, message_id)] = updated
        return updated

    def get_message(self, order_id: str, message_id: str) -> StoredMessage | None:
        return self.messages.get((order_id, message_id))

    def list_messages(self, order_id: str) -> list[StoredMessage]:
        found = [m for (order, _), m in self.messages.items() if order == order_id]
        return sorted(found, key=lambda message: message.sent_at)

    def clear_messages(self, order_id: str) -> None:
        for key in [key for key in self.messages if key[0] == order_id]:
            del self.messages[key]


class FakeMediaReader:
    """Lit les objets « écrits » par le faux webhook."""

    def __init__(self, sender: RecordingSender) -> None:
        self._sender = sender

    def read(self, gcs_uri: str) -> Iterator[bytes]:
        if gcs_uri not in self._sender.objects:
            raise MediaUnavailableError(gcs_uri)
        return iter([self._sender.objects[gcs_uri]])


def make_service(
    store: InMemoryStore, sender: RecordingSender, backoffice: FakeBackoffice | None = None
) -> ChatService:
    return ChatService(
        store=store,
        media=FakeMediaReader(sender),
        sender=sender,
        orders=backoffice or FakeBackoffice(),
        clock=lambda: FIXED_TIMESTAMP,
    )
