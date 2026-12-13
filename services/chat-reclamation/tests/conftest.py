import pytest
from chat_doubles import InMemoryStore, RecordingSender, make_service

from chat_reclamation.service import ChatService


@pytest.fixture
def store() -> InMemoryStore:
    return InMemoryStore()


@pytest.fixture
def sender() -> RecordingSender:
    return RecordingSender()


@pytest.fixture
def service(store: InMemoryStore, sender: RecordingSender) -> ChatService:
    return make_service(store, sender)
