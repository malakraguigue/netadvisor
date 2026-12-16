"""Import d'un fichier CSV (US-06) : envoi du fichier et suivi du traitement.

- POST /imports : analyste et administrateur ; l'ETL tourne en tâche de fond.
- GET /imports/{id}/progression : tout utilisateur connecté.

Ce routeur est à part du routeur de l'historique (routes.py) ; il est enregistré dans app/main.py.
"""

from fastapi import APIRouter, BackgroundTasks, Depends, File, HTTPException, UploadFile, status
from pydantic import BaseModel
from sqlalchemy import Engine

from app.base_de_donnees import get_moteur
from app.etl.staging import creer_import
from app.imports import depot, envoi, progression
from app.securite.dependances import utilisateur_courant
from app.securite.roles import exiger_roles

# Seuls l'analyste et l'administrateur peuvent importer (US-06)
peut_importer = exiger_roles("ANALYSTE", "ADMIN")

router = APIRouter(prefix="/imports", tags=["imports"])


class ImportLance(BaseModel):
    id_import: int
    statut: str


class Progression(BaseModel):
    id_import: int
    statut: str
    etape: str | None = None  # lecture, nettoyage, chargement (pendant EN_COURS)


@router.post("", response_model=ImportLance, status_code=status.HTTP_202_ACCEPTED)
def importer(
    taches: BackgroundTasks,
    fichier: UploadFile = File(...),
    utilisateur: dict = Depends(peut_importer),
    moteur: Engine = Depends(get_moteur),
) -> dict:
    """Enregistre l'import (statut EN_COURS) et lance l'ETL en tâche de fond.

    La réponse arrive tout de suite ; suivre ensuite GET /imports/{id}/progression.
    """
    try:
        nom = envoi.nom_fichier(fichier)
        chemin = envoi.enregistrer_temporaire(fichier)
    except envoi.FichierRefuse as refus:
        code = (
            status.HTTP_413_CONTENT_TOO_LARGE
            if refus.trop_gros
            else status.HTTP_422_UNPROCESSABLE_CONTENT
        )
        raise HTTPException(status_code=code, detail=str(refus)) from None

    try:
        with moteur.begin() as connexion:
            id_import = creer_import(connexion, nom, utilisateur["id_utilisateur"])
    except Exception:
        chemin.unlink(missing_ok=True)
        raise

    taches.add_task(envoi.traiter_import, moteur, id_import, chemin)
    return {"id_import": id_import, "statut": "EN_COURS"}


@router.get(
    "/{id_import}/progression",
    response_model=Progression,
    dependencies=[Depends(utilisateur_courant)],
)
def suivre(id_import: int, moteur: Engine = Depends(get_moteur)) -> dict:
    """Statut de l'import (EN_COURS, puis REUSSI, PARTIEL, REFUSE ou ECHEC) et étape en cours."""
    with moteur.connect() as connexion:
        ligne = depot.trouver_import(connexion, id_import)
    if ligne is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Import introuvable.")
    en_cours = ligne["statut"] == "EN_COURS"
    return {
        "id_import": id_import,
        "statut": ligne["statut"],
        "etape": progression.etape(id_import) if en_cours else None,
    }
