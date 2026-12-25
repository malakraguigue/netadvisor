"""Lecture des KPI du tableau de bord dans MESURE_KPI (US-17, US-18, US-19) et variation (US-14).

Les calculs (sommes, moyennes, arrondis) sont faits par Oracle : seules quelques lignes de
résultat reviennent à l'API, ce qui tient l'objectif « tableau de bord en moins de 3 s ».
Le trafic est un total (Go) ; les autres indicateurs sont des moyennes, arrondies à 0,01.
"""

from dataclasses import dataclass
from datetime import date, timedelta

from sqlalchemy import text
from sqlalchemy.engine import Connection

from app.etl.staging import SCHEMA
from app.exports.depot import Filtres

# Indicateur renvoyé par l'API -> (expression SQL, unité)
INDICATEURS = {
    "trafic_total": ("ROUND(SUM(m.trafic_go), 2)", "Go"),
    "taux_coupure_moyen": ("ROUND(AVG(m.taux_coupure_pct), 2)", "%"),
    "debit_moyen": ("ROUND(AVG(m.debit_mbps), 2)", "Mbit/s"),
    "latence_moyenne": ("ROUND(AVG(m.latence_ms), 2)", "ms"),
    "disponibilite_moyenne": ("ROUND(AVG(m.disponibilite_pct), 2)", "%"),
    "score_qos_moyen": ("ROUND(AVG(m.score_qos), 2)", "/100"),
}
UNITES = {nom: unite for nom, (_, unite) in INDICATEURS.items()}

_CALCULS = ", ".join(f"{expression} AS {nom}" for nom, (expression, _) in INDICATEURS.items())
_DEPUIS = (
    f"FROM {SCHEMA}.mesure_kpi m "
    f"JOIN {SCHEMA}.cellule c ON c.id_cellule = m.id_cellule "
    f"JOIN {SCHEMA}.site s ON s.id_site = c.id_site "
    f"JOIN {SCHEMA}.region r ON r.id_region = s.id_region"
)


@dataclass(frozen=True)
class FiltresKpi:
    """Filtres du tableau de bord (US-18). Une valeur vide veut dire « pas de filtre »."""

    debut: date | None = None
    fin: date | None = None  # incluse : toute la journée de fin est comptée
    region: str | None = None  # nom de la région
    site: str | None = None  # code du site
    cellule: str | None = None  # code de la cellule


def clause_where(filtres: FiltresKpi) -> tuple[str, dict]:
    """Condition SQL et paramètres liés des filtres (aucune valeur n'est collée dans le SQL)."""
    conditions, parametres = [], {}
    if filtres.debut:
        conditions.append("m.date_mesure >= :debut")
        parametres["debut"] = filtres.debut
    if filtres.fin:
        conditions.append("m.date_mesure < :fin_exclue")
        parametres["fin_exclue"] = filtres.fin + timedelta(days=1)
    for nom, colonne in (
        ("region", "r.nom"),
        ("site", "s.code_site"),
        ("cellule", "c.code_cellule"),
    ):
        valeur = getattr(filtres, nom)
        if valeur:
            conditions.append(f"{colonne} = :{nom}")
            parametres[nom] = valeur
    return ("WHERE " + " AND ".join(conditions)) if conditions else "", parametres


def _nombres(ligne) -> dict:
    """Indicateurs renvoyés par Oracle (Decimal) convertis en float ; une valeur vide reste None."""
    resultat = dict(ligne)
    for nom in INDICATEURS:
        if resultat.get(nom) is not None:
            resultat[nom] = float(resultat[nom])
    return resultat


def resume(connexion: Connection, filtres: FiltresKpi) -> dict:
    """KPI principaux sur les mesures filtrées, avec le nombre de mesures et les dates couvertes."""
    where, parametres = clause_where(filtres)
    ligne = (
        connexion.execute(
            text(
                f"SELECT COUNT(*) AS nb_mesures, MIN(m.date_mesure) AS premiere_mesure, "
                f"MAX(m.date_mesure) AS derniere_mesure, {_CALCULS} {_DEPUIS} {where}"
            ),
            parametres,
        )
        .mappings()
        .one()
    )
    return _nombres(ligne)


