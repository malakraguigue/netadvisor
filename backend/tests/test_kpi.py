"""Tests des KPI du tableau de bord (US-17, filtres de US-18), sans base : lectures simulées."""

from contextlib import contextmanager
from datetime import date, datetime

import pytest
from fastapi.testclient import TestClient

from app.auth.jetons import creer_jeton
from app.base_de_donnees import get_moteur
from app.core.config import get_settings
from app.kpi import depot
from app.kpi.depot import FiltresKpi, clause_where
from app.main import app

SECRET = "secret-de-test-0123456789abcdef0123456789abcdef"

RESUME = {
    "nb_mesures": 1080,
    "premiere_mesure": datetime(2026, 11, 1),
    "derniere_mesure": datetime(2026, 11, 30),
    "trafic_total": 365285.0,
    "taux_coupure_moyen": 0.8,
    "debit_moyen": 30.1,
    "latence_moyenne": 51.9,
    "disponibilite_moyenne": 99.93,
    "score_qos_moyen": 86.4,
}
VIDE = {
    **RESUME,
    "nb_mesures": 0,
    "premiere_mesure": None,
    "derniere_mesure": None,
    **{nom: None for nom in depot.INDICATEURS},
}


class FauxMoteur:
    @contextmanager
    def connect(self):
        yield None


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setenv("JWT_SECRET", SECRET)
    get_settings.cache_clear()
    app.dependency_overrides[get_moteur] = FauxMoteur
    yield TestClient(app)
    app.dependency_overrides.clear()
    get_settings.cache_clear()


def entetes(role="ANALYSTE"):
    return {"Authorization": f"Bearer {creer_jeton(1, 'test', role)}"}


def simuler(monkeypatch, resume=RESUME, base_vide=False):
    """Remplace les lectures Oracle et note les filtres reçus."""
    recus = []

    def faux_resume(connexion, filtres):
        recus.append(filtres)
        return dict(resume)

    monkeypatch.setattr(depot, "resume", faux_resume)
    monkeypatch.setattr(depot, "base_vide", lambda connexion: base_vide)
    return recus


# --- Construction de la condition SQL ----------------------------------------


def test_sans_filtre_aucune_condition():
    assert clause_where(FiltresKpi()) == ("", {})


def test_tous_les_filtres_sont_cumules_avec_des_parametres_lies():
    where, parametres = clause_where(
        FiltresKpi(
            debut=date(2026, 11, 1),
            fin=date(2026, 11, 30),
            region="Tanger",
            site="S1",
            cellule="C1",
        )
    )
    assert where == (
        "WHERE m.date_mesure >= :debut AND m.date_mesure < :fin_exclue AND r.nom = :region "
        "AND s.code_site = :site AND c.code_cellule = :cellule"
    )
    # La date de fin est incluse : on compare au lendemain, exclu
    assert parametres == {
        "debut": date(2026, 11, 1),
        "fin_exclue": date(2026, 12, 1),
        "region": "Tanger",
        "site": "S1",
        "cellule": "C1",
    }


def test_une_valeur_de_filtre_n_est_jamais_collee_dans_le_sql():
    where, parametres = clause_where(FiltresKpi(region="Tanger' OR '1'='1"))
    assert "Tanger" not in where
    assert parametres["region"] == "Tanger' OR '1'='1"


# --- Route /kpi/resume -------------------------------------------------------


def test_resume_avec_unites(client, monkeypatch):
    simuler(monkeypatch)
    reponse = client.get("/kpi/resume", headers=entetes())
    assert reponse.status_code == 200
    corps = reponse.json()
    assert corps["trafic_total"] == 365285.0
    assert corps["taux_coupure_moyen"] == 0.8
    assert corps["base_vide"] is False
    assert corps["unites"] == {
        "trafic_total": "Go",
        "taux_coupure_moyen": "%",
        "debit_moyen": "Mbit/s",
        "latence_moyenne": "ms",
        "disponibilite_moyenne": "%",
        "score_qos_moyen": "/100",
    }


def test_les_filtres_de_la_requete_arrivent_jusqu_a_la_lecture(client, monkeypatch):
    recus = simuler(monkeypatch)
    client.get(
        "/kpi/resume?debut=2026-11-01&fin=2026-11-07&region=Tanger&site=&cellule=CELL_001",
        headers=entetes(),
    )
    assert recus == [FiltresKpi(date(2026, 11, 1), date(2026, 11, 7), "Tanger", None, "CELL_001")]


