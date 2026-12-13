import httpx2
import pytest

from chat_reclamation.backoffice_client import BackofficeClient, BackofficeUnavailableError

CUSTOMER_ROW = {
    "id": 7,
    "first_name": "Yasmine",
    "last_name": "Benali",
    "email": "y@b.fr",
    "phone": "06 12 34 56 78",
    "address": "1 rue X",
    "postal_code": "69001",
    "city": "Lyon",
}
ORDER_ROW = {"number": "BA-2026-000301", "status": "delivered", "placed_at": "2026-11-10T21:05:50"}


def backoffice(routes: dict[str, tuple[int, object]]) -> BackofficeClient:
    def handle(request: httpx2.Request) -> httpx2.Response:
        status_code, body = routes.get(request.url.path, (404, {"detail": "introuvable"}))
        return httpx2.Response(status_code, json=body)

    return BackofficeClient(
        "https://bo.test", httpx2.Client(transport=httpx2.MockTransport(handle))
    )


def test_known_order_is_found_with_its_customer():
    client = backoffice({"/orders/BA-2026-000301": (200, {**ORDER_ROW, "customer": CUSTOMER_ROW})})

    order = client.find_order("BA-2026-000301")

    assert (order.number, order.customer_name) == ("BA-2026-000301", "Yasmine Benali")


def test_unknown_order_is_none():
    assert backoffice({}).find_order("BA-2026-999999") is None


def test_customers_and_their_orders_are_listed():
    client = backoffice(
        {
            "/customers/search": (200, [CUSTOMER_ROW]),
            "/customers/7/orders": (200, {"items": [{**ORDER_ROW, "total": 89.9}], "total": 1}),
        }
    )

    [customer] = client.search_customers("Yasmine", "Benali")
    [order] = client.customer_orders(customer.id)

    assert (customer.full_name, customer.city) == ("Yasmine Benali", "Lyon")
    assert (order.number, order.total) == ("BA-2026-000301", 89.9)


@pytest.mark.parametrize(
    ("path", "call"),
    [
        ("/orders/BA-2026-000301", lambda c: c.find_order("BA-2026-000301")),
        ("/customers/search", lambda c: c.search_customers("Yasmine", "Benali")),
        ("/customers/7/orders", lambda c: c.customer_orders(7)),
    ],
)
def test_failing_backoffice_is_reported(path, call):
    with pytest.raises(BackofficeUnavailableError):
        call(backoffice({path: (503, {})}))
