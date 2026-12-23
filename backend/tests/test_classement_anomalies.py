"""Tests de US-25 (classer les anomalies par gravité) et US-26 (lister les anomalies actives),
sans base : le dépôt est simulé.

L'ordre (critique, moyenne, faible, puis mesure la plus récente) est calculé par Oracle ; il est
vérifié sur la vraie base. Ici : clause SQL des filtres, critères transmis, compteurs, pages,
validation et droits.
"""

from contextlib import contextmanager
from datetime import date, datetime

import pytest
from fastapi.testclient import TestClient

from app.anomalies import depot, routes
from app.anomalies.depot import CriteresAnomalies, clause_where
from app.base_de_donnees import get_moteur
from app.kpi.depot import FiltresKpi
from app.main import app
from app.securite.dependances import utilisateur_courant


def anomalie(id_anomalie, gravite, **champs):
    return {
        "id_anomalie": id_anomalie,
        "indicateur": "TAUX_COUPURE",
        "type_detection": "SEUIL",
        "gravite": gravite,
        "statut": "ACTIVE",
        "valeur_observee": 8.2,
        "valeur_reference": 5.0,
        "operateur": ">",
        "date_detection": datetime(2026, 12, 20, 9, 0),
        "date_mesure": datetime(2026, 11, 8),
        "code_cellule": "CELL_003",
        "code_site": "Site_Tanger_01",
        "region": "Tanger",
        "cause_probable": None,
        "action_recommandee": None,
        **champs,
    }


class FauxMoteur:
    @contextmanager
    def connect(self):
        yield "connexion"


# --- clause SQL des filtres (US-26) ---


def test_clause_par_defaut_anomalies_actives():
    assert clause_where(CriteresAnomalies()) == ("WHERE a.statut = :statut", {"statut": "ACTIVE"})


def test_clause_avec_tous_les_filtres():
    criteres = CriteresAnomalies(
        gravite="CRITIQUE",
        indicateur="DEBIT",
        type_detection="SEUIL",
        lieu_et_periode=FiltresKpi(
            debut=date(2026, 11, 1), fin=date(2026, 11, 30), region="Tanger", cellule="CELL_002"
        ),
    )
    where, parametres = clause_where(criteres)
    assert where == (
        "WHERE a.statut = :statut AND a.gravite = :gravite AND a.indicateur = :indicateur "
        "AND a.type_detection = :type_detection AND m.date_mesure >= :debut "
        "AND m.date_mesure < :fin_exclue AND r.nom = :region AND c.code_cellule = :cellule"
    )
    assert parametres == {
        "statut": "ACTIVE",
        "gravite": "CRITIQUE",
        "indicateur": "DEBIT",
        "type_detection": "SEUIL",
        "debut": date(2026, 11, 1),
        "fin_exclue": date(2026, 12, 1),  # le dernier jour est inclus
        "region": "Tanger",
        "cellule": "CELL_002",
    }


def test_compteurs_sans_le_filtre_de_gravite():
    criteres = CriteresAnomalies(gravite="FAIBLE", indicateur="LATENCE")
    where, parametres = clause_where(criteres, avec_gravite=False)
    assert "gravite" not in where and "gravite" not in parametres
    assert "a.indicateur = :indicateur" in where


# --- route GET /anomalies ---


@pytest.fixture
def appels(monkeypatch):
    appels = []

    def lister(connexion, criteres, decalage, taille):
        appels.append({"criteres": criteres, "decalage": decalage, "taille": taille})
        return [anomalie(3, "CRITIQUE"), anomalie(1, "FAIBLE", valeur_observee=2.5)]

    def compter(connexion, criteres):
        appels.append({"compteurs": criteres})
        return {"CRITIQUE": 1, "FAIBLE": 124}

    monkeypatch.setattr(depot, "lister_anomalies", lister)
    monkeypatch.setattr(depot, "compter_par_gravite", compter)
    monkeypatch.setattr(depot, "nombre_actives", lambda c: 125)
    return appels


def connecter(role):
    app.dependency_overrides[get_moteur] = FauxMoteur
    app.dependency_overrides[utilisateur_courant] = lambda: {
        "id_utilisateur": 1,
        "nom_utilisateur": "test",
        "role": role,
    }
    return TestClient(app)


@pytest.fixture(autouse=True)
def nettoyer():
    yield
    app.dependency_overrides.clear()


@pytest.mark.parametrize("role", ["ANALYSTE", "RESPONSABLE", "ADMIN"])
def test_liste_et_compteurs(appels, role):
    reponse = connecter(role).get("/anomalies")
    assert reponse.status_code == 200
    corps = reponse.json()
    # gravité absente de la base : 0 ; total des anomalies actives
    assert corps["compteurs"] == {"CRITIQUE": 1, "MOYENNE": 0, "FAIBLE": 124, "total": 125}
    assert [a["id_anomalie"] for a in corps["anomalies"]] == [3, 1]
    assert (corps["total"], corps["page"], corps["taille"], corps["nb_pages"]) == (125, 1, 50, 3)
    assert appels[1] == {"criteres": CriteresAnomalies(), "decalage": 0, "taille": 50}


def test_filtres_transmis(appels):
    reponse = connecter("RESPONSABLE").get(
        "/anomalies?gravite=CRITIQUE&statut=RESOLUE&indicateur=DEBIT&type_detection=SEUIL"
        "&debut=2026-11-01&fin=2026-11-30&region=Tanger&site=Site_Tanger_01&cellule=CELL_002"
    )
    assert reponse.status_code == 200
    assert appels[1]["criteres"] == CriteresAnomalies(
        statut="RESOLUE",
        gravite="CRITIQUE",
        indicateur="DEBIT",
        type_detection="SEUIL",
        lieu_et_periode=FiltresKpi(
            debut=date(2026, 11, 1),
            fin=date(2026, 11, 30),
            region="Tanger",
            site="Site_Tanger_01",
            cellule="CELL_002",
        ),
    )
    # total et nombre de pages : ceux de la gravité choisie
    assert (reponse.json()["total"], reponse.json()["nb_pages"]) == (1, 1)


def test_pages(appels):
    corps = connecter("ANALYSTE").get("/anomalies?page=3&taille=20").json()
    assert appels[1]["decalage"] == 40 and appels[1]["taille"] == 20
    assert (corps["page"], corps["taille"], corps["nb_pages"]) == (3, 20, 7)


@pytest.mark.parametrize(
    "requete",
    [
        "gravite=GRAVE",
        "gravite=critique",
        "statut=FERMEE",
        "indicateur=VITESSE",
        "type_detection=IA",
        "page=0",
        "taille=0",
        f"taille={routes.TAILLE_PAGE_MAX + 1}",
        "debut=2026-11-30&fin=2026-11-01",  # période inversée
        "debut=30/11/2026",
    ],
)
def test_filtre_invalide(appels, requete):
    assert connecter("ANALYSTE").get(f"/anomalies?{requete}").status_code == 422
    assert appels == []


@pytest.mark.parametrize("role", ["ANALYSTE", "RESPONSABLE", "ADMIN"])
def test_nombre_actives(appels, role):
    reponse = connecter(role).get("/anomalies/nombre-actives")
    assert reponse.status_code == 200
    assert reponse.json() == {"nombre": 125}
