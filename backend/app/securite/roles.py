"""Contrôle du rôle de l'utilisateur connecté (import US-06 ; réutilisable par US-02)."""

from fastapi import Depends, HTTPException, status

from app.securite.dependances import utilisateur_courant


def exiger_roles(*roles: str):
    """Dépendance qui laisse passer seulement les rôles donnés (403 pour les autres).

    Exemple : Depends(exiger_roles("ANALYSTE", "ADMIN")). Renvoie l'utilisateur connecté.
    """

    def verifier(utilisateur: dict = Depends(utilisateur_courant)) -> dict:
        if utilisateur.get("role") not in roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Votre rôle ne permet pas cette action.",
            )
        return utilisateur

    return verifier
