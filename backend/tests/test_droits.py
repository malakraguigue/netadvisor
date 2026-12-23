"""Tests de l'accès selon le rôle (US-02), avec de vrais jetons JWT et sans base."""

from contextlib import contextmanager

import pytest
from fastapi.testclient import TestClient

from app.auth.jetons import creer_jeton
from app.base_de_donnees import get_moteur
from app.core.config import get_settings
from app.main import app
from app.securite.matrice import DROITS, peut

SECRET = "secret-de-test-0123456789abcdef0123456789abcdef"
ROLES = ("ANALYSTE", "RESPONSABLE", "ADMIN")
# Seules routes accessibles sans jeton
PUBLIQUES = {("POST", "/auth/login"), ("GET", "/health")}

CSV = b"date_mesure;code_cellule\n"
NOUVEAU_COMPTE = {
    "nom_complet": "Test",
    "nom_utilisateur": "test",
    "mot_de_passe": "Reseau2026",
    "role": "ANALYSTE",
}


class FauxMoteur:
    """Moteur sans base : une route autorisée échoue plus loin (500), ce qui suffit ici."""

    @contextmanager
    def begin(self):
        yield None

    @contextmanager
    def connect(self):
        yield None


@pytest.fixture(autouse=True)
def environnement(monkeypatch):
    monkeypatch.setenv("JWT_SECRET", SECRET)
    get_settings.cache_clear()
    app.dependency_overrides[get_moteur] = FauxMoteur
    yield
    app.dependency_overrides.clear()
    get_settings.cache_clear()


client = TestClient(app, raise_server_exceptions=False)


def entetes(role):
    return {"Authorization": f"Bearer {creer_jeton(1, 'test', role)}"}


def appeler(methode, chemin, role=None):
    options = {"headers": entetes(role) if role else {}}
    if (methode, chemin) == ("POST", "/imports"):
        options["files"] = {"fichier": ("kpi.csv", CSV, "text/csv")}
    elif (methode, chemin) == ("POST", "/utilisateurs"):
        options["json"] = NOUVEAU_COMPTE
    elif (methode, chemin) == ("PATCH", "/utilisateurs/1"):
        options["json"] = {"actif": False}
    elif chemin.startswith(("/seuils", "/parametres-detection")) and methode != "GET":
        options["json"] = {"valeur": 1}
    return client.request(methode, chemin, **options)


# Valeur d'exemple de chaque partie variable d'un chemin
IDENTIFIANTS_EXEMPLE = {
    "{id_import}": "1", "{id_utilisateur}": "1", "{id_seuil}": "1", "{id_reco}": "1",
    "{code}": "NB_JOURS_HISTORIQUE",
}


def routes_de_l_api():
    """Toutes les routes de l'API, lues dans sa documentation OpenAPI (identifiant : 1)."""
    for chemin, operations in app.openapi()["paths"].items():
        for methode in operations:
            for variable, exemple in IDENTIFIANTS_EXEMPLE.items():
                chemin = chemin.replace(variable, exemple)
            yield methode.upper(), chemin


@pytest.mark.parametrize(("methode", "chemin"), sorted(set(routes_de_l_api())))
# Garde-fou : une route ajoutée plus tard sans contrôle d'accès fera échouer ce test
def test_toute_route_non_publique_exige_un_jeton(methode, chemin):
    assert "{" not in chemin, f"identifiant d'exemple à ajouter pour {chemin}"
    if (methode, chemin) in PUBLIQUES:
        pytest.skip("route publique")
    assert appeler(methode, chemin).status_code == 401


# (méthode, chemin, rôles autorisés) pour les routes qui existent aujourd'hui
ACCES = [
    ("GET", "/utilisateurs", {"ADMIN"}),
    ("POST", "/utilisateurs", {"ADMIN"}),
    ("PATCH", "/utilisateurs/1", {"ADMIN"}),  # US-04 : modifier ou désactiver un compte
    # US-22 : seuils d'alerte et paramètres de détection
    ("GET", "/seuils", {"ADMIN"}),
    ("POST", "/seuils", {"ADMIN"}),
    ("PATCH", "/seuils/1", {"ADMIN"}),
    ("GET", "/parametres-detection", {"ADMIN"}),
    ("PATCH", "/parametres-detection/NB_JOURS_HISTORIQUE", {"ADMIN"}),
    ("GET", "/anomalies", {"ANALYSTE", "RESPONSABLE", "ADMIN"}),  # US-25 : anomalies par gravité
    ("GET", "/anomalies/nombre-actives", {"ANALYSTE", "RESPONSABLE", "ADMIN"}),  # US-26
    ("POST", "/anomalies/detection/1", {"ANALYSTE", "ADMIN"}),  # US-23 : relancer la détection
    # Historique des imports et rapports de qualité : en lecture pour les trois rôles
    ("GET", "/imports", {"ANALYSTE", "RESPONSABLE", "ADMIN"}),
    ("GET", "/imports/1/rapport", {"ANALYSTE", "RESPONSABLE", "ADMIN"}),
    ("GET", "/imports/1/rejets", {"ANALYSTE", "RESPONSABLE", "ADMIN"}),
    ("GET", "/imports/1/rapport.csv", {"ANALYSTE", "RESPONSABLE", "ADMIN"}),
    ("POST", "/imports", {"ANALYSTE", "ADMIN"}),
    ("GET", "/imports/1/progression", {"ANALYSTE", "ADMIN"}),
    ("GET", "/exports/filtres", {"ANALYSTE", "ADMIN"}),
    ("GET", "/exports/donnees.csv", {"ANALYSTE", "ADMIN"}),
    # US-14 : variation des mesures, lue par le tableau de bord
    ("GET", "/kpi/variations", {"ANALYSTE", "RESPONSABLE", "ADMIN"}),
]


@pytest.mark.parametrize(("methode", "chemin", "autorises"), ACCES)
@pytest.mark.parametrize("role", ROLES)
def test_acces_selon_le_role(methode, chemin, autorises, role):
    code = appeler(methode, chemin, role).status_code
    if role in autorises:
        assert code not in (401, 403), f"{role} devrait accéder à {methode} {chemin}"
    else:
        assert code == 403, f"{role} ne devrait pas accéder à {methode} {chemin}"


# Règles de gestion : le responsable technique consulte l'historique et les rapports de qualité
# (en lecture), mais il n'importe pas de fichier et n'exporte pas les données.
@pytest.mark.parametrize(
    ("methode", "chemin"), [("POST", "/imports"), ("GET", "/exports/donnees.csv")]
)
def test_responsable_ni_import_ni_export(methode, chemin):
    assert appeler(methode, chemin, "RESPONSABLE").status_code == 403


def test_jeton_avec_role_inconnu_refuse():
    assert appeler("POST", "/imports", "INVITE").status_code == 403


def test_criteres_du_ticket_dans_la_matrice():
    assert not peut("ANALYSTE", "administration")  # pas de gestion des comptes
    assert not peut("RESPONSABLE", "imports")
    assert peut("RESPONSABLE", "historique_imports")  # en lecture (règles de gestion)
    assert not peut("RESPONSABLE", "administration")
    assert all(peut("ADMIN", fonction) for fonction in DROITS)
