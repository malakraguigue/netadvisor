"""Module anomalies : Détection des anomalies.

Toutes les routes de ce module exigent un jeton valide et un rôle autorisé (US-02, matrice
dans app/securite/matrice.py), grâce à la dépendance posée sur le routeur.

- POST /anomalies/detection/{id_import} (US-23) : relance la détection des dépassements de seuils
  sur les mesures d'un import. Elle tourne déjà toute seule après chaque import ; cette route sert
  si elle a échoué. Réservée à ceux qui importent (analyste et administrateur).
- GET /anomalies (US-25) : anomalies classées par gravité (critique, puis moyenne, puis faible),
  puis de la mesure la plus récente à la plus ancienne ; filtre facultatif par gravité, et nombre
  d'anomalies de chaque gravité pour les boutons de filtre.
"""

from datetime import datetime
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy import Engine

from app.anomalies import depot
from app.anomalies.detection import detecter_import
from app.base_de_donnees import get_moteur
from app.securite.matrice import exiger_droit
from app.seuils.regles import GRAVITES

MESSAGE_IMPORT_INTROUVABLE = "Import introuvable."
LIMITE = 500  # anomalies renvoyées au plus, les plus graves d'abord

Gravite = Literal["CRITIQUE", "MOYENNE", "FAIBLE"]
Statut = Literal["ACTIVE", "RESOLUE"]

router = APIRouter(
    prefix="/anomalies", tags=["anomalies"], dependencies=[Depends(exiger_droit("anomalies"))]
)


class Anomalie(BaseModel):
    id_anomalie: int
    indicateur: str
    type_detection: str
    gravite: Gravite
    statut: Statut
    valeur_observee: float
    valeur_reference: float | None
    operateur: str | None  # opérateur du seuil dépassé (détection par seuil)
    date_detection: datetime
    date_mesure: datetime
    code_cellule: str
    code_site: str
    region: str
    cause_probable: str | None  # première recommandation générée (US-27), s'il y en a une
    action_recommandee: str | None


class Compteurs(BaseModel):
    CRITIQUE: int
    MOYENNE: int
    FAIBLE: int
    total: int


class ListeAnomalies(BaseModel):
    compteurs: Compteurs  # pour le statut demandé, toutes gravités confondues
    anomalies: list[Anomalie]
    limite: int


@router.get("", response_model=ListeAnomalies)
def lister(
    gravite: Gravite | None = None,
    statut: Statut = "ACTIVE",
    moteur: Engine = Depends(get_moteur),
):
    with moteur.connect() as connexion:
        nombres = depot.compter_par_gravite(connexion, statut)
        anomalies = depot.lister_anomalies(connexion, statut, gravite, LIMITE)
    compteurs = {g: nombres.get(g, 0) for g in GRAVITES}
    return {
        "compteurs": {**compteurs, "total": sum(compteurs.values())},
        "anomalies": anomalies,
        "limite": LIMITE,
    }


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
