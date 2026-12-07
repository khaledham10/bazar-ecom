"""Générateur de données factices reproductibles, et CLI `backoffice-seed`.

Toutes les dates sont calculées à partir d'une date de référence fixe (et non de « maintenant »)
pour que deux générations avec la même graine soient strictement identiques.
"""

import argparse
import random
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta

from faker import Faker
from sqlalchemy import Engine, func, select
from sqlalchemy.orm import Session

from backoffice.db import Base
from backoffice.models import (
    Customer,
    Invoice,
    Order,
    OrderLine,
    OrderStatus,
    Payment,
    PaymentStatus,
    Product,
    Scenario,
    Shipment,
    ShipmentStatus,
)
from backoffice.text import identity_key, normalize

DEFAULT_SEED = 42
REFERENCE_DATE = date(2026, 12, 1)
ANOMALY_RATE = 0.12


@dataclass(frozen=True)
class Profile:
    customers: int
    orders: int
    products: int


PROFILES = {
    "dev": Profile(customers=50, orders=300, products=40),
    "prod": Profile(customers=2_000, orders=20_000, products=300),
}


class AnomalyKind:
    LATE_DELIVERY = "late_delivery"
    LOST_PARCEL = "lost_parcel"
    DEFECTIVE_PRODUCT = "defective_product"
    DOUBLE_CHARGE = "double_charge"
    OVERCHARGE = "overcharge"

    ALL = (LATE_DELIVERY, LOST_PARCEL, DEFECTIVE_PRODUCT, DOUBLE_CHARGE, OVERCHARGE)


CARRIERS = ("Colissimo", "Chronopost", "Mondial Relay", "DPD", "GLS")
PAYMENT_METHODS = ("card", "card", "card", "paypal", "bank_transfer")
PRODUCT_BASES = (
    "Théière en fonte",
    "Lampe de chevet",
    "Plaid en laine",
    "Coussin brodé",
    "Tapis berbère",
    "Panier tressé",
    "Vase en céramique",
    "Miroir rotin",
    "Bougie parfumée",
    "Service à thé",
    "Tajine décoratif",
    "Pouf en cuir",
    "Lanterne en métal",
    "Plateau en bois",
    "Couverture coton",
    "Savon d'Alep",
    "Huile d'argan",
    "Sac en paille",
    "Babouches",
    "Assiette peinte",
)
PRODUCT_VARIANTS = ("naturel", "bleu", "terracotta", "noir", "ivoire", "vert", "ocre", "doré")
PRODUCT_SIZES = ("petit modèle", "modèle moyen", "grand modèle")


def _datetime_on(day: date, rng: random.Random) -> datetime:
    return datetime.combine(day, time(rng.randint(7, 22), rng.randint(0, 59), rng.randint(0, 59)))


def _products(profile: Profile, rng: random.Random) -> list[Product]:
    names = [
        f"{base} {variant}, {size}"
        for base in PRODUCT_BASES
        for variant in PRODUCT_VARIANTS
        for size in PRODUCT_SIZES
    ]
    chosen = rng.sample(names, profile.products)
    return [
        Product(sku=f"SKU-{i:05d}", name=name, price_cents=rng.randint(5, 300) * 100 - 1)
        for i, name in enumerate(chosen, start=1)
    ]


def _customers(profile: Profile, fake: Faker) -> list[Customer]:
    customers = []
    for i in range(1, profile.customers + 1):
        first, last = fake.first_name(), fake.last_name()
        local = normalize(f"{first}.{last}").replace(" ", "-")
        customers.append(
            Customer(
                first_name=first,
                last_name=last,
                email=f"{local}.{i}@{fake.free_email_domain()}",
                phone=fake.phone_number(),
                address=fake.street_address(),
                postal_code=fake.postcode(),
                city=fake.city(),
                search_key=identity_key(first, last),
            )
        )
    return customers


def _shipment(order: Order, placed: date, kind: str | None, rng: random.Random) -> Shipment:
    carrier = rng.choice(CARRIERS)
    tracking = f"{carrier[:2].upper()}{rng.randint(10**9, 10**10 - 1)}"
    shipped = placed + timedelta(days=rng.randint(1, 2))
    expected = shipped + timedelta(days=rng.randint(2, 4))

    if kind in (AnomalyKind.LATE_DELIVERY, AnomalyKind.LOST_PARCEL):
        order.status = OrderStatus.SHIPPED
        return Shipment(
            carrier=carrier,
            tracking_number=tracking,
            status=ShipmentStatus.IN_TRANSIT,
            shipped_at=shipped,
            expected_at=expected,
            delivered_at=None,
        )
    if shipped > REFERENCE_DATE:
        order.status = OrderStatus.PAID
        return Shipment(
            carrier=carrier,
            tracking_number=tracking,
            status=ShipmentStatus.PREPARING,
            shipped_at=None,
            expected_at=expected,
            delivered_at=None,
        )
    if expected > REFERENCE_DATE:
        order.status = OrderStatus.SHIPPED
        return Shipment(
            carrier=carrier,
            tracking_number=tracking,
            status=ShipmentStatus.IN_TRANSIT,
            shipped_at=shipped,
            expected_at=expected,
            delivered_at=None,
        )
    order.status = OrderStatus.DELIVERED
    delivered = expected - timedelta(days=rng.randint(0, 1))
    return Shipment(
        carrier=carrier,
        tracking_number=tracking,
        status=ShipmentStatus.DELIVERED,
        shipped_at=shipped,
        expected_at=expected,
        delivered_at=max(delivered, shipped),
    )


