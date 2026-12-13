"""Doublures de test du chat (nom de module unique dans le monorepo)."""

from pathlib import Path

from chat_reclamation.backoffice_client import (
    BackofficeUnavailableError,
    Customer,
    Order,
    OrderSummary,
)
from chat_reclamation.claim import JsonObject
from chat_reclamation.media import Attachment, MediaStore
from chat_reclamation.service import ChatService
from chat_reclamation.store import Store
from chat_reclamation.webhook_client import DeliveryResult

FIXED_TIMESTAMP = 1765540000000
ORDER_ID = "BA-2026-000301"
OTHER_ORDER_ID = "BA-2026-000302"
CUSTOMER = Customer(id=7, first_name="Yasmine", last_name="Benali", city="Lyon")
CUSTOMER_ORDERS = [
    OrderSummary(ORDER_ID, "delivered", "2026-11-10T21:05:50", 89.9),
    OrderSummary(OTHER_ORDER_ID, "shipped", "2026-11-21T19:40:21", 12.5),
]


class RecordingSender:
    """Faux webhook : garde chaque envoi et renvoie le résultat demandé."""

    def __init__(self) -> None:
        self.sent: list[tuple[JsonObject, Attachment | None]] = []
        self.result = DeliveryResult(is_accepted=True, detail="accepté (200)")

    def send(self, message: JsonObject, attachment: Attachment | None) -> DeliveryResult:
        self.sent.append((message, attachment))
        return self.result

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


def make_service(
    data_dir: Path, sender: RecordingSender, backoffice: FakeBackoffice | None = None
) -> ChatService:
    return ChatService(
        store=Store(f"sqlite:///{data_dir / 'chat.db'}"),
        media_store=MediaStore(data_dir / "media"),
        sender=sender,
        orders=backoffice or FakeBackoffice(),
        clock=lambda: FIXED_TIMESTAMP,
    )
