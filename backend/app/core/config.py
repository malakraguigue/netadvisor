"""Configuration lue depuis les variables d'environnement (.env).

Aucune valeur sensible n'est écrite dans le code : tout vient du fichier .env
(à la racine du dépôt ou dans backend/), qui n'est jamais versionné.
"""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=("../.env", ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Oracle
    oracle_user: str = ""
    oracle_password: str = ""
    oracle_dsn: str = "localhost:1521/FREEPDB1"

    # API
    cors_origins: str = "http://localhost:5173"

    # JWT (utilisé à partir de US-01)
    jwt_secret: str = ""
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 60

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def oracle_configured(self) -> bool:
        return bool(self.oracle_user and self.oracle_password and self.oracle_dsn)


@lru_cache
def get_settings() -> Settings:
    return Settings()