def _placed_day(kind: str | None, rng: random.Random) -> date:
    """Date de commande compatible avec l'anomalie (les faits doivent la rendre observable)."""
    if kind == AnomalyKind.LOST_PARCEL:
        days_ago = rng.randint(25, 60)  # expédié il y a longtemps, jamais livré
    elif kind == AnomalyKind.LATE_DELIVERY:
        days_ago = rng.randint(10, 14)  # date de livraison prévue dépassée de quelques jours
    elif kind is not None:
        days_ago = rng.randint(10, 180)  # déjà livrée
    else:
        days_ago = rng.randint(0, 180)
    return REFERENCE_DATE - timedelta(days=days_ago)


def _payments(total: int, placed_at: datetime, kind: str | None, rng: random.Random) -> list:
    payments = []
    method = rng.choice(PAYMENT_METHODS)
    if kind is None and rng.random() < 0.05:  # bruit réaliste : une tentative refusée
        payments.append(
            Payment(
                method=method, status=PaymentStatus.FAILED, amount_cents=total, paid_at=placed_at
            )
        )
    charged = total + rng.randint(5, 30) * 100 if kind == AnomalyKind.OVERCHARGE else total
    paid_at = placed_at + timedelta(minutes=1)
    payments.append(
        Payment(
            method=method, status=PaymentStatus.SUCCEEDED, amount_cents=charged, paid_at=paid_at
        )
    )
    if kind == AnomalyKind.DOUBLE_CHARGE:
        payments.append(
            Payment(
                method=method,
                status=PaymentStatus.SUCCEEDED,
                amount_cents=charged,
                paid_at=paid_at + timedelta(seconds=rng.randint(5, 90)),
            )
        )
    return payments


def generate(session: Session, profile_name: str = "dev", seed: int = DEFAULT_SEED) -> None:
    """Remplit une base vide avec les données du profil demandé."""
    profile = PROFILES[profile_name]
    rng = random.Random(seed)
    fake = Faker("fr_FR")
    fake.seed_instance(seed)

    products = _products(profile, rng)
    customers = _customers(profile, fake)
    session.add_all(products)
    session.add_all(customers)

    anomaly_count = round(profile.orders * ANOMALY_RATE)
    anomalies = dict.fromkeys(rng.sample(range(profile.orders), anomaly_count))
    for index in anomalies:
        anomalies[index] = rng.choice(AnomalyKind.ALL)

    drafts = []
    for index in range(profile.orders):
        kind = anomalies.get(index)
        placed_at = _datetime_on(_placed_day(kind, rng), rng)
        drafts.append((placed_at, kind, rng.choice(customers)))
    drafts.sort(key=lambda draft: draft[0])  # numéros croissants dans le temps

    for sequence, (placed_at, kind, customer) in enumerate(drafts, start=1):
        order = Order(
            number=f"BA-{placed_at.year}-{sequence:06d}",
            customer=customer,
            status=OrderStatus.PAID,
            placed_at=placed_at,
        )
        for product in rng.sample(products, rng.randint(1, 4)):
            order.lines.append(
                OrderLine(
                    product=product,
                    quantity=rng.randint(1, 3),
                    unit_price_cents=product.price_cents,
                )
            )
        total = sum(line.quantity * line.unit_price_cents for line in order.lines)
        order.invoice = Invoice(
            number=f"FA-{placed_at.year}-{sequence:06d}", issued_at=placed_at, total_cents=total
        )
        order.shipments.append(_shipment(order, placed_at.date(), kind, rng))
        order.payments.extend(_payments(total, placed_at, kind, rng))
        session.add(order)
        if kind is not None:
            session.add(Scenario(order=order, kind=kind))

    session.commit()


def reset(engine: Engine) -> None:
    """Supprime toutes les tables (données et actions comprises) puis les recrée vides."""
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Génère les données factices du back-office.")
    parser.add_argument("--profile", choices=sorted(PROFILES), default="dev")
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    parser.add_argument("--reset", action="store_true", help="efface la base avant de générer")
    args = parser.parse_args(argv)

    from backoffice.db import SessionLocal, engine

    if args.reset:
        reset(engine)
    else:
        Base.metadata.create_all(engine)
    with SessionLocal() as session:
        if session.scalar(select(func.count()).select_from(Order)):
            parser.error("la base contient déjà des données : relancez avec --reset")
        generate(session, args.profile, args.seed)
        orders = session.scalar(select(func.count()).select_from(Order))
        customers = session.scalar(select(func.count()).select_from(Customer))
    print(f"Profil {args.profile} (graine {args.seed}) : {customers} clients, {orders} commandes.")
