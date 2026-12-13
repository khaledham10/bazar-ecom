"""Réglages du chat, lus depuis l'environnement (préfixe CHAT_)."""

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

SERVICE_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="CHAT_", env_file=".env", extra="ignore")

    webhook_url: str = "https://chat-webhook-418465047217.europe-west1.run.app"
    backoffice_url: str = "https://bazar-ecom-delyybhijq-ew.a.run.app"
    gcp_project: str = "metal-calculus-508111-p8"
    shared_secret_name: str = "chat-shared-secret"
    shared_secret: str | None = None
    """Prioritaire sur Secret Manager (variable `CHAT_SHARED_SECRET`)."""
    data_dir: Path = SERVICE_DIR / ".data"

    webhook_timeout_seconds: float = 300
    backoffice_timeout_seconds: float = 10

    def __repr__(self) -> str:
        return f"Settings(webhook_url={self.webhook_url!r}, shared_secret=***)"
