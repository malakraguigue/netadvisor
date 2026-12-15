"""Connexion à Oracle avec SQLAlchemy et le pilote python-oracledb (mode thin)."""

from functools import lru_cache

from sqlalchemy import Engine, create_engine, text
from sqlalchemy.orm import sessionmaker

from app.core.config import get_settings


@lru_cache
def get_engine() -> Engine:
    settings = get_settings()
    return create_engine(
        "oracle+oracledb://@",
        connect_args={
            "user": settings.oracle_user,
            "password": settings.oracle_password,
            "dsn": settings.oracle_dsn,
        },
        pool_pre_ping=True,
    )


def get_session():
    """Dépendance FastAPI : ouvre une session et la ferme après la requête."""
    session = sessionmaker(bind=get_engine())()
    try:
        yield session
    finally:
        session.close()


def verifier_base() -> bool:
    """Renvoie True si Oracle répond à SELECT 1 FROM DUAL, False sinon."""
    if not get_settings().oracle_configured:
        return False
    try:
        with get_engine().connect() as conn:
            conn.execute(text("SELECT 1 FROM DUAL"))
        return True
    except Exception:
        return False
