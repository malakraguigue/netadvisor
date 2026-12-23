"""Lecture de l'historique des imports (table IMPORT_FICHIER, remplie par l'ETL)."""
from sqlalchemy import text
from sqlalchemy.engine import Connection

from app.etl.staging import SCHEMA

_COLONNES = (
    "i.id_import, i.nom_fichier, i.date_import, i.statut, i.nb_lignes_lues, i.nb_lignes_chargees, "
    "i.nb_lignes_rejetees, i.nb_lignes_corrigees, i.nb_doublons, i.nb_valeurs_manquantes, "
    "i.colonnes_ignorees, i.message_erreur, u.nom_complet AS importe_par"
)
_DEPUIS = f"FROM {SCHEMA}.import_fichier i JOIN {SCHEMA}.utilisateur u ON u.id_utilisateur = i.id_utilisateur"


def lister_imports(connexion: Connection) -> list[dict]:
    """Historique des imports, du plus récent au plus ancien."""
    lignes = connexion.execute(
        text(f"SELECT {_COLONNES} {_DEPUIS} ORDER BY i.date_import DESC, i.id_import DESC")
    ).mappings().all()
    return [dict(ligne) for ligne in lignes]


def trouver_import(connexion: Connection, id_import: int) -> dict | None:
    ligne = connexion.execute(
        text(f"SELECT {_COLONNES} {_DEPUIS} WHERE i.id_import = :id_import"), {"id_import": id_import}
    ).mappings().first()
    return dict(ligne) if ligne else None


def lister_rejets(connexion: Connection, id_import: int, debut: int, taille: int) -> list[dict]:
    """Lignes rejetées d'un import avec leur motif (RG-ETL-14), dans l'ordre du fichier."""
    lignes = connexion.execute(
        text(
            f"SELECT numero_ligne, motif, contenu_brut FROM {SCHEMA}.rejet_ligne WHERE id_import = :id_import "
            "ORDER BY numero_ligne, id_rejet OFFSET :debut ROWS FETCH NEXT :taille ROWS ONLY"
        ),
        {"id_import": id_import, "debut": debut, "taille": taille},
    ).mappings().all()
    return [dict(ligne) for ligne in lignes]
