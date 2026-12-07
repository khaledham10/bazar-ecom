from sqlalchemy import Engine, func, select
from sqlalchemy.orm import Session

from backoffice.db import Base
from backoffice.models import (
    ActionLog,
    ActionType,
    Customer,
    Order,
    PaymentStatus,
    Scenario,
)
from backoffice.seed import ANOMALY_RATE, PROFILES, AnomalyKind, generate, reset

from .conftest import memory_engine


def _dump(engine: Engine) -> dict[str, list[tuple]]:
    """Contenu complet de toutes les tables, pour comparer deux bases."""
    with engine.connect() as conn:
        return {
            table.name: [tuple(row) for row in conn.execute(table.select().order_by(*table.c))]
            for table in Base.metadata.sorted_tables
        }


def test_toute_commande_est_complete(session: Session) -> None:
    for order in session.scalars(select(Order)):
        assert order.customer is not None
        assert order.lines
        assert order.invoice is not None
        assert order.payments
        assert order.number.startswith("BA-")


def test_facture_egale_somme_des_lignes(session: Session) -> None:
    for order in session.scalars(select(Order)):
        lines_total = sum(line.quantity * line.unit_price_cents for line in order.lines)
        assert order.invoice.total_cents == lines_total


def test_volumes_du_profil_dev(session: Session) -> None:
    assert session.scalar(select(func.count()).select_from(Customer)) == PROFILES["dev"].customers
    assert session.scalar(select(func.count()).select_from(Order)) == PROFILES["dev"].orders


def test_deux_generations_identiques() -> None:
    first, second = memory_engine(), memory_engine()
    for engine in (first, second):
        with Session(engine) as session:
            generate(session, "dev")
    assert _dump(first) == _dump(second)


def test_proportion_d_anomalies(session: Session) -> None:
    orders = session.scalar(select(func.count()).select_from(Order))
    anomalies = session.scalar(select(func.count()).select_from(Scenario))
    assert 0.10 <= anomalies / orders <= 0.15
    assert round(orders * ANOMALY_RATE) == anomalies


def test_double_prelevement_observable(session: Session) -> None:
    scenarios = session.scalars(select(Scenario).where(Scenario.kind == AnomalyKind.DOUBLE_CHARGE))
    found = 0
    for scenario in scenarios:
        succeeded = [
            p.amount_cents for p in scenario.order.payments if p.status == PaymentStatus.SUCCEEDED
        ]
        assert len(succeeded) == 2
        assert succeeded[0] == succeeded[1]
        found += 1
    assert found > 0


def test_reset_efface_les_actions_et_regenere_a_l_identique(engine: Engine) -> None:
    fresh = memory_engine()
    with Session(fresh) as session:
        generate(session, "dev")

    with Session(engine) as session:
        order = session.scalars(select(Order)).first()
        session.add(
            ActionLog(
                order_id=order.id,
                type=ActionType.REFUND,
                reason="test",
                amount_cents=100,
                created_at=order.placed_at,
            )
        )
        session.commit()
    assert _dump(engine) != _dump(fresh)

    reset(engine)
    with Session(engine) as session:
        generate(session, "dev")
    assert _dump(engine) == _dump(fresh)
