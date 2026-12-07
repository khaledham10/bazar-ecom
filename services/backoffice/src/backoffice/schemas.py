"""Contrat de l'API (Pydantic). Champs en anglais, montants en euros.

Ce module ne connaît pas la table `scenarios` : l'anomalie d'une commande ne peut pas sortir
de l'API, puisque seuls les champs déclarés ici sont sérialisés.
"""

from datetime import date, datetime
from decimal import Decimal
from typing import Annotated

from pydantic import BaseModel, Field, PlainSerializer

from backoffice import models

Euros = Annotated[Decimal, PlainSerializer(float, return_type=float, when_used="json")]


def euros(cents: int) -> Decimal:
    return Decimal(cents) / 100


class CustomerOut(BaseModel):
    id: int
    first_name: str
    last_name: str
    email: str
    phone: str
    address: str
    postal_code: str
    city: str

    @classmethod
    def build(cls, customer: models.Customer) -> "CustomerOut":
        return cls.model_validate(customer, from_attributes=True)


class OrderLineOut(BaseModel):
    sku: str
    product_name: str
    quantity: int
    unit_price: Euros
    total: Euros


class InvoiceOut(BaseModel):
    number: str
    issued_at: datetime
    total: Euros


class ShipmentOut(BaseModel):
    carrier: str
    tracking_number: str
    status: str
    shipped_at: date | None
    expected_at: date
    delivered_at: date | None
    is_reshipment: bool


class PaymentOut(BaseModel):
    method: str
    status: str
    amount: Euros
    paid_at: datetime


class RefundOut(BaseModel):
    id: int
    amount: Euros
    created_at: datetime


class CreditNoteOut(BaseModel):
    id: int
    customer_id: int
    amount: Euros
    created_at: datetime


class ActionOut(BaseModel):
    type: str
    reason: str
    amount: Euros | None
    created_at: datetime


class OrderOut(BaseModel):
    number: str
    status: str
    placed_at: datetime
    customer: CustomerOut
    lines: list[OrderLineOut]
    invoice: InvoiceOut
    shipments: list[ShipmentOut]
    payments: list[PaymentOut]
    refunds: list[RefundOut]
    credit_notes: list[CreditNoteOut]
    actions: list[ActionOut]
    paid_total: Euros
    refunded_total: Euros

    @classmethod
    def build(cls, order: models.Order) -> "OrderOut":
        return cls(
            number=order.number,
            status=order.status,
            placed_at=order.placed_at,
            customer=CustomerOut.build(order.customer),
            lines=[
                OrderLineOut(
                    sku=line.product.sku,
                    product_name=line.product.name,
                    quantity=line.quantity,
                    unit_price=euros(line.unit_price_cents),
                    total=euros(line.quantity * line.unit_price_cents),
                )
                for line in order.lines
            ],
            invoice=InvoiceOut(
                number=order.invoice.number,
                issued_at=order.invoice.issued_at,
                total=euros(order.invoice.total_cents),
            ),
            shipments=[
                ShipmentOut.model_validate(s, from_attributes=True) for s in order.shipments
            ],
            payments=[
                PaymentOut(
                    method=p.method,
                    status=p.status,
                    amount=euros(p.amount_cents),
                    paid_at=p.paid_at,
                )
                for p in order.payments
            ],
            refunds=[
                RefundOut(id=r.id, amount=euros(r.amount_cents), created_at=r.created_at)
                for r in order.refunds
            ],
            credit_notes=[
                CreditNoteOut(
                    id=c.id,
                    customer_id=c.customer_id,
                    amount=euros(c.amount_cents),
                    created_at=c.created_at,
                )
                for c in order.credit_notes
            ],
            actions=[
                ActionOut(
                    type=a.type,
                    reason=a.reason,
                    amount=None if a.amount_cents is None else euros(a.amount_cents),
                    created_at=a.created_at,
                )
                for a in order.actions
            ],
            paid_total=euros(order.paid_cents),
            refunded_total=euros(order.refunded_cents),
        )


class OrderSummaryOut(BaseModel):
    number: str
    status: str
    placed_at: datetime
    total: Euros

    @classmethod
    def build(cls, order: models.Order) -> "OrderSummaryOut":
        return cls(
            number=order.number,
            status=order.status,
            placed_at=order.placed_at,
            total=euros(order.invoice.total_cents),
        )


class OrderPage(BaseModel):
    items: list[OrderSummaryOut]
    total: int = Field(description="Nombre total de commandes du client")
    page: int
    size: int


class ErrorOut(BaseModel):
    detail: str
