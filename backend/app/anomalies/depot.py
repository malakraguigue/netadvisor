"""Accès Oracle des anomalies : détection des dépassements de seuils (US-23) et consultation
classée par gravité (US-25), avec filtres et pages (US-26).

Le compte de l'API n'a pas le droit DELETE sur ANOMALIE : une anomalie qui n'a plus lieu d'être
passe au statut RESOLUE.
"""

from dataclasses import dataclass, field

from sqlalchemy import MetaData, Table, insert, text
from sqlalchemy.engine import Connection

from app.etl.staging import SCHEMA
from app.kpi.depot import FiltresKpi
from app.kpi.depot import clause_where as clause_where_kpi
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


# --- Consultation : classement par gravité (US-25), filtres et pages (US-26) ---


@dataclass(frozen=True)
class CriteresAnomalies:
    """Critères de la liste des anomalies. Une valeur vide veut dire « pas de filtre »."""

    statut: str = "ACTIVE"
    gravite: str | None = None
    indicateur: str | None = None
    type_detection: str | None = None
    lieu_et_periode: FiltresKpi = field(default_factory=FiltresKpi)  # mêmes filtres que US-18


def clause_where(criteres: CriteresAnomalies, avec_gravite: bool = True) -> tuple[str, dict]:
    """Condition SQL et paramètres liés. Sans la gravité pour les compteurs des boutons de filtre.

    La période porte sur la date de la mesure ; région, site et cellule reprennent la clause du
    tableau de bord (app/kpi/depot.py), d'où les alias m, r, s et c.
    """
    conditions, parametres = ["a.statut = :statut"], {"statut": criteres.statut}
    for nom in ("gravite", "indicateur", "type_detection"):
        valeur = getattr(criteres, nom)
        if valeur and (nom != "gravite" or avec_gravite):
            conditions.append(f"a.{nom} = :{nom}")
            parametres[nom] = valeur
    lieu, parametres_lieu = clause_where_kpi(criteres.lieu_et_periode)
    if lieu:
        conditions.append(lieu.removeprefix("WHERE "))
        parametres.update(parametres_lieu)
    return "WHERE " + " AND ".join(conditions), parametres


# Ordre d'affichage : la plus grave d'abord
ORDRE_GRAVITE = "CASE a.gravite WHEN 'CRITIQUE' THEN 0 WHEN 'MOYENNE' THEN 1 ELSE 2 END"

_JOINTURES = f"""
    FROM {SCHEMA}.anomalie a
    JOIN {SCHEMA}.mesure_kpi m ON m.id_mesure = a.id_mesure
    JOIN {SCHEMA}.cellule c ON c.id_cellule = m.id_cellule
    JOIN {SCHEMA}.site s ON s.id_site = c.id_site
    JOIN {SCHEMA}.region r ON r.id_region = s.id_region
"""

_CONSULTATION = f"""
    SELECT a.id_anomalie, a.indicateur, a.type_detection, a.gravite, a.statut,
           a.valeur_observee, a.valeur_reference, se.operateur, a.date_detection, m.date_mesure,
           c.code_cellule, s.code_site, r.nom AS region,
           reco.cause_probable, reco.action_recommandee
    {_JOINTURES}
    LEFT JOIN {SCHEMA}.seuil se ON se.id_seuil = a.id_seuil
    OUTER APPLY (
        SELECT rr.cause_probable, rr.action_recommandee
        FROM {SCHEMA}.recommandation rc
        JOIN {SCHEMA}.regle_recommandation rr ON rr.id_regle = rc.id_regle
        WHERE rc.id_anomalie = a.id_anomalie
        ORDER BY rc.id_reco
        FETCH FIRST 1 ROW ONLY
    ) reco
"""


def lister_anomalies(
    connexion: Connection, criteres: CriteresAnomalies, decalage: int, taille: int
) -> list[dict]:
    """Une page d'anomalies classées par gravité (critique, moyenne, faible), puis de la plus
    récente mesure à la plus ancienne."""
    where, parametres = clause_where(criteres)
    lignes = connexion.execute(
        text(
            f"{_CONSULTATION} {where} "
            f"ORDER BY {ORDRE_GRAVITE}, m.date_mesure DESC, a.id_anomalie DESC "
            "OFFSET :decalage ROWS FETCH NEXT :taille ROWS ONLY"
        ),
        {**parametres, "decalage": decalage, "taille": taille},
    ).mappings()
    anomalies = []
    for ligne in lignes:
        anomalie = dict(ligne)
        anomalie["valeur_observee"] = _nombre(anomalie["valeur_observee"])
        anomalie["valeur_reference"] = _nombre(anomalie["valeur_reference"])
        anomalies.append(anomalie)
    return anomalies


def compter_par_gravite(connexion: Connection, criteres: CriteresAnomalies) -> dict[str, int]:
    """Nombre d'anomalies de chaque gravité selon les critères, sans le filtre de gravité."""
    where, parametres = clause_where(criteres, avec_gravite=False)
    lignes = connexion.execute(
        text(f"SELECT a.gravite, COUNT(*) {_JOINTURES} {where} GROUP BY a.gravite"), parametres
    )
    return {gravite: nombre for gravite, nombre in lignes}


def nombre_actives(connexion: Connection) -> int:
    """Nombre total d'anomalies actives (badge du menu)."""
    return connexion.execute(
        text(f"SELECT COUNT(*) FROM {SCHEMA}.anomalie WHERE statut = 'ACTIVE'")
    ).scalar_one()
