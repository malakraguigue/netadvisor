"""Réglages de l'API lus depuis les variables d'environnement (.env).

Aucune valeur sensible n'est écrite dans le code : tout vient du fichier .env
(à la racine du dépôt ou dans backend/), qui n'est jamais versionné.
Les réglages Oracle sont lus par app.etl.staging.creer_moteur.
"""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=("../.env", ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # API
    cors_origins: str = "http://localhost:5173"

    # JWT (connexion, US-01). Durée de session sans activité : 30 minutes.
    jwt_secret: str = ""
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 30

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
