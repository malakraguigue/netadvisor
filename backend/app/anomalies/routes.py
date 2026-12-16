"""Module anomalies : Détection des anomalies.

Toutes les routes de ce module exigent un jeton valide et un rôle autorisé (US-02, matrice
dans app/securite/matrice.py), grâce à la dépendance posée sur le routeur.
"""

from fastapi import APIRouter, Depends

from app.securite.matrice import exiger_droit

router = APIRouter(
    prefix="/anomalies", tags=["anomalies"], dependencies=[Depends(exiger_droit("anomalies"))]
)
