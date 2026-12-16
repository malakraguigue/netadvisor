"""ETL, étape LOAD : rejets, fusion de STG_KPI dans MESURE_KPI et statut final de l'import."""
from sqlalchemy import MetaData, Table, insert, text, update
from sqlalchemy.engine import Connection
from sqlalchemy.exc import DBAPIError

from app.etl.staging import SCHEMA

# Taille des colonnes texte de IMPORT_FICHIER
TAILLE_MESSAGE = 500
TAILLE_COLONNES_IGNOREES = 500


def enregistrer_rejets(connexion: Connection, id_import: int, rejets: list[dict]) -> int:
    """Insère les lignes rejetées dans REJET_LIGNE en un seul envoi groupé. Renvoie leur nombre."""
    if rejets:
        table = Table("rejet_ligne", MetaData(), schema=SCHEMA, autoload_with=connexion)
        connexion.execute(insert(table), [{"id_import": id_import, **rejet} for rejet in rejets])
    return len(rejets)


def sites_des_cellules(connexion: Connection) -> dict[str, str]:
    """Site de chaque cellule du référentiel : {code_cellule: code_site}."""
    lignes = connexion.execute(text(
        f"SELECT c.code_cellule, s.code_site FROM {SCHEMA}.cellule c JOIN {SCHEMA}.site s ON s.id_site = c.id_site"
    ))
    return {code_cellule: code_site for code_cellule, code_site in lignes}


def fusionner_staging(connexion: Connection, id_import: int) -> None:
    """Appelle la procédure PL/SQL qui fusionne le staging de l'import dans MESURE_KPI."""
    connexion.execute(text(f"BEGIN {SCHEMA}.fusionner_staging(:id_import); END;"), {"id_import": id_import})


def mettre_a_jour_import(connexion: Connection, id_import: int, statut: str, **colonnes) -> None:
    """Met à jour la ligne d'historique de l'import : statut, compteurs, message d'erreur."""
    table = Table("import_fichier", MetaData(), schema=SCHEMA, autoload_with=connexion)
    connexion.execute(update(table).where(table.c.id_import == id_import).values(statut=statut, **colonnes))


def statut_final(nb_lignes_rejetees: int) -> str:
    """REUSSI si toutes les lignes sont passées, PARTIEL si des lignes ont été rejetées."""
    return "PARTIEL" if nb_lignes_rejetees > 0 else "REUSSI"


def message_echec(erreur: Exception) -> str:
    """Message lisible enregistré dans IMPORT_FICHIER quand le chargement échoue."""
    texte = str(erreur.orig) if isinstance(erreur, DBAPIError) else str(erreur)
    # Oracle coupe ses messages sur plusieurs lignes et ajoute un lien « Help: » et la pile des appels
    # PL/SQL (ORA-06512) : on ne garde que le texte utile
    inutiles = ("Help:", "ORA-06512")
    lignes = [ligne.strip() for ligne in texte.splitlines() if ligne.strip() and not ligne.strip().startswith(inutiles)]
    detail = " ".join(lignes) or type(erreur).__name__
    message = (
        "Échec du chargement : aucune mesure de ce fichier n'a été enregistrée "
        f"et les données déjà présentes sont inchangées. Détail : {detail}"
    )
    return message[:TAILLE_MESSAGE]
