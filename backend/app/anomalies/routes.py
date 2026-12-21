"""Module anomalies : Détection des anomalies.

Toutes les routes de ce module exigent un jeton valide et un rôle autorisé (US-02, matrice
dans app/securite/matrice.py), grâce à la dépendance posée sur le routeur.

- POST /anomalies/detection/{id_import} (US-23) : relance la détection des dépassements de seuils
  sur les mesures d'un import. Elle tourne déjà toute seule après chaque import ; cette route sert
  si elle a échoué. Réservée à ceux qui importent (analyste et administrateur).
"""

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy import Engine

from app.anomalies.detection import detecter_import
from app.base_de_donnees import get_moteur
from app.securite.matrice import exiger_droit

MESSAGE_IMPORT_INTROUVABLE = "Import introuvable."

router = APIRouter(
    prefix="/anomalies", tags=["anomalies"], dependencies=[Depends(exiger_droit("anomalies"))]
)


class ResultatDetection(BaseModel):
    id_import: int
    nb_creees: int
    nb_modifiees: int
    nb_resolues: int


@router.post(
    "/detection/{id_import}",
    response_model=ResultatDetection,
    dependencies=[Depends(exiger_droit("imports"))],
)
def relancer_detection(id_import: int, moteur: Engine = Depends(get_moteur)):
    with moteur.begin() as connexion:
        resultat = detecter_import(connexion, id_import)
    if resultat is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, MESSAGE_IMPORT_INTROUVABLE)
    return resultat