def test_base_vide_invite_a_importer(client, monkeypatch):
    simuler(monkeypatch, resume=VIDE, base_vide=True)
    corps = client.get("/kpi/resume", headers=entetes()).json()
    assert corps["nb_mesures"] == 0
    assert corps["base_vide"] is True
    assert corps["trafic_total"] is None


def test_filtre_sans_resultat_n_est_pas_une_base_vide(client, monkeypatch):
    simuler(monkeypatch, resume=VIDE, base_vide=False)
    corps = client.get("/kpi/resume?region=Inconnue", headers=entetes()).json()
    assert corps["nb_mesures"] == 0
    assert corps["base_vide"] is False


def test_periode_inversee_refusee_avec_un_message(client, monkeypatch):
    simuler(monkeypatch)
    reponse = client.get("/kpi/resume?debut=2026-11-30&fin=2026-11-01", headers=entetes())
    assert reponse.status_code == 422
    assert reponse.json()["detail"].startswith("Période invalide")


def test_date_mal_ecrite_refusee(client, monkeypatch):
    simuler(monkeypatch)
    assert client.get("/kpi/resume?debut=01/11/2026", headers=entetes()).status_code == 422


@pytest.mark.parametrize("role", ["ANALYSTE", "RESPONSABLE", "ADMIN"])
def test_tous_les_roles_voient_le_tableau_de_bord(client, monkeypatch, role):
    simuler(monkeypatch)
    assert client.get("/kpi/resume", headers=entetes(role)).status_code == 200


def test_sans_jeton_refuse(client):
    assert client.get("/kpi/resume").status_code == 401


# --- Route /kpi/par-region ---------------------------------------------------


def test_par_region(client, monkeypatch):
    ligne = {**RESUME, "region": "Tanger", "nb_mesures": 180}
    del ligne["premiere_mesure"], ligne["derniere_mesure"]
    recus = []
    monkeypatch.setattr(
        depot, "par_region", lambda connexion, filtres: recus.append(filtres) or [ligne]
    )
    reponse = client.get("/kpi/par-region?site=S1", headers=entetes())
    assert reponse.status_code == 200
    assert reponse.json()[0]["region"] == "Tanger"
    assert recus == [FiltresKpi(site="S1")]


# --- Listes des filtres (US-18) ----------------------------------------------


class FausseConnexion:
    """Renvoie des lignes déjà triées, comme le ferait l'ORDER BY d'Oracle."""

    def __init__(self, lignes):
        self.lignes = lignes

    def execute(self, requete):
        return self

    def mappings(self):
        return self.lignes


def test_arborescence_regroupe_cellules_par_site_et_sites_par_region():
    lignes = [
        {"region": "Rabat", "code_site": "S3", "nom_site": "Site_Rabat_01", "code_cellule": "C5"},
        {"region": "Tanger", "code_site": "S1", "nom_site": "Site_Tanger_01", "code_cellule": "C1"},
        {"region": "Tanger", "code_site": "S1", "nom_site": "Site_Tanger_01", "code_cellule": "C2"},
        {"region": "Tanger", "code_site": "S2", "nom_site": None, "code_cellule": "C3"},
    ]
    assert depot.arborescence(FausseConnexion(lignes)) == [
        {
            "region": "Rabat",
            "sites": [{"code_site": "S3", "nom": "Site_Rabat_01", "cellules": ["C5"]}],
        },
        {
            "region": "Tanger",
            "sites": [
                {"code_site": "S1", "nom": "Site_Tanger_01", "cellules": ["C1", "C2"]},
                {"code_site": "S2", "nom": None, "cellules": ["C3"]},
            ],
        },
    ]


def test_arborescence_base_vide():
    assert depot.arborescence(FausseConnexion([])) == []


def test_route_filtres(client, monkeypatch):
    arbre = [{"region": "Tanger", "sites": [{"code_site": "S1", "nom": None, "cellules": ["C1"]}]}]
    monkeypatch.setattr(depot, "arborescence", lambda connexion: arbre)
    reponse = client.get("/kpi/filtres", headers=entetes("RESPONSABLE"))
    assert reponse.status_code == 200
    assert reponse.json() == arbre


def test_route_filtres_sans_jeton_refusee(client):
    assert client.get("/kpi/filtres").status_code == 401


# --- Courbes d'évolution (US-19) ---------------------------------------------


