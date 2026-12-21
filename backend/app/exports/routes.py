"""Export des données traitées en CSV (US-09).

- GET /exports/filtres : régions, sites et cellules, pour les listes de l'écran.
- GET /exports/donnees.csv : mesures filtrées (période, région, site, cellule), en fichier CSV.

Réservé à l'analyste et à l'administrateur, comme la page « Import et export » (US-02).
"""
from datetime import date, datetime

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from pydantic import BaseModel
from sqlalchemy import Engine

from app.base_de_donnees import get_moteur
from app.exports import depot
from app.exports.fichier import mesures_en_csv, nom_du_fichier
from app.securite.matrice import exiger_droit

LIGNES_MAX = 100_000  # RG-EXP-04

router = APIRouter(prefix="/exports", tags=["exports"], dependencies=[Depends(exiger_droit("imports"))])


class Site(BaseModel):
    code: str
    region: str


class Cellule(BaseModel):
    code: str
    site: str


class ValeursDesFiltres(BaseModel):
    regions: list[str]
    sites: list[Site]
    cellules: list[Cellule]


def _texte(valeur: str | None) -> str | None:
    """Filtre texte : les espaces autour sont ignorés, et un filtre vide ne filtre rien."""
    return (valeur or "").strip() or None


@router.get("/filtres", response_model=ValeursDesFiltres)
def filtres(moteur: Engine = Depends(get_moteur)) -> dict:
    """Régions, sites (avec leur région) et cellules (avec leur site) présents dans la base."""
    with moteur.connect() as connexion:
        return depot.lister_filtres(connexion)


@router.get("/donnees.csv")
def exporter_donnees(
    date_debut: date | None = Query(None, description="Premier jour inclus (AAAA-MM-JJ)"),
    date_fin: date | None = Query(None, description="Dernier jour inclus (AAAA-MM-JJ)"),
    region: str | None = Query(None, description="Nom de la région"),
    site: str | None = Query(None, description="Code du site"),
    cellule: str | None = Query(None, description="Code de la cellule"),
    moteur: Engine = Depends(get_moteur),
) -> Response:
    """Fichier CSV des mesures filtrées (RG-EXP-01 à 04 et 06).

    404 si aucune mesure ne correspond (aucun fichier vide n'est créé), 422 au-delà de 100 000 lignes.
    """
    if date_debut and date_fin and date_debut > date_fin:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="La date de début doit être antérieure ou égale à la date de fin.",
        )
    choix = depot.Filtres(date_debut, date_fin, _texte(region), _texte(site), _texte(cellule))

    # Une ligne de plus que la limite suffit à savoir si elle est dépassée, sans compter tout
    with moteur.connect() as connexion:
        mesures = depot.lister_mesures(connexion, choix, LIGNES_MAX + 1)

    if not mesures:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Aucune donnée ne correspond aux filtres : il n'y a rien à exporter.",
        )
    if len(mesures) > LIGNES_MAX:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=(
                "L'export dépasse 100 000 lignes. Affinez les filtres "
                "(période, région, site ou cellule) puis relancez l'export."
            ),
        )

    nom = nom_du_fichier(datetime.now())
    return Response(
        content=mesures_en_csv(mesures),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{nom}"'},
    )
