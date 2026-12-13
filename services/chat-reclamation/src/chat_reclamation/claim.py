"""Message de réclamation, au format attendu par le webhook (champ `message`)."""

import re
import uuid
from typing import Any

JsonObject = dict[str, Any]

ORDER_ID = re.compile(r"BA-\d{4}-\d{6}")


class InvalidOrderNumberError(ValueError):
    """Le numéro saisi n'a pas le format d'un numéro de commande."""


def normalize_order_id(raw: str) -> str:
    order_id = raw.strip().upper()
    if not ORDER_ID.fullmatch(order_id):
        raise InvalidOrderNumberError(f"N° de commande attendu au format BA-AAAA-NNNNNN : {raw!r}")
    return order_id


def new_message_id() -> str:
    return uuid.uuid4().hex


def claim_message(
    order_id: str,
    message_type: str,
    sent_at: int,
    text: str | None = None,
    *,
    voice: bool = False,
) -> JsonObject:
    message: JsonObject = {
        "id": new_message_id(),
        "sent_at": sent_at,
        "order_id": order_id,
        "type": message_type,
    }
    if text:
        message["text"] = text
    if voice:
        message["voice"] = True
    return message
