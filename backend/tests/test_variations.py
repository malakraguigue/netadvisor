"""Variation des mesures (US-14, RG-KPI-03) : route GET /kpi/variations et requête SQL.

La requête est exécutée pour de vrai sur une base SQLite en mémoire, avec les mêmes tables que
dans Oracle, et comparée à app.etl.indicateurs.variation(), la référence de la formule.
"""
import csv
import math
import sqlite3
from contextlib import contextmanager
from datetime import date, datetime
from pathlib import Path

import pandas as pd
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event, text
from sqlalchemy.pool import StaticPool

from app.auth.jetons import creer_jeton
from app.base_de_donnees import get_moteur
from app.core.config import get_settings
from app.etl.indicateurs import variation
from app.exports.depot import Filtres
from app.kpi import depot
from app.main import app

SECRET = "secret-de-test-0123456789abcdef0123456789abcdef"
SCENARIO = (
    Path(__file__).resolve().parents[2]
    / "data" / "NetAdvisor_scenarios_test" / "12_anomalies_ecart_historique.csv"
)
# Les dates passées en paramètre arrivent dans SQLite au même format que les dates stockées
sqlite3.register_adapter(date, date.isoformat)


# ------------------------------------------------------------------ base SQLite


def mesures_du_scenario() -> list[dict]:
    """Scénario 12 (3 cellules x 30 jours), plus une cellule avec une valeur vide et un zéro."""
    with open(SCENARIO, encoding="utf-8") as fichier:
        lignes = list(csv.DictReader(fichier, delimiter=";"))
    lignes += [
        {
            "date": f"2026-11-0{jour}", "cellule": "CELL_009", "site": "Site_Test",
            "region": "Test", "trafic": trafic, "taux_coupure": "1", "debit": debit,
            "latence": "50", "disponibilite": "99.9",
        }
        for jour, trafic, debit in (
            (1, "100", "20"), (2, "", "0"), (3, "120", "25"), (4, "90", "30")
        )
    ]
    return lignes


@pytest.fixture
def base():
    """Moteur SQLite : le schéma netadvisor_owner est une base attachée, comme dans Oracle."""
    moteur = create_engine("sqlite://", poolclass=StaticPool)
    attacher = "ATTACH DATABASE ':memory:' AS netadvisor_owner"
    event.listen(moteur, "connect", lambda cx, _: cx.execute(attacher))
    lignes = mesures_du_scenario()
    nombre = lambda valeur: float(valeur) if valeur else None  # noqa: E731
    with moteur.begin() as cx:
        for ddl in (
            "CREATE TABLE netadvisor_owner.region (id_region INTEGER PRIMARY KEY, nom TEXT)",
            "CREATE TABLE netadvisor_owner.site "
            "(id_site INTEGER PRIMARY KEY, code_site TEXT, id_region INT)",
            "CREATE TABLE netadvisor_owner.cellule "
            "(id_cellule INTEGER PRIMARY KEY, code_cellule TEXT, id_site INT)",
            "CREATE TABLE netadvisor_owner.mesure_kpi (id_mesure INTEGER PRIMARY KEY, "
            "id_cellule INT, date_mesure TEXT, trafic_go REAL, taux_coupure_pct REAL, "
            "debit_mbps REAL, latence_ms REAL, disponibilite_pct REAL)",
        ):
            cx.execute(text(ddl))
        regions, sites, cellules = {}, {}, {}
        for ligne in lignes:
            id_region = regions.setdefault(ligne["region"], len(regions) + 1)
            id_site = sites.setdefault(ligne["site"], (len(sites) + 1, id_region))[0]
            cellules.setdefault(ligne["cellule"], (len(cellules) + 1, id_site))
        cx.execute(text("INSERT INTO netadvisor_owner.region VALUES (:i, :n)"),
                   [{"i": i, "n": n} for n, i in regions.items()])
        cx.execute(text("INSERT INTO netadvisor_owner.site VALUES (:i, :c, :r)"),
                   [{"i": i, "c": c, "r": r} for c, (i, r) in sites.items()])
        cx.execute(text("INSERT INTO netadvisor_owner.cellule VALUES (:i, :c, :s)"),
                   [{"i": i, "c": c, "s": s} for c, (i, s) in cellules.items()])
        # Insérées dans le désordre : le calcul ne doit pas dépendre de l'ordre d'arrivée
        cx.execute(
            text("INSERT INTO netadvisor_owner.mesure_kpi (id_cellule, date_mesure, trafic_go, "
                 "taux_coupure_pct, debit_mbps, latence_ms, disponibilite_pct) "
                 "VALUES (:c, :d, :t, :tc, :db, :l, :dp)"),
            [
                {
                    "c": cellules[x["cellule"]][0], "d": f"{x['date']} 00:00:00",
                    "t": nombre(x["trafic"]), "tc": nombre(x["taux_coupure"]),
                    "db": nombre(x["debit"]), "l": nombre(x["latence"]),
                    "dp": nombre(x["disponibilite"]),
                }
                for x in reversed(lignes)
            ],
        )
    return moteur


def calcul_sql(base, indicateur, filtres=None):
    with base.connect() as cx:
        return depot.variations(cx, filtres or Filtres(), indicateur)


def par_jour(mesures):
    return {str(mesure["date_mesure"])[:10]: mesure for mesure in mesures}


