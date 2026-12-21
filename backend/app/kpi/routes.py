"""Module kpi : Indicateurs du tableau de bord (US-17, filtres de US-18).

Toutes les routes de ce module exigent un jeton valide et un rôle autorisé (US-02, matrice
dans app/securite/matrice.py), grâce à la dépendance posée sur le routeur.
"""

from datetime import date, datetime

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel
from sqlalchemy import Engine

from app.base_de_donnees import get_moteur
from app.kpi import depot
from app.kpi.depot import FiltresKpi
from app.securite.matrice import exiger_droit

router = APIRouter(
    prefix="/kpi", tags=["kpi"], dependencies=[Depends(exiger_droit("tableau_de_bord"))]
)

MESSAGE_PERIODE_INVALIDE = (
    "Période invalide : la date de fin doit être égale ou postérieure à la date de début."
)


def filtres_kpi(
    debut: date | None = Query(None, description="Premier jour de la période (AAAA-MM-JJ)"),
    fin: date | None = Query(None, description="Dernier jour de la période, inclus (AAAA-MM-JJ)"),
    region: str | None = Query(None, description="Nom de la région"),
    site: str | None = Query(None, description="Code du site"),
    cellule: str | None = Query(None, description="Code de la cellule"),
) -> FiltresKpi:
    """Filtres communs à toutes les routes du tableau de bord ; une période inversée est refusée."""
    if debut and fin and fin < debut:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=MESSAGE_PERIODE_INVALIDE
        )
    return FiltresKpi(
        debut=debut, fin=fin, region=region or None, site=site or None, cellule=cellule or None
    )


class Indicateurs(BaseModel):
    nb_mesures: int
    trafic_total: float | None
    taux_coupure_moyen: float | None
    debit_moyen: float | None
    latence_moyenne: float | None
    disponibilite_moyenne: float | None
    score_qos_moyen: float | None


class ResumeKpi(Indicateurs):
    premiere_mesure: datetime | None
    derniere_mesure: datetime | None
    base_vide: bool  # aucune mesure en base : l'écran invite à importer un premier fichier
    unites: dict[str, str]


class KpiRegion(Indicateurs):
    region: str


@router.get("/resume", response_model=ResumeKpi)
def resume(
    filtres: FiltresKpi = Depends(filtres_kpi), moteur: Engine = Depends(get_moteur)
) -> dict:
    """KPI principaux (trafic total, moyennes des autres indicateurs) selon les filtres."""
    with moteur.connect() as connexion:
        resultat = depot.resume(connexion, filtres)
        resultat["base_vide"] = resultat["nb_mesures"] == 0 and depot.base_vide(connexion)
    resultat["unites"] = depot.UNITES
    return resultat


@router.get("/par-region", response_model=list[KpiRegion])
def par_region(
    filtres: FiltresKpi = Depends(filtres_kpi), moteur: Engine = Depends(get_moteur)
) -> list[dict]:
    """Mêmes KPI, une ligne par région (les unités sont celles de /kpi/resume)."""
    with moteur.connect() as connexion:
        return depot.par_region(connexion, filtres)


class SiteFiltre(BaseModel):
    code_site: str
    nom: str | None
    cellules: list[str]


class RegionFiltre(BaseModel):
    region: str
    sites: list[SiteFiltre]


@router.get("/filtres", response_model=list[RegionFiltre])
def filtres(moteur: Engine = Depends(get_moteur)) -> list[dict]:
    """Valeurs proposées dans les filtres : régions > sites > cellules (liste vide si base vide)."""
    with moteur.connect() as connexion:
        return depot.arborescence(connexion)
