"""Module kpi : Indicateurs du tableau de bord (US-17), filtres (US-18), courbes (US-19) et
variation des mesures (US-14).

Toutes les routes de ce module exigent un jeton valide et un rôle autorisé (US-02, matrice
dans app/securite/matrice.py), grâce à la dépendance posée sur le routeur.
"""

from datetime import date, datetime
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel
from sqlalchemy import Engine

from app.base_de_donnees import get_moteur
from app.exports.depot import Filtres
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


class PointKpi(Indicateurs):
    instant: datetime  # début de l'heure, du jour ou de la semaine (lundi)


class EvolutionKpi(BaseModel):
    granularite: Literal["heure", "jour", "semaine"]
    unites: dict[str, str]
    points: list[PointKpi]


@router.get("/evolution", response_model=EvolutionKpi)
def evolution(
    filtres: FiltresKpi = Depends(filtres_kpi),
    granularite: Literal["heure", "jour", "semaine"] | None = Query(
        None, description="Imposée ; sinon choisie selon la durée de la période"
    ),
    moteur: Engine = Depends(get_moteur),
) -> dict:
    """Courbes des KPI dans le temps (US-19), avec les mêmes filtres que le résumé.

    Sans granularité imposée, règle RG-DSH-02 sur la période du filtre (bornes incluses) :
    3 jours ou moins : horaire si les données sont horaires, sinon journalier ;
    4 à 90 jours : journalier ; plus de 90 jours : hebdomadaire.
    Une borne absente est remplacée par la date de la première ou dernière mesure filtrée.
    """
    with moteur.connect() as connexion:
        if granularite is None:
            debut, fin = filtres.debut, filtres.fin
            if debut is None or fin is None:
                premiere, derniere = depot.etendue(connexion, filtres)
                debut = debut or (premiere.date() if premiere else None)
                fin = fin or (derniere.date() if derniere else None)
            jours = depot.duree_jours(debut, fin)
            horaires = (
                jours is not None
                and jours <= depot.JOURS_MAX_HORAIRE
                and depot.donnees_horaires(connexion, filtres)
            )
            granularite = depot.choisir_granularite(jours, horaires)
        points = depot.evolution(connexion, filtres, granularite)
    return {"granularite": granularite, "unites": depot.UNITES, "points": points}


class VariationMesure(BaseModel):
    date_mesure: datetime
    cellule: str
    site: str
    region: str
    valeur: float | None
    valeur_precedente: float | None
    variation: float | None  # en %, vide pour la première mesure de la cellule


class Variations(BaseModel):
    indicateur: str
    unite: str  # unité de la variation (%), pas celle de l'indicateur
    mesures: list[VariationMesure]


def _texte(valeur: str | None) -> str | None:
    """Filtre texte : les espaces autour sont ignorés, et un filtre vide ne filtre rien."""
    return (valeur or "").strip() or None


@router.get("/variations", response_model=Variations)
def variations(
    indicateur: Literal["trafic", "taux_coupure", "debit", "latence", "disponibilite"] = Query(
        ..., description="Indicateur dont on veut la variation"
    ),
    date_debut: date | None = Query(None, description="Premier jour inclus (AAAA-MM-JJ)"),
    date_fin: date | None = Query(None, description="Dernier jour inclus (AAAA-MM-JJ)"),
    region: str | None = Query(None, description="Nom de la région"),
    site: str | None = Query(None, description="Code du site"),
    cellule: str | None = Query(None, description="Code de la cellule"),
    moteur: Engine = Depends(get_moteur),
) -> dict:
    """Variation en % de chaque mesure par rapport à la mesure précédente de la même cellule
    (RG-KPI-03), calculée à la lecture et jamais enregistrée (RG-ETL-11).

    Mêmes filtres que l'export des données (US-09). Mesures triées par cellule puis par date.
    """
    if date_debut and date_fin and date_fin < date_debut:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=MESSAGE_PERIODE_INVALIDE
        )
    filtres = Filtres(date_debut, date_fin, _texte(region), _texte(site), _texte(cellule))
    with moteur.connect() as connexion:
        mesures = depot.variations(connexion, filtres, indicateur)
    return {"indicateur": indicateur, "unite": "%", "mesures": mesures}
