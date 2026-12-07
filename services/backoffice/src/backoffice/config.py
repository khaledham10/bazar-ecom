from datetime import date

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="BACKOFFICE_", env_file=".env", extra="ignore")

    database_url: str = "sqlite:///./backoffice.db"
    # Au-delà de ce montant, un remboursement exige la validation d'un humain.
    plafond_remboursement_auto_centimes: int = 15_000
    # Date « aujourd'hui » des données simulées : les données restent identiques d'un run à l'autre.
    date_reference: date = date(2026, 12, 7)
    graine: int = 42


settings = Settings()
