"""Moteur Oracle partagé par les routes de l'API (une seule instance, créée au premier appel)."""
from functools import lru_cache

from sqlalchemy import Engine

from app.etl.staging import creer_moteur


@lru_cache
def get_moteur() -> Engine:
    """Dépendance FastAPI : remplacée par un faux moteur dans les tests."""
    return creer_moteur()
