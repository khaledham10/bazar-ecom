"""Lecture du secret partagé avec le webhook : variable d'environnement, sinon Secret Manager."""

import base64
import subprocess
from collections.abc import Callable

import httpx2

from chat_reclamation.config import Settings

SECRET_MANAGER_URL = "https://secretmanager.googleapis.com/v1"
GCLOUD_TIMEOUT_SECONDS = 20

TokenProvider = Callable[[], str]


class SharedSecretUnavailableError(RuntimeError):
    """Le secret partagé n'a pas pu être lu : le chat ne peut pas signer ses messages."""


def gcloud_access_token() -> str:
    """Jeton de l'utilisateur connecté à `gcloud`, sans dépendre des identifiants ADC."""
    try:
        completed = subprocess.run(
            ["gcloud", "auth", "print-access-token"],
            capture_output=True,
            text=True,
            check=True,
            timeout=GCLOUD_TIMEOUT_SECONDS,
        )
    except (OSError, subprocess.SubprocessError) as error:
        raise SharedSecretUnavailableError("gcloud indisponible ou non connecté") from error
    return completed.stdout.strip()


def load_shared_secret(
    settings: Settings,
    http: httpx2.Client,
    token_provider: TokenProvider = gcloud_access_token,
) -> str:
    if settings.shared_secret:
        return settings.shared_secret
    url = (
        f"{SECRET_MANAGER_URL}/projects/{settings.gcp_project}"
        f"/secrets/{settings.shared_secret_name}/versions/latest:access"
    )
    try:
        response = http.get(url, headers={"Authorization": f"Bearer {token_provider()}"})
        response.raise_for_status()
        encoded = response.json()["payload"]["data"]
    except (httpx2.HTTPError, KeyError, ValueError) as error:
        raise SharedSecretUnavailableError(
            f"Lecture de {settings.shared_secret_name} dans Secret Manager impossible"
        ) from error
    return base64.b64decode(encoded).decode()
