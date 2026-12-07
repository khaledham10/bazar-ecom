from sqlalchemy import inspect

from backoffice import models  # noqa: F401  (enregistre les tables)
from backoffice.db import Base, make_engine
from backoffice.text import identity_key, normalize


def test_creation_des_tables_sur_base_vide() -> None:
    engine = make_engine("sqlite://")
    Base.metadata.create_all(engine)
    tables = set(inspect(engine).get_table_names())
    assert tables == {
        "customers",
        "products",
        "orders",
        "order_lines",
        "invoices",
        "shipments",
        "payments",
        "refunds",
        "credit_notes",
        "action_logs",
        "scenarios",
    }


def test_normalisation_sans_accents_ni_casse() -> None:
    assert normalize("Hélène Dupré") == "helene dupre"
    assert normalize("  ÉLODIE   Lefèvre ") == "elodie lefevre"
    assert identity_key("Hélène", "Dupré") == "helene dupre"
