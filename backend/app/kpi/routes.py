"""Module kpi : Indicateurs du tableau de bord.

Toutes les routes de ce module exigent un jeton valide et un rôle autorisé (US-02, matrice
dans app/securite/matrice.py), grâce à la dépendance posée sur le routeur.
"""

from fastapi import APIRouter, Depends

from app.securite.matrice import exiger_droit

router = APIRouter(
    prefix="/kpi", tags=["kpi"], dependencies=[Depends(exiger_droit("tableau_de_bord"))]
)
