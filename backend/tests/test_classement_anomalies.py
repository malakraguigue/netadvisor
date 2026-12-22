"""Tests de US-25 (classer les anomalies par gravité), sans base : le dépôt est simulé.

L'ordre (critique, moyenne, faible, puis mesure la plus récente) est calculé par Oracle ; il est
vérifié sur la vraie base. Ici : paramètres transmis, compteurs, validation et droits.
"""

from contextlib import contextmanager
from datetime import datetime

import pytest
from fastapi.testclient import TestClient

from app.anomalies import depot, routes
from app.base_de_donnees import get_moteur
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


@pytest.fixture
def appels(monkeypatch):
    appels = []

    def lister(connexion, statut, gravite, limite):
        appels.append({"statut": statut, "gravite": gravite, "limite": limite})
        return [anomalie(3, "CRITIQUE"), anomalie(1, "FAIBLE", valeur_observee=2.5)]

    monkeypatch.setattr(depot, "lister_anomalies", lister)
    monkeypatch.setattr(depot, "compter_par_gravite", lambda c, s: {"CRITIQUE": 1, "FAIBLE": 4})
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
    assert corps["compteurs"] == {"CRITIQUE": 1, "MOYENNE": 0, "FAIBLE": 4, "total": 5}
    assert [a["id_anomalie"] for a in corps["anomalies"]] == [3, 1]
    assert corps["limite"] == routes.LIMITE
    assert appels == [{"statut": "ACTIVE", "gravite": None, "limite": routes.LIMITE}]


def test_filtre_par_gravite_et_statut(appels):
    reponse = connecter("ANALYSTE").get("/anomalies?gravite=CRITIQUE&statut=RESOLUE")
    assert reponse.status_code == 200
    assert appels == [{"statut": "RESOLUE", "gravite": "CRITIQUE", "limite": routes.LIMITE}]


@pytest.mark.parametrize("requete", ["gravite=GRAVE", "gravite=critique", "statut=FERMEE"])
def test_filtre_invalide(appels, requete):
    assert connecter("ANALYSTE").get(f"/anomalies?{requete}").status_code == 422
    assert appels == []
