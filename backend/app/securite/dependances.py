"""Utilisateur connecté (jeton JWT de US-01) et contrôle des rôles.

Les routes protégées dépendent de utilisateur_courant (toute personne connectée) ou de
exiger_admin. Sans jeton valide (absent, falsifié ou expiré), elles répondent 401.
"""

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.auth.jetons import JetonInvalide, lire_jeton

_bearer = HTTPBearer(auto_error=False)


def _non_authentifie() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Authentification requise.",
        headers={"WWW-Authenticate": "Bearer"},
    )


def utilisateur_courant(
    identifiants: HTTPAuthorizationCredentials | None = Depends(_bearer),
) -> dict:
    """Utilisateur qui fait l'appel : {"id_utilisateur", "nom_utilisateur", "role"}."""
    if identifiants is None:
        raise _non_authentifie()
    try:
        return lire_jeton(identifiants.credentials)
    except JetonInvalide:
        raise _non_authentifie() from None


def exiger_admin(utilisateur: dict = Depends(utilisateur_courant)) -> dict:
    """Laisse passer uniquement un administrateur (403 pour les autres rôles)."""
    if utilisateur.get("role") != "ADMIN":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Action réservée à l'administrateur.",
        )
    return utilisateur
