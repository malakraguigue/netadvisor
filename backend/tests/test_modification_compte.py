"""Tests de US-04 (modifier ou désactiver un compte), sans base : Oracle est remplacé par une
fausse table."""

from contextlib import contextmanager
from datetime import datetime

import pytest
from fastapi.testclient import TestClient

from app.base_de_donnees import get_moteur
from app.main import app
from app.securite.dependances import utilisateur_courant
from app.utilisateurs import depot_modification as depot
from app.utilisateurs import routes_modification as routes

DATE = datetime(2026, 12, 1, 9, 0)


def compte(id_utilisateur, nom, role, actif=True):
    return {
        "id_utilisateur": id_utilisateur, "nom_utilisateur": nom, "nom_complet": nom.title(),
        "role": role, "actif": 1 if actif else 0, "date_creation": DATE, "derniere_connexion": None,
    }


class FausseTable:
    def __init__(self):
        self.comptes = {
            1: compte(1, "admin", "ADMIN"),
            2: compte(2, "dkhayar", "ANALYSTE"),
            3: compte(3, "ancien", "RESPONSABLE", actif=False),
        }
        self.journal = []

    def trouver(self, connexion, id_utilisateur):
        trouve = self.comptes.get(id_utilisateur)
        return dict(trouve) if trouve else None

    def admins_actifs(self, connexion):
        return [i for i, c in self.comptes.items() if c["role"] == "ADMIN" and c["actif"]]

    def mettre_a_jour(self, connexion, id_utilisateur, nom_complet, code_role, actif):
        self.comptes[id_utilisateur].update(
            nom_complet=nom_complet, role=code_role, actif=1 if actif else 0
        )

    def journaliser(self, connexion, id_auteur, action, id_compte, avant, apres):
        self.journal.append((id_auteur, action, id_compte, avant, apres))


class FauxMoteur:
    @contextmanager
    def begin(self):
        yield None


@pytest.fixture
def table(monkeypatch):
    fausse = FausseTable()
    for nom in ("trouver", "admins_actifs", "mettre_a_jour", "journaliser"):
        monkeypatch.setattr(depot, nom, getattr(fausse, nom))
    app.dependency_overrides[get_moteur] = FauxMoteur
    app.dependency_overrides[utilisateur_courant] = lambda: {"id_utilisateur": 1, "role": "ADMIN"}
    yield fausse
    app.dependency_overrides.clear()


client = TestClient(app)


def modifier(id_utilisateur, **champs):
    return client.patch(f"/utilisateurs/{id_utilisateur}", json=champs)


def test_modifier_le_nom_et_le_role(table):
    reponse = modifier(2, nom_complet="  Dounia   Khayar ", role="responsable")
    assert reponse.status_code == 200
    corps = reponse.json()
    assert corps["nom_complet"] == "Dounia Khayar" and corps["role"] == "RESPONSABLE"
    assert corps["nom_utilisateur"] == "dkhayar"  # l'identifiant ne change pas
    assert "mot_de_passe_hash" not in reponse.text
    assert table.journal == [(
        1, "COMPTE_MODIFIE", 2,
        {"nom_complet": "Dkhayar", "role": "ANALYSTE", "actif": True},
        {"nom_complet": "Dounia Khayar", "role": "RESPONSABLE", "actif": True},
    )]


def test_desactiver_puis_reactiver(table):
    reponse = modifier(2, actif=False)
    assert reponse.status_code == 200 and reponse.json()["actif"] is False
    assert modifier(2, actif=True).json()["actif"] is True
    assert [action for _, action, *_ in table.journal] == ["COMPTE_DESACTIVE", "COMPTE_REACTIVE"]


def test_rien_a_changer_ne_trace_rien(table):
    assert modifier(2, role="ANALYSTE").status_code == 200
    assert table.journal == []


def test_compte_inconnu(table):
    reponse = modifier(99, actif=False)
    assert reponse.status_code == 404
    assert reponse.json()["detail"] == routes.MESSAGE_INTROUVABLE


@pytest.mark.parametrize(("champs", "message"), [
    ({"actif": False}, routes.MESSAGE_SOI_MEME_DESACTIVE),
    ({"role": "ANALYSTE"}, routes.MESSAGE_SOI_MEME_ROLE),
])
def test_l_administrateur_ne_peut_pas_se_bloquer_lui_meme(table, champs, message):
    reponse = modifier(1, **champs)
    assert reponse.status_code == 409
    assert reponse.json()["detail"] == message
    assert table.comptes[1]["actif"] == 1 and table.comptes[1]["role"] == "ADMIN"


@pytest.mark.parametrize("champs", [{"actif": False}, {"role": "RESPONSABLE"}])
def test_il_reste_toujours_un_administrateur_actif(table, champs):
    # Un deuxième administrateur (id 4) agit sur le premier, qui est le seul autre admin actif
    table.comptes[4] = compte(4, "admin2", "ADMIN")
    app.dependency_overrides[utilisateur_courant] = lambda: {"id_utilisateur": 4, "role": "ADMIN"}
    assert modifier(1, **champs).status_code == 200  # il reste admin2
    table.comptes[1].update(role="ADMIN", actif=1)
    table.comptes[4]["actif"] = 0  # admin2 désactivé entre-temps : admin est le dernier
    reponse = modifier(1, **champs)
    assert reponse.status_code == 409
    assert reponse.json()["detail"] == routes.MESSAGE_DERNIER_ADMIN


def test_le_nom_peut_changer_pour_soi_meme(table):
    assert modifier(1, nom_complet="Administratrice").json()["nom_complet"] == "Administratrice"


@pytest.mark.parametrize("corps", [
    {}, {"nom_complet": "   "}, {"nom_complet": "x" * 101}, {"role": "INVITE"},
    {"actif": "peut-être"},
])
def test_donnees_invalides(table, corps):
    assert client.patch("/utilisateurs/2", json=corps).status_code == 422
    assert table.journal == []


@pytest.mark.parametrize("role", ["ANALYSTE", "RESPONSABLE"])
def test_reserve_a_l_administrateur(table, role):
    app.dependency_overrides[utilisateur_courant] = lambda: {"id_utilisateur": 2, "role": role}
    assert modifier(3, actif=True).status_code == 403
    assert table.comptes[3]["actif"] == 0
