"""Utilisateur connecté et contrôle des rôles, à brancher sur le JWT de la connexion (US-01).

TODO US-01 : remplacer utilisateur_courant par la lecture et la vérification du jeton JWT
(en-tête « Authorization: Bearer ... »). Les routes n'ont rien à changer : elles dépendent
seulement de exiger_admin.

En attendant, la route est fermée par défaut (401). Pour essayer l'API en local, sans connexion,
lancer l'API avec NETADVISOR_AUTH_DEV=1 : l'appelant est alors considéré comme l'administrateur
de départ. Ne jamais activer ce mode ailleurs que sur son poste.
"""
import os

from fastapi import Depends, HTTPException, status


def utilisateur_courant() -> dict:
    """Utilisateur qui fait l'appel : {"id_utilisateur", "nom_utilisateur", "role"}."""
    if os.environ.get("NETADVISOR_AUTH_DEV") == "1":
        return {"id_utilisateur": 1, "nom_utilisateur": "admin", "role": "ADMIN"}
    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Authentification requise.",
        headers={"WWW-Authenticate": "Bearer"},
    )


def exiger_admin(utilisateur: dict = Depends(utilisateur_courant)) -> dict:
    """Laisse passer uniquement un administrateur (403 pour les autres rôles)."""
    if utilisateur.get("role") != "ADMIN":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Action réservée à l'administrateur.",
        )
    return utilisateur
