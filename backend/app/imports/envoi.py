"""Réception d'un fichier CSV importé et lancement de l'ETL en tâche de fond (US-06)."""

import logging
import os
import tempfile
from pathlib import Path

from fastapi import UploadFile
from sqlalchemy import Engine

from app.anomalies.detection import detecter_import
from app.etl.chargement import TAILLE_MESSAGE, mettre_a_jour_import
from app.etl.pipeline import executer_etl
from app.imports import progression
from app.recommandations.depot import generer as generer_recommandations

TAILLE_MAX_OCTETS = 20 * 1024 * 1024  # 20 Mo (RG-IMP-01)
TAILLE_NOM_FICHIER = 255  # IMPORT_FICHIER.NOM_FICHIER
STATUTS_AVEC_MESURES = ("REUSSI", "PARTIEL")  # imports dont des mesures ont été chargées

journal = logging.getLogger(__name__)


class FichierRefuse(Exception):
    """Fichier refusé avant l'ETL (extension, vide, trop gros) : la base n'est pas touchée."""

    def __init__(self, message: str, trop_gros: bool = False):
        super().__init__(message)
        self.trop_gros = trop_gros


def nom_fichier(fichier: UploadFile) -> str:
    """Nom d'origine, sans chemin, après contrôle de l'extension."""
    nom = Path(fichier.filename or "").name.strip()
    if not nom.lower().endswith(".csv"):
        raise FichierRefuse("Le fichier doit être au format CSV (extension .csv).")
    return nom[-TAILLE_NOM_FICHIER:]


def enregistrer_temporaire(fichier: UploadFile, taille_max: int = TAILLE_MAX_OCTETS) -> Path:
    """Copie le fichier reçu dans un fichier temporaire, en refusant au-delà de taille_max."""
    descripteur, chemin = tempfile.mkstemp(prefix="netadvisor_import_", suffix=".csv")
    taille = 0
    try:
        with os.fdopen(descripteur, "wb") as sortie:
            while bloc := fichier.file.read(1024 * 1024):
                taille += len(bloc)
                if taille > taille_max:
                    maximum_mo = taille_max // (1024 * 1024)
                    raise FichierRefuse(
                        f"Le fichier dépasse la taille maximale de {maximum_mo} Mo.", trop_gros=True
                    )
                sortie.write(bloc)
        if taille == 0:
            raise FichierRefuse("Le fichier est vide.")
    except BaseException:
        Path(chemin).unlink(missing_ok=True)
        raise
    return Path(chemin)


def detecter_apres_import(moteur: Engine, id_import: int) -> None:
    """Détection des dépassements de seuils (US-23), dans sa propre transaction.

    Les mesures sont déjà enregistrées : si la détection échoue, l'import reste REUSSI ou PARTIEL
    et la détection peut être relancée par POST /anomalies/detection/{id_import}.
    """
    try:
        with moteur.begin() as connexion:
            detecter_import(connexion, id_import)
    except Exception:
        journal.exception("Détection des anomalies échouée pour l'import %s", id_import)


def recommander_apres_detection(moteur: Engine, id_import: int) -> None:
    """Recommandations des anomalies actives qui n'en ont pas encore (RG-REC-01), dans une
    transaction séparée de la détection.

    Si la génération échoue, les anomalies restent enregistrées et l'import garde son statut ;
    elle peut être relancée par POST /recommandations/generer.
    """
    try:
        with moteur.begin() as connexion:
            generer_recommandations(connexion)
    except Exception:
        journal.exception("Génération des recommandations échouée après l'import %s", id_import)


def traiter_import(moteur: Engine, id_import: int, chemin: Path) -> None:
    """Tâche de fond : ETL complet, puis suppression du fichier temporaire.

    executer_etl gère lui-même les statuts REFUSE et ECHEC ; ce bloc couvre seulement une erreur
    inattendue (par exemple la base devenue injoignable), pour ne pas laisser l'import EN_COURS.
    """
    try:
        rapport = executer_etl(
            moteur, id_import, chemin, signaler=lambda etape: progression.signaler(id_import, etape)
        )
        if rapport["statut"] in STATUTS_AVEC_MESURES:
            detecter_apres_import(moteur, id_import)
            recommander_apres_detection(moteur, id_import)
    except Exception as erreur:
        try:
            with moteur.begin() as connexion:
                message = f"Erreur inattendue : {type(erreur).__name__}"[:TAILLE_MESSAGE]
                mettre_a_jour_import(connexion, id_import, "ECHEC", message_erreur=message)
        except Exception:
            pass  # base injoignable : l'import reste EN_COURS, visible dans l'historique
    finally:
        progression.terminer(id_import)
        chemin.unlink(missing_ok=True)
