"""Module anomalies : Détection des anomalies.

Toutes les routes de ce module exigent un jeton valide et un rôle autorisé (US-02, matrice
dans app/securite/matrice.py), grâce à la dépendance posée sur le routeur.

- POST /anomalies/detection/{id_import} (US-23) : relance la détection des dépassements de seuils
  sur les mesures d'un import. Elle tourne déjà toute seule après chaque import ; cette route sert
  si elle a échoué. Réservée à ceux qui importent (analyste et administrateur).
- GET /anomalies : anomalies actives (US-26) classées par gravité (US-25) : critique, puis
  moyenne, puis faible, puis de la mesure la plus récente à la plus ancienne. Filtres facultatifs :
  gravité, indicateur, type de détection, période, région, site, cellule (les mêmes que le tableau
  de bord) ; résultat par pages, avec le nombre d'anomalies de chaque gravité.
- GET /anomalies/nombre-actives (US-26) : nombre d'anomalies actives, pour le badge du menu.
"""

from datetime import datetime
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel
from sqlalchemy import Engine

from app.anomalies import depot
from app.anomalies.detection import detecter_import
from app.base_de_donnees import get_moteur
from app.kpi.depot import FiltresKpi
from app.kpi.routes import filtres_kpi
from app.securite.matrice import exiger_droit
from app.seuils.regles import GRAVITES

MESSAGE_IMPORT_INTROUVABLE = "Import introuvable."
TAILLE_PAGE = 50  # anomalies par page, par défaut
TAILLE_PAGE_MAX = 200

Gravite = Literal["CRITIQUE", "MOYENNE", "FAIBLE"]
Statut = Literal["ACTIVE", "RESOLUE"]
Indicateur = Literal["TAUX_COUPURE", "DEBIT", "LATENCE", "DISPONIBILITE", "TRAFIC"]
TypeDetection = Literal["SEUIL", "HISTORIQUE"]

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
    compteurs: Compteurs  # selon les filtres, sauf la gravité (nombres des boutons de filtre)
    anomalies: list[Anomalie]  # la page demandée
    total: int  # anomalies correspondant à tous les filtres, gravité comprise
    page: int
    taille: int
    nb_pages: int


class NombreActives(BaseModel):
    nombre: int


@router.get("", response_model=ListeAnomalies)
def lister(
    gravite: Gravite | None = None,
    statut: Statut = "ACTIVE",
    indicateur: Indicateur | None = None,
    type_detection: TypeDetection | None = None,
    lieu_et_periode: FiltresKpi = Depends(filtres_kpi),
    page: int = Query(1, ge=1),
    taille: int = Query(TAILLE_PAGE, ge=1, le=TAILLE_PAGE_MAX),
    moteur: Engine = Depends(get_moteur),
):
    criteres = depot.CriteresAnomalies(
        statut=statut,
        gravite=gravite,
        indicateur=indicateur,
        type_detection=type_detection,
        lieu_et_periode=lieu_et_periode,
    )
    with moteur.connect() as connexion:
        nombres = depot.compter_par_gravite(connexion, criteres)
        anomalies = depot.lister_anomalies(connexion, criteres, (page - 1) * taille, taille)
    compteurs = {g: nombres.get(g, 0) for g in GRAVITES}
    compteurs["total"] = sum(compteurs.values())
    total = compteurs[gravite] if gravite else compteurs["total"]
    return {
        "compteurs": compteurs,
        "anomalies": anomalies,
        "total": total,
        "page": page,
        "taille": taille,
        "nb_pages": max(1, -(-total // taille)),
    }


@router.get("/nombre-actives", response_model=NombreActives)
def nombre_actives(moteur: Engine = Depends(get_moteur)):
    with moteur.connect() as connexion:
        return {"nombre": depot.nombre_actives(connexion)}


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
