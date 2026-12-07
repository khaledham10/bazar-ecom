import pytest
from fastapi.testclient import TestClient
from sqlalchemy import event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backoffice.db import Base, get_session, make_engine
from backoffice.main import app
from backoffice.seed import charger


@pytest.fixture(scope="session")
def engine():
    eng = make_engine("sqlite://")
    eng.pool = StaticPool(eng.pool._creator)  # une seule connexion : la base en mémoire survit

    # pysqlite gère mal BEGIN et les SAVEPOINT : on les émet nous-mêmes, pour que chaque test
    # tourne dans une transaction annulée à la fin (recette de la documentation SQLAlchemy).
    @event.listens_for(eng, "connect")
    def _sans_autobegin(dbapi_conn, _record):
        dbapi_conn.isolation_level = None

    @event.listens_for(eng, "begin")
    def _begin(conn):
        conn.exec_driver_sql("BEGIN")

    Base.metadata.create_all(eng)
    with sessionmaker(bind=eng)() as session:
        charger(session)
    return eng


@pytest.fixture()
def session(engine):
    connexion = engine.connect()
    transaction = connexion.begin()
    s = sessionmaker(bind=connexion, join_transaction_mode="create_savepoint")()
    yield s
    s.close()
    transaction.rollback()
    connexion.close()


@pytest.fixture()
def client(session):
    app.dependency_overrides[get_session] = lambda: session
    yield TestClient(app)
    app.dependency_overrides.clear()
