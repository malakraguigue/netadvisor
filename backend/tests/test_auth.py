"""Tests de la connexion (US-01), sans base : Oracle est remplacé par une fausse table."""

from contextlib import contextmanager
from datetime import UTC, datetime, timedelta

import jwt
import pytest
from fastapi.testclient import TestClient

from app.auth import depot, routes
from app.auth.jetons import creer_jeton
from app.base_de_donnees import get_moteur
from app.core.config import get_settings
from app.main import app
from app.securite.mots_de_passe import hacher

SECRET = "secret-de-test-0123456789abcdef0123456789abcdef"
MOT_DE_PASSE = "Reseau2026"
EMPREINTE = hacher(MOT_DE_PASSE)


class FausseTable:
    def __init__(self):
        self.comptes = [
            {"id_utilisateur": 1, "nom_utilisateur": "admin", "nom_complet": "Administrateur",
             "mot_de_passe_hash": EMPREINTE, "actif": 1, "role": "ADMIN"},
            {"id_utilisateur": 2, "nom_utilisateur": "dkhayar", "nom_complet": "Dounia Khayar",
             "mot_de_passe_hash": EMPREINTE, "actif": 1, "role": "ANALYSTE"},
            {"id_utilisateur": 3, "nom_utilisateur": "ancien", "nom_complet": "Ancien Compte",
             "mot_de_passe_hash": EMPREINTE, "actif": 0, "role": "RESPONSABLE"},
        ]
        self.connexions_notees = []

    def par_nom(self, connexion, nom):
        trouves = [c for c in self.comptes if c["nom_utilisateur"].lower() == nom.lower()]
        return dict(trouves[0]) if trouves else None

    def par_id(self, connexion, id_utilisateur):
        return next((dict(c) for c in self.comptes if c["id_utilisateur"] == id_utilisateur), None)

    def noter(self, connexion, id_utilisateur):
        self.connexions_notees.append(id_utilisateur)


class FauxMoteur:
    @contextmanager
    def begin(self):
        yield None

    @contextmanager
    def connect(self):
        yield None


@pytest.fixture
def table(monkeypatch):
    monkeypatch.setenv("JWT_SECRET", SECRET)
    monkeypatch.setenv("JWT_EXPIRE_MINUTES", "30")
    get_settings.cache_clear()
    fausse = FausseTable()
    monkeypatch.setattr(depot, "trouver_pour_connexion", fausse.par_nom)
    monkeypatch.setattr(depot, "trouver_par_id", fausse.par_id)
    monkeypatch.setattr(depot, "noter_connexion", fausse.noter)
    app.dependency_overrides[get_moteur] = FauxMoteur
    yield fausse
    app.dependency_overrides.pop(get_moteur, None)
    get_settings.cache_clear()


client = TestClient(app)


def connecter(nom, mot_de_passe=MOT_DE_PASSE):
    return client.post("/auth/login", json={"nom_utilisateur": nom, "mot_de_passe": mot_de_passe})


def test_connexion_reussie_renvoie_un_jeton_avec_le_role(table):
    reponse = connecter("dkhayar")
    assert reponse.status_code == 200
    corps = reponse.json()
    assert corps["utilisateur"] == {
        "id_utilisateur": 2, "nom_utilisateur": "dkhayar",
        "nom_complet": "Dounia Khayar", "role": "ANALYSTE",
    }
    assert corps["expire_dans"] == 30 * 60
    contenu = jwt.decode(corps["jeton"], SECRET, algorithms=["HS256"])
    assert contenu["role"] == "ANALYSTE" and contenu["sub"] == "2"
    assert contenu["exp"] - contenu["iat"] == 30 * 60
    assert table.connexions_notees == [2]


def test_reponse_sans_empreinte_du_mot_de_passe(table):
    assert "mot_de_passe_hash" not in connecter("dkhayar").text


def test_identifiant_sans_tenir_compte_des_majuscules(table):
    assert connecter("DKhayar").status_code == 200


def test_meme_message_pour_identifiant_inconnu_et_mot_de_passe_faux(table):
    inconnu = connecter("personne")
    faux = connecter("dkhayar", "Mauvais2026")
    assert inconnu.status_code == faux.status_code == 401
    assert inconnu.json() == faux.json() == {"detail": routes.MESSAGE_IDENTIFIANTS_INVALIDES}
    assert table.connexions_notees == []


def test_compte_desactive_refuse(table):
    reponse = connecter("ancien")
    assert reponse.status_code == 403
    assert reponse.json()["detail"] == routes.MESSAGE_COMPTE_DESACTIVE
    assert table.connexions_notees == []


def test_compte_desactive_avec_mauvais_mot_de_passe_ne_revele_rien(table):
    reponse = connecter("ancien", "Mauvais2026")
    assert reponse.status_code == 401
    assert reponse.json()["detail"] == routes.MESSAGE_IDENTIFIANTS_INVALIDES


def test_route_protegee_sans_jeton_refusee(table):
    assert client.get("/utilisateurs").status_code == 401
    assert client.get("/imports").status_code == 401


def test_route_protegee_avec_jeton_falsifie_refusee(table):
    contenu = {"sub": "1", "role": "ADMIN", "exp": datetime.now(UTC) + timedelta(minutes=5)}
    jeton = jwt.encode(contenu, "un-autre-secret-0123456789abcdef0123456789", algorithm="HS256")
    reponse = client.get("/utilisateurs", headers={"Authorization": f"Bearer {jeton}"})
    assert reponse.status_code == 401


def test_jeton_expire_refuse(table):
    contenu = {"sub": "1", "role": "ADMIN", "exp": datetime.now(UTC) - timedelta(seconds=1)}
    jeton = jwt.encode(contenu, SECRET, algorithm="HS256")
    reponse = client.post("/auth/renouveler", headers={"Authorization": f"Bearer {jeton}"})
    assert reponse.status_code == 401


def test_jeton_valide_donne_acces_selon_le_role(table):
    jeton = connecter("dkhayar").json()["jeton"]
    # Analyste connecté : authentifié, mais la gestion des comptes reste réservée à l'admin
    reponse = client.get("/utilisateurs", headers={"Authorization": f"Bearer {jeton}"})
    assert reponse.status_code == 403


def test_renouveler_prolonge_la_session(table):
    jeton = creer_jeton(2, "dkhayar", "ANALYSTE")
    reponse = client.post("/auth/renouveler", headers={"Authorization": f"Bearer {jeton}"})
    assert reponse.status_code == 200
    assert reponse.json()["utilisateur"]["nom_utilisateur"] == "dkhayar"


def test_renouveler_refuse_un_compte_desactive_entre_temps(table):
    jeton = creer_jeton(2, "dkhayar", "ANALYSTE")
    table.comptes[1]["actif"] = 0
    reponse = client.post("/auth/renouveler", headers={"Authorization": f"Bearer {jeton}"})
    assert reponse.status_code == 401
    assert reponse.json()["detail"] == routes.MESSAGE_SESSION_TERMINEE
