"""Historique des imports et rapport de qualité (US-16 / SCRUM-33), en lecture.

Accès : analyste, responsable technique et administrateur (fonction « historique_imports » de
la matrice des droits, app/securite/matrice.py). L'import lui-même reste réservé à l'analyste et
à l'administrateur (routes_envoi.py).
"""
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from pydantic import BaseModel
from sqlalchemy import Engine

from app.base_de_donnees import get_moteur
from app.imports import depot
from app.imports.rapport import construire_rapport, rapport_en_csv
from app.securite.matrice import exiger_droit

router = APIRouter(
    prefix="/imports",
    tags=["imports"],
    dependencies=[Depends(exiger_droit("historique_imports"))],
)


class Controle(BaseModel):
    applicable: bool
    lignes_lues: int
    chargees_rejetees_doublons: int
    coherent: bool | None
    nb_lignes_non_chargees: int


class RapportImport(BaseModel):
    id_import: int
    nom_fichier: str
    date_import: datetime
    statut: str
    libelle_statut: str
    importe_par: str
    nb_lignes_lues: int
    nb_lignes_chargees: int
    nb_lignes_rejetees: int
    nb_lignes_corrigees: int
    nb_doublons: int
    nb_valeurs_manquantes: int
    colonnes_ignorees: str | None = None
    message_erreur: str | None = None
    controle: Controle


class RejetLigne(BaseModel):
    numero_ligne: int
    motif: str
    contenu_brut: str | None = None


def _rapport(moteur: Engine, id_import: int) -> dict:
    with moteur.connect() as connexion:
        ligne = depot.trouver_import(connexion, id_import)
    if ligne is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Import introuvable.")
    return construire_rapport(ligne)


@router.get("", response_model=list[RapportImport])
def historique(moteur: Engine = Depends(get_moteur)) -> list[dict]:
    """Historique des imports avec leurs compteurs (du plus récent au plus ancien)."""
    with moteur.connect() as connexion:
        return [construire_rapport(ligne) for ligne in depot.lister_imports(connexion)]


@router.get("/{id_import}/rapport", response_model=RapportImport)
def rapport(id_import: int, moteur: Engine = Depends(get_moteur)) -> dict:
    """Rapport de qualité d'un import."""
    return _rapport(moteur, id_import)


@router.get("/{id_import}/rejets", response_model=list[RejetLigne])
def rejets(
    id_import: int,
    debut: int = Query(0, ge=0),
    taille: int = Query(25, ge=1, le=100),
    moteur: Engine = Depends(get_moteur),
) -> list[dict]:
    """Lignes rejetées d'un import avec leur motif, page par page (le total est dans le rapport)."""
    _rapport(moteur, id_import)
    with moteur.connect() as connexion:
        return depot.lister_rejets(connexion, id_import, debut, taille)


@router.get("/{id_import}/rapport.csv")
def rapport_csv(id_import: int, moteur: Engine = Depends(get_moteur)) -> Response:
    """Rapport de qualité exporté en CSV (téléchargement)."""
    contenu = rapport_en_csv(_rapport(moteur, id_import))
    return Response(
        content=contenu.encode("utf-8"),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="rapport_import_{id_import}.csv"'},
    )