def meme_valeur(a, b):
    if a is None or (isinstance(a, float) and math.isnan(a)):
        return b is None or (isinstance(b, float) and math.isnan(b))
    return b is not None and a == pytest.approx(b)


# ------------------------------------------------------------- SQL et formule


@pytest.mark.parametrize("indicateur", sorted(depot.COLONNES_VARIATION))
def test_le_sql_donne_les_memes_valeurs_que_variation(base, indicateur):
    colonne = depot.COLONNES_VARIATION[indicateur]
    reference = pd.DataFrame(mesures_du_scenario())
    reference["date_mesure"] = reference["date"]
    reference["code_cellule"] = reference["cellule"]
    reference[colonne] = pd.to_numeric(reference[indicateur.replace("_pct", "")], errors="coerce")
    reference["attendu"] = variation(reference, colonne)
    attendus = {(x.cellule, x.date): x.attendu for x in reference.itertuples()}

    resultat = calcul_sql(base, indicateur)
    assert len(resultat) == len(attendus) == 94
    for mesure in resultat:
        cle = (mesure["cellule"], str(mesure["date_mesure"])[:10])
        assert meme_valeur(attendus[cle], mesure["variation"]), cle


def test_premiere_mesure_valeur_vide_et_zero(base):
    resultat = par_jour(calcul_sql(base, "debit", Filtres(cellule="CELL_009")))
    assert resultat["2026-11-01"]["variation"] is None  # première mesure de la cellule
    assert resultat["2026-11-02"]["variation"] == pytest.approx(-100)  # 20 -> 0
    assert resultat["2026-11-03"]["variation"] is None  # valeur précédente nulle (0)
    assert resultat["2026-11-04"]["variation"] == pytest.approx(20)  # 25 -> 30
    trafic = par_jour(calcul_sql(base, "trafic", Filtres(cellule="CELL_009")))
    assert trafic["2026-11-02"]["variation"] is None  # valeur du jour vide
    assert trafic["2026-11-03"]["variation"] is None  # valeur précédente vide


def test_la_periode_filtree_garde_la_mesure_precedente(base):
    """Le 25 novembre, le débit de CELL_002 est comparé au 24, même hors de la période."""
    complet = calcul_sql(base, "debit", Filtres(cellule="CELL_002"))
    filtre = calcul_sql(base, "debit", Filtres(date_debut=date(2026, 11, 25), cellule="CELL_002"))
    assert str(filtre[0]["date_mesure"]).startswith("2026-11-25")
    assert filtre[0]["variation"] is not None
    assert filtre == [m for m in complet if str(m["date_mesure"]) >= "2026-11-25"]


def test_filtres_region_site_et_periode(base):
    periode = Filtres(date(2026, 11, 3), date(2026, 11, 4), region="Test", site="Site_Test")
    resultat = calcul_sql(base, "latence", periode)
    assert [(m["cellule"], str(m["date_mesure"])[:10]) for m in resultat] == [
        ("CELL_009", "2026-11-03"), ("CELL_009", "2026-11-04"),
    ]


# -------------------------------------------------------------------- route


class FauxMoteur:
    @contextmanager
    def connect(self):
        yield None


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setenv("JWT_SECRET", SECRET)
    get_settings.cache_clear()
    app.dependency_overrides[get_moteur] = FauxMoteur
    recus = []

    def faux_calcul(cx, filtres, indicateur):
        recus.append((filtres, indicateur))
        return [{"date_mesure": datetime(2026, 11, 2), "cellule": "CELL_001", "site": "S1",
                 "region": "Tanger", "valeur": 15.0, "valeur_precedente": 30.0, "variation": -50.0}]

    monkeypatch.setattr(depot, "variations", faux_calcul)
    yield TestClient(app), recus
    app.dependency_overrides.clear()
    get_settings.cache_clear()


def appeler(client, **parametres):
    entetes = {"Authorization": f"Bearer {creer_jeton(1, 'test', 'RESPONSABLE')}"}
    return client.get("/kpi/variations", params=parametres, headers=entetes)


def test_route_avec_les_filtres_de_l_export(client):
    http, recus = client
    reponse = appeler(http, indicateur="debit", date_debut="2026-11-01", date_fin="2026-11-30",
                      region=" Tanger ", site="", cellule="CELL_001")
    assert reponse.status_code == 200
    assert reponse.json() == {
        "indicateur": "debit", "unite": "%",
        "mesures": [{
            "date_mesure": "2026-11-02T00:00:00", "cellule": "CELL_001", "site": "S1",
            "region": "Tanger", "valeur": 15.0, "valeur_precedente": 30.0, "variation": -50.0,
        }],
    }
    attendu = Filtres(date(2026, 11, 1), date(2026, 11, 30), "Tanger", None, "CELL_001")
    assert recus == [(attendu, "debit")]


@pytest.mark.parametrize("parametres", [
    {},  # indicateur obligatoire
    {"indicateur": "score_qos"},  # indicateur inconnu
    # période inversée
    {"indicateur": "debit", "date_debut": "2026-11-30", "date_fin": "2026-11-01"},
])
def test_requete_invalide_refusee(client, parametres):
    http, recus = client
    assert appeler(http, **parametres).status_code == 422
    assert recus == []