def par_region(connexion: Connection, filtres: FiltresKpi) -> list[dict]:
    """Mêmes KPI, une ligne par région (ordre alphabétique)."""
    where, parametres = clause_where(filtres)
    lignes = (
        connexion.execute(
            text(
                f"SELECT r.nom AS region, COUNT(*) AS nb_mesures, {_CALCULS} {_DEPUIS} {where} "
                "GROUP BY r.nom ORDER BY r.nom"
            ),
            parametres,
        )
        .mappings()
        .all()
    )
    return [_nombres(ligne) for ligne in lignes]


def base_vide(connexion: Connection) -> bool:
    """Vrai si aucune mesure n'a encore été chargée (le tableau de bord invite alors à importer)."""
    return (
        connexion.execute(
            text(f"SELECT COUNT(*) FROM (SELECT 1 FROM {SCHEMA}.mesure_kpi FETCH FIRST 1 ROW ONLY)")
        ).scalar_one()
        == 0
    )


def arborescence(connexion: Connection) -> list[dict]:
    """Régions, leurs sites et leurs cellules, pour remplir les listes de filtres (US-18).

    Une seule requête : le front a tout l'arbre et restreint les listes sans rappeler l'API
    (choisir une région limite les sites proposés, choisir un site limite les cellules).
    """
    lignes = connexion.execute(
        text(
            f"SELECT r.nom AS region, s.code_site, s.nom AS nom_site, c.code_cellule "
            f"FROM {SCHEMA}.cellule c "
            f"JOIN {SCHEMA}.site s ON s.id_site = c.id_site "
            f"JOIN {SCHEMA}.region r ON r.id_region = s.id_region "
            "ORDER BY r.nom, s.code_site, c.code_cellule"
        )
    ).mappings()
    regions: dict[str, dict] = {}
    for ligne in lignes:
        region = regions.setdefault(ligne["region"], {"region": ligne["region"], "sites": {}})
        site = region["sites"].setdefault(
            ligne["code_site"],
            {"code_site": ligne["code_site"], "nom": ligne["nom_site"], "cellules": []},
        )
        site["cellules"].append(ligne["code_cellule"])
    return [
        {"region": region["region"], "sites": list(region["sites"].values())}
        for region in regions.values()
    ]


# Granularité des courbes (US-19, règle RG-DSH-02) -> format Oracle de TRUNC. Valeurs fixes :
# jamais collées depuis la requête de l'utilisateur. « IW » : semaine ISO, du lundi au dimanche.
GRANULARITES = {"heure": "HH", "jour": "DD", "semaine": "IW"}
# RG-DSH-02, bornes incluses : horaire jusqu'à 3 jours (si les données sont horaires),
# journalier de 4 à 90 jours, hebdomadaire au-delà.
JOURS_MAX_HORAIRE = 3
JOURS_MAX_JOURNALIER = 90


def etendue(connexion: Connection, filtres: FiltresKpi) -> tuple:
    """Première et dernière date des mesures filtrées (None, None si aucune mesure)."""
    where, parametres = clause_where(filtres)
    ligne = connexion.execute(
        text(f"SELECT MIN(m.date_mesure), MAX(m.date_mesure) {_DEPUIS} {where}"), parametres
    ).one()
    return ligne[0], ligne[1]


def donnees_horaires(connexion: Connection, filtres: FiltresKpi) -> bool:
    """Vrai si au moins une mesure filtrée porte une heure (autre que minuit).

    Un fichier journalier n'a que des dates à 00:00 : un point « par heure » n'aurait alors
    qu'un point par jour, donc RG-DSH-02 garde le journalier.
    """
    where, parametres = clause_where(filtres)
    condition = "m.date_mesure <> TRUNC(m.date_mesure)"
    where = f"{where} AND {condition}" if where else f"WHERE {condition}"
    requete = f"SELECT COUNT(*) FROM (SELECT 1 {_DEPUIS} {where} FETCH FIRST 1 ROW ONLY)"
    return connexion.execute(text(requete), parametres).scalar_one() > 0


