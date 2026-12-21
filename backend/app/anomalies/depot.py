"""Accès Oracle de la détection des dépassements de seuils (US-23).

Le compte de l'API n'a pas le droit DELETE sur ANOMALIE : une anomalie qui n'a plus lieu d'être
passe au statut RESOLUE.
"""

from sqlalchemy import MetaData, Table, insert, text
from sqlalchemy.engine import Connection

from app.etl.staging import SCHEMA
from app.seuils.depot import lister_seuils

_MESURES = "id_mesure, trafic_go, taux_coupure_pct, debit_mbps, latence_ms, disponibilite_pct"


def _nombre(valeur):
    """NUMBER Oracle → float (None reste None), pour comparer avec les seuils."""
    return None if valeur is None else float(valeur)


def verrouiller_import(connexion: Connection, id_import: int) -> bool:
    """Verrouille la ligne de l'import jusqu'à la fin de la transaction. False s'il n'existe pas."""
    ligne = connexion.execute(
        text(
            f"SELECT id_import FROM {SCHEMA}.import_fichier WHERE id_import = :id_import FOR UPDATE"
        ),
        {"id_import": id_import},
    ).first()
    return ligne is not None


def seuils_actifs(connexion: Connection) -> list[dict]:
    return [seuil for seuil in lister_seuils(connexion) if seuil["actif"]]


def mesures_de_l_import(connexion: Connection, id_import: int) -> list[dict]:
    """Mesures chargées ou remplacées par cet import (MESURE_KPI.ID_IMPORT)."""
    lignes = connexion.execute(
        text(f"SELECT {_MESURES} FROM {SCHEMA}.mesure_kpi WHERE id_import = :id_import"),
        {"id_import": id_import},
    ).mappings()
    return [
        {cle: (valeur if cle == "id_mesure" else _nombre(valeur)) for cle, valeur in ligne.items()}
        for ligne in lignes
    ]


def anomalies_de_l_import(
    connexion: Connection, id_import: int, type_detection: str
) -> dict[tuple, dict]:
    """Anomalies déjà enregistrées pour les mesures de l'import : {(id_mesure, indicateur): …}."""
    lignes = connexion.execute(
        text(
            "SELECT a.id_anomalie, a.id_mesure, a.indicateur, a.id_seuil, a.valeur_observee, "
            "a.valeur_reference, a.gravite, a.statut "
            f"FROM {SCHEMA}.anomalie a JOIN {SCHEMA}.mesure_kpi m ON m.id_mesure = a.id_mesure "
            "WHERE m.id_import = :id_import AND a.type_detection = :type_detection "
            "FOR UPDATE OF a.id_anomalie"
        ),
        {"id_import": id_import, "type_detection": type_detection},
    ).mappings()
    anomalies = {}
    for ligne in lignes:
        anomalie = dict(ligne)
        anomalie["valeur_observee"] = _nombre(anomalie["valeur_observee"])
        anomalie["valeur_reference"] = _nombre(anomalie["valeur_reference"])
        anomalies[(anomalie["id_mesure"], anomalie["indicateur"])] = anomalie
    return anomalies


def _table(connexion: Connection) -> Table:
    return Table("anomalie", MetaData(), schema=SCHEMA, autoload_with=connexion)


def creer_anomalies(connexion: Connection, anomalies: list[dict], type_detection: str) -> None:
    """Insère les nouvelles anomalies en un seul envoi groupé (statut ACTIVE par défaut)."""
    if anomalies:
        lignes = [{**anomalie, "type_detection": type_detection} for anomalie in anomalies]
        connexion.execute(insert(_table(connexion)), lignes)


def modifier_anomalies(connexion: Connection, anomalies: list[dict]) -> None:
    """Met à jour seuil, valeurs et gravité ; l'anomalie redevient ACTIVE."""
    if anomalies:
        connexion.execute(
            text(
                f"UPDATE {SCHEMA}.anomalie SET id_seuil = :id_seuil, "
                "valeur_observee = :valeur_observee, valeur_reference = :valeur_reference, "
                "gravite = :gravite, statut = 'ACTIVE' WHERE id_anomalie = :id_anomalie"
            ),
            anomalies,
        )


def resoudre_anomalies(connexion: Connection, ids: list[int]) -> None:
    if ids:
        connexion.execute(
            text(
                f"UPDATE {SCHEMA}.anomalie SET statut = 'RESOLUE' WHERE id_anomalie = :id_anomalie"
            ),
            [{"id_anomalie": ident} for ident in ids],
        )
