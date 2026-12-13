"""Persistance locale (SQLite) des réclamations, messages et médias."""

from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import JSON, Boolean, ForeignKey, Integer, String, create_engine, delete, select
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker


class Base(DeclarativeBase):
    pass


class ClaimRow(Base):
    __tablename__ = "claims"

    order_id: Mapped[str] = mapped_column(String(20), primary_key=True)
    customer_name: Mapped[str] = mapped_column(String(200))
    created_at: Mapped[datetime] = mapped_column(default=lambda: datetime.now(UTC))


class MessageRow(Base):
    __tablename__ = "messages"

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    order_id: Mapped[str] = mapped_column(ForeignKey("claims.order_id"), index=True)
    sent_at: Mapped[int] = mapped_column(Integer)
    content: Mapped[dict[str, Any]] = mapped_column(JSON)
    is_accepted: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    status_detail: Mapped[str] = mapped_column(String(100), default="envoi en cours")
    mime_type: Mapped[str | None] = mapped_column(String(150), nullable=True)
    filename: Mapped[str | None] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(default=lambda: datetime.now(UTC))


@dataclass(frozen=True)
class Claim:
    order_id: str
    customer_name: str


@dataclass(frozen=True)
class StoredMessage:
    id: str
    order_id: str
    sent_at: int
    content: dict[str, Any]
    is_accepted: bool | None
    status_detail: str
    mime_type: str | None = None
    filename: str | None = None

    @property
    def has_media(self) -> bool:
        return self.mime_type is not None


class Store:
    def __init__(self, database_url: str) -> None:
        connect_args = {"check_same_thread": False} if database_url.startswith("sqlite") else {}
        engine = create_engine(database_url, connect_args=connect_args)
        Base.metadata.create_all(engine)
        self._sessions = sessionmaker(bind=engine, expire_on_commit=False)

    @contextmanager
    def _session(self) -> Iterator[Session]:
        with self._sessions.begin() as session:
            yield session

    def save_claim(self, claim: Claim) -> None:
        with self._session() as session:
            row = session.get(ClaimRow, claim.order_id)
            if row is None:
                session.add(ClaimRow(order_id=claim.order_id, customer_name=claim.customer_name))
            else:
                row.customer_name = claim.customer_name

    def get_claim(self, order_id: str) -> Claim | None:
        with self._session() as session:
            row = session.get(ClaimRow, order_id)
            return None if row is None else _claim(row)

    def list_claims(self) -> list[Claim]:
        with self._session() as session:
            rows = session.scalars(select(ClaimRow).order_by(ClaimRow.created_at))
            return [_claim(row) for row in rows]

    def add_message(self, message: StoredMessage) -> None:
        with self._session() as session:
            session.add(MessageRow(**vars(message)))

    def record_delivery(self, message_id: str, is_accepted: bool, detail: str) -> StoredMessage:
        with self._session() as session:
            row = session.get_one(MessageRow, message_id)
            row.is_accepted = is_accepted
            row.status_detail = detail
            return _message(row)

    def get_message(self, message_id: str) -> StoredMessage | None:
        with self._session() as session:
            row = session.get(MessageRow, message_id)
            return None if row is None else _message(row)

    def list_messages(self, order_id: str) -> list[StoredMessage]:
        with self._session() as session:
            query = select(MessageRow).where(MessageRow.order_id == order_id)
            rows = session.scalars(query.order_by(MessageRow.sent_at, MessageRow.created_at))
            return [_message(row) for row in rows]

    def clear_messages(self, order_id: str) -> list[str]:
        """Supprime les messages d'une réclamation et renvoie ceux qui portaient un média."""
        with self._session() as session:
            with_media = select(MessageRow.id).where(
                MessageRow.order_id == order_id, MessageRow.mime_type.is_not(None)
            )
            media_ids = list(session.scalars(with_media))
            session.execute(delete(MessageRow).where(MessageRow.order_id == order_id))
            return media_ids


def _claim(row: ClaimRow) -> Claim:
    return Claim(order_id=row.order_id, customer_name=row.customer_name)


def _message(row: MessageRow) -> StoredMessage:
    return StoredMessage(
        id=row.id,
        order_id=row.order_id,
        sent_at=row.sent_at,
        content=row.content,
        is_accepted=row.is_accepted,
        status_detail=row.status_detail,
        mime_type=row.mime_type,
        filename=row.filename,
    )