def duree_jours(debut: date | None, fin: date | None) -> int | None:
    """Nombre de jours de la période, bornes incluses (None si une borne manque)."""
    return (fin - debut).days + 1 if debut and fin else None


def choisir_granularite(jours: int | None, horaires: bool) -> str:
    """Granularité selon RG-DSH-02 (jours : durée de la période, bornes incluses)."""
    if jours is None:
        return "jour"
    if jours <= JOURS_MAX_HORAIRE:
        return "heure" if horaires else "jour"
    if jours <= JOURS_MAX_JOURNALIER:
        return "jour"
    return "semaine"


def evolution(connexion: Connection, filtres: FiltresKpi, granularite: str) -> list[dict]:
    """Un point par heure, jour ou semaine : trafic additionné, autres KPI moyennés (RG-KPI)."""
    instant = f"TRUNC(m.date_mesure, '{GRANULARITES[granularite]}')"
    where, parametres = clause_where(filtres)
    lignes = (
        connexion.execute(
            text(
                f"SELECT {instant} AS instant, COUNT(*) AS nb_mesures, {_CALCULS} "
                f"{_DEPUIS} {where} GROUP BY {instant} ORDER BY instant"
            ),
            parametres,
        )
        .mappings()
        .all()
    )
    return [_nombres(ligne) for ligne in lignes]


# Variation (US-14, RG-KPI-03) : indicateur demandé -> colonne de MESURE_KPI. Valeurs fixes :
# le nom de colonne n'est jamais pris tel quel dans la requête de l'utilisateur.
COLONNES_VARIATION = {
    "trafic": "trafic_go",
    "taux_coupure": "taux_coupure_pct",
    "debit": "debit_mbps",
    "latence": "latence_ms",
    "disponibilite": "disponibilite_pct",
}


def variations(connexion: Connection, filtres: Filtres, indicateur: str) -> list[dict]:
    """Variation en % de chaque mesure filtrée par rapport à la mesure précédente de sa cellule.

    Même formule que app.etl.indicateurs.variation(). La mesure précédente est cherchée dans tout
    l'historique (LAG dans la sous-requête), et les filtres ne s'appliquent qu'après : la première
    mesure de la période a donc bien une variation si la cellule a une mesure plus ancienne.
    Vide pour la première mesure d'une cellule, et si la valeur précédente est vide ou nulle.
    """
    colonne = COLONNES_VARIATION[indicateur]
    where, parametres = filtres.clause()
    lignes = (
        connexion.execute(
            text(
                f"SELECT m.date_mesure, c.code_cellule AS cellule, s.code_site AS site, "
                f"r.nom AS region, m.{colonne} AS valeur, h.precedente AS valeur_precedente, "
                "CASE WHEN h.precedente IS NULL OR h.precedente = 0 THEN NULL "
                f"ELSE (m.{colonne} - h.precedente) / h.precedente * 100 END AS variation "
                f"FROM (SELECT id_mesure, LAG({colonne}) OVER "
                f"(PARTITION BY id_cellule ORDER BY date_mesure) AS precedente "
                f"FROM {SCHEMA}.mesure_kpi) h "
                f"JOIN {SCHEMA}.mesure_kpi m ON m.id_mesure = h.id_mesure "
                f"JOIN {SCHEMA}.cellule c ON c.id_cellule = m.id_cellule "
                f"JOIN {SCHEMA}.site s ON s.id_site = c.id_site "
                f"JOIN {SCHEMA}.region r ON r.id_region = s.id_region"
                f"{where} ORDER BY c.code_cellule, m.date_mesure"
            ),
            parametres,
        )
        .mappings()
        .all()
    )
    resultat = []
    for ligne in lignes:
        mesure = dict(ligne)
        for nom in ("valeur", "valeur_precedente", "variation"):
            if mesure[nom] is not None:
                mesure[nom] = float(mesure[nom])
        resultat.append(mesure)
    return resultat
