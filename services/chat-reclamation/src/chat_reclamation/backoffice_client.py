"""Lecture du back-office : vérifier une commande, retrouver un client et ses commandes."""

from dataclasses import dataclass
from http import HTTPStatus
from typing import Any, Protocol

import httpx2

ORDERS_PAGE_SIZE = 100


class BackofficeUnavailableError(RuntimeError):
    """Le back-office ne répond pas ou répond par une erreur."""


@dataclass(frozen=True)
class Customer:
    id: int
    first_name: str
    last_name: str
    city: str

    @property
    def full_name(self) -> str:
        return f"{self.first_name} {self.last_name}"


@dataclass(frozen=True)
class OrderSummary:
    number: str
    status: str
    placed_at: str
    total: float


@dataclass(frozen=True)
class Order:
    number: str
    customer_name: str


class OrderDirectory(Protocol):
    def find_order(self, number: str) -> Order | None: ...

    def search_customers(self, first_name: str, last_name: str) -> list[Customer]: ...

    def customer_orders(self, customer_id: int) -> list[OrderSummary]: ...


class BackofficeClient:
    def __init__(self, base_url: str, http: httpx2.Client) -> None:
        self._base_url = base_url.rstrip("/")
        self._http = http

    def find_order(self, number: str) -> Order | None:
        row = self._get(f"/orders/{number}", allow_not_found=True)
        if row is None:
            return None
        customer = row["customer"]
        return Order(row["number"], f"{customer['first_name']} {customer['last_name']}")

    def search_customers(self, first_name: str, last_name: str) -> list[Customer]:
        rows = self._get(
            "/customers/search", params={"first_name": first_name, "last_name": last_name}
        )
        return [Customer(r["id"], r["first_name"], r["last_name"], r["city"]) for r in rows]

    def customer_orders(self, customer_id: int) -> list[OrderSummary]:
        page = self._get(f"/customers/{customer_id}/orders", params={"size": ORDERS_PAGE_SIZE})
        return [
            OrderSummary(o["number"], o["status"], o["placed_at"], float(o["total"]))
            for o in page["items"]
        ]

    def _get(
        self, path: str, *, params: dict[str, Any] | None = None, allow_not_found: bool = False
    ) -> Any:
        try:
            response = self._http.get(f"{self._base_url}{path}", params=params)
            if allow_not_found and response.status_code == HTTPStatus.NOT_FOUND:
                return None
            response.raise_for_status()
            return response.json()
        except (httpx2.HTTPError, ValueError) as error:
            raise BackofficeUnavailableError("back-office injoignable") from error
