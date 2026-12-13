from pathlib import Path

import pytest
from chat_doubles import RecordingSender, make_service

from chat_reclamation.service import ChatService


@pytest.fixture
def data_dir(tmp_path: Path) -> Path:
    return tmp_path


@pytest.fixture
def sender() -> RecordingSender:
    return RecordingSender()


@pytest.fixture
def service(data_dir: Path, sender: RecordingSender) -> ChatService:
    return make_service(data_dir, sender)
