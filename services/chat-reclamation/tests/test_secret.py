import base64

import httpx2
import pytest

from chat_reclamation.config import Settings
from chat_reclamation.secret import SharedSecretUnavailableError, load_shared_secret


def secret_manager_answering(status_code: int, value: str = "") -> httpx2.Client:
    def handle(request: httpx2.Request) -> httpx2.Response:
        assert request.headers["Authorization"] == "Bearer test-token"
        assert request.url.path.endswith("/secrets/chat-shared-secret/versions/latest:access")
        payload = {"payload": {"data": base64.b64encode(value.encode()).decode()}}
        return httpx2.Response(status_code, json=payload)

    return httpx2.Client(transport=httpx2.MockTransport(handle))


def test_environment_value_takes_priority():
    settings = Settings(shared_secret="from-env")

    assert load_shared_secret(settings, secret_manager_answering(500)) == "from-env"


def test_secret_is_read_from_secret_manager():
    http = secret_manager_answering(200, "from-secret-manager")

    secret = load_shared_secret(Settings(shared_secret=None), http, lambda: "test-token")

    assert secret == "from-secret-manager"


def test_secret_manager_failure_is_explicit():
    http = secret_manager_answering(403)

    with pytest.raises(SharedSecretUnavailableError):
        load_shared_secret(Settings(shared_secret=None), http, lambda: "test-token")
