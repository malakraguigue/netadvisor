"""Consultation et suivi des recommandations (US-27 à US-29)."""

from typing import Literal
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import Engine

from app.base_de_donnees import get_moteur
from app.securite.matrice import exiger_droit
from app.securite.dependances import utilisateur_courant
from app.recommandations import depot

router = APIRouter(
    prefix="/recommandations",
    tags=["recommandations"],
    dependencies=[Depends(exiger_droit("recommandations"))]
)

Statut = Literal["A_TRAITER", "EN_COURS", "TRAITEE"]
Priorite = Literal["HAUTE", "MOYENNE", "BASSE"]


class ModificationStatut(BaseModel):
    statut: Statut


class Recommandation(BaseModel):
    id_reco: int
    id_anomalie: int
    id_regle: int
    statut: Statut
    id_utilisateur: int | None
    date_maj: object
    cause_probable: str
    action_recommandee: str
    priorite: Priorite
    indicateur: str
    gravite: str
    valeur_observee: float
    type_detection: str
    date_detection: object
    code_cellule: str
    code_site: str


@router.post("/generer")
def generer(moteur: Engine = Depends(get_moteur)):
    with moteur.begin() as c:
        return {"nombre_cree": depot.generer(c)}


@router.get("", response_model=list[Recommandation])
def consulter(
    statut: Statut | None = None,
    priorite: Priorite | None = None,
    moteur: Engine = Depends(get_moteur)
):
    with moteur.connect() as c:
        return depot.lister(c, statut, priorite)


@router.patch(
    "/{id_reco}/statut",
    response_model=Recommandation
)
def changer_statut(
    id_reco: int,
    donnees: ModificationStatut,
    utilisateur: dict = Depends(utilisateur_courant),
    moteur: Engine = Depends(get_moteur)
):
    with moteur.begin() as c:
        resultat = depot.modifier(
            c,
            id_reco,
            donnees.statut,
            utilisateur["id_utilisateur"]
        )

        if resultat is None:
            raise HTTPException(
                status_code=404,
                detail="Recommandation introuvable."
            )

        return resultat