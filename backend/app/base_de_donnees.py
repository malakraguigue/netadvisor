"""Moteur Oracle partagé par les routes de l'API (une seule instance, créée au premier appel)."""
from functools import lru_cache

from sqlalchemy import Engine, text

from app.etl.staging import creer_moteur


@lru_cache
def get_moteur() -> Engine:
    """Dépendance FastAPI : remplacée par un faux moteur dans les tests."""
    return creer_moteur()


def verifier_base() -> bool:
    """Route /health : True si Oracle répond à SELECT 1 FROM DUAL, False sinon."""
    try:
        with get_moteur().connect() as connexion:
            connexion.execute(text("SELECT 1 FROM DUAL"))
        return True
    except Exception:
        return False