@pytest.mark.parametrize(
    "debut, fin, attendu",
    [
        (date(2026, 11, 1), date(2026, 11, 1), 1),
        (date(2026, 11, 1), date(2026, 11, 3), 3),
        (date(2026, 11, 1), date(2027, 1, 29), 90),
        (date(2026, 11, 1), None, None),
    ],
)
def test_duree_bornes_incluses(debut, fin, attendu):
    assert depot.duree_jours(debut, fin) == attendu


@pytest.mark.parametrize(
    "jours, horaires, attendu",
    [
        (1, True, "heure"),
        (3, True, "heure"),  # RG-DSH-02 : 3 jours donne horaire
        (3, False, "jour"),  # données journalières : on reste en journalier
        (4, True, "jour"),  # 4 jours donne journalier
        (90, True, "jour"),  # 90 jours donne journalier
        (91, True, "semaine"),  # 91 jours donne hebdomadaire
        (None, False, "jour"),  # base vide : aucune période connue
    ],
)
def test_granularite_rg_dsh_02(jours, horaires, attendu):
    assert depot.choisir_granularite(jours, horaires) == attendu


def simuler_evolution(monkeypatch, etendue=(None, None), horaires=True):
    recus = []
    point = {k: v for k, v in RESUME.items() if k not in ("premiere_mesure", "derniere_mesure")}
    point["instant"] = datetime(2026, 11, 1)

    def fausse_evolution(connexion, filtres, granularite):
        recus.append((filtres, granularite))
        return [point]

    monkeypatch.setattr(depot, "evolution", fausse_evolution)
    monkeypatch.setattr(depot, "etendue", lambda connexion, filtres: etendue)
    monkeypatch.setattr(depot, "donnees_horaires", lambda connexion, filtres: horaires)
    return recus


def granularite(client, chemin):
    return client.get(chemin, headers=entetes()).json()["granularite"]


def test_evolution_trois_jours_horaires(client, monkeypatch):
    recus = simuler_evolution(monkeypatch)
    reponse = client.get(
        "/kpi/evolution?debut=2026-11-01&fin=2026-11-03&region=Tanger", headers=entetes()
    )
    assert reponse.status_code == 200
    corps = reponse.json()
    assert corps["granularite"] == "heure"
    assert corps["unites"]["debit_moyen"] == "Mbit/s"
    assert corps["points"][0]["instant"].startswith("2026-11-01")
    assert recus == [
        (FiltresKpi(debut=date(2026, 11, 1), fin=date(2026, 11, 3), region="Tanger"), "heure")
    ]


def test_evolution_trois_jours_donnees_journalieres(client, monkeypatch):
    simuler_evolution(monkeypatch, horaires=False)
    assert granularite(client, "/kpi/evolution?debut=2026-11-01&fin=2026-11-03") == "jour"


def test_evolution_quatre_jours_et_plus(client, monkeypatch):
    simuler_evolution(monkeypatch)
    assert granularite(client, "/kpi/evolution?debut=2026-11-01&fin=2026-11-04") == "jour"
    assert granularite(client, "/kpi/evolution?debut=2026-11-01&fin=2027-01-29") == "jour"
    assert granularite(client, "/kpi/evolution?debut=2026-11-01&fin=2027-01-30") == "semaine"


def test_evolution_sans_periode_utilise_les_dates_des_mesures(client, monkeypatch):
    simuler_evolution(monkeypatch, etendue=(datetime(2026, 11, 1, 0), datetime(2026, 11, 1, 23)))
    assert granularite(client, "/kpi/evolution") == "heure"
    simuler_evolution(monkeypatch, etendue=(datetime(2026, 8, 1), datetime(2026, 11, 30)))
    assert granularite(client, "/kpi/evolution") == "semaine"


def test_evolution_granularite_imposee(client, monkeypatch):
    recus = simuler_evolution(monkeypatch)
    reponse = client.get(
        "/kpi/evolution?debut=2026-11-01&fin=2026-11-01&granularite=jour", headers=entetes()
    )
    assert reponse.json()["granularite"] == "jour"
    assert recus[0][1] == "jour"


def test_evolution_granularite_inconnue_refusee(client, monkeypatch):
    simuler_evolution(monkeypatch)
    assert client.get("/kpi/evolution?granularite=mois", headers=entetes()).status_code == 422


def test_evolution_periode_inversee_refusee(client, monkeypatch):
    simuler_evolution(monkeypatch)
    reponse = client.get("/kpi/evolution?debut=2026-11-30&fin=2026-11-01", headers=entetes())
    assert reponse.status_code == 422
    assert "Période invalide" in reponse.json()["detail"]
