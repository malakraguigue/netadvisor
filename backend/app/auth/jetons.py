"""Jetons JWT de session : création et vérification (US-01).

Le jeton contient l'identifiant du compte et son rôle. Il expire après JWT_EXPIRE_MINUTES
(30 minutes par défaut) : le front le renouvelle tant que l'utilisateur est actif, donc la session
se ferme après 30 minutes d'inactivité.
"""

from datetime import UTC, datetime, timedelta

import jwt

from app.core.config import get_settings


class JetonInvalide(Exception):
    """Jeton absent, falsifié ou expiré."""


def _secret() -> str:
    secret = get_settings().jwt_secret
    if not secret:
        raise RuntimeError("JWT_SECRET est vide : le définir dans .env (voir .env.example).")
    return secret


def creer_jeton(id_utilisateur: int, nom_utilisateur: str, role: str) -> str:
    """Jeton signé, valable JWT_EXPIRE_MINUTES à partir de maintenant."""
    reglages = get_settings()
    maintenant = datetime.now(UTC)
    contenu = {
        "sub": str(id_utilisateur),
        "nom": nom_utilisateur,
        "role": role,
        "iat": maintenant,
        "exp": maintenant + timedelta(minutes=reglages.jwt_expire_minutes),
    }
    return jwt.encode(contenu, _secret(), algorithm=reglages.jwt_algorithm)


def lire_jeton(jeton: str) -> dict:
    """Utilisateur contenu dans le jeton : {"id_utilisateur", "nom_utilisateur", "role"}."""
    try:
        contenu = jwt.decode(
            jeton,
            _secret(),
            algorithms=[get_settings().jwt_algorithm],
            options={"require": ["sub", "role", "exp"]},
        )
        return {
            "id_utilisateur": int(contenu["sub"]),
            "nom_utilisateur": contenu.get("nom", ""),
            "role": contenu["role"],
        }
    except (jwt.InvalidTokenError, ValueError) as erreur:
        raise JetonInvalide(str(erreur)) from erreur


def duree_session_secondes() -> int:
    return get_settings().jwt_expire_minutes * 60
