"""Tests de la création de compte (US-03), sans base : Oracle est remplacé par une fausse table."""
from contextlib import contextmanager
from datetime import datetime

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.exc import IntegrityError

from app.base_de_donnees import get_moteur
from app.main import app
from app.securite.dependances import utilisateur_courant
from app.utilisateurs import depot
from app.utilisateurs.routes import MESSAGE_IDENTIFIANT_PRIS

ADMIN = {"id_utilisateur": 1, "nom_utilisateur": "admin", "role": "ADMIN"}
ANALYSTE = {"id_utilisateur": 2, "nom_utilisateur": "analyste", "role": "ANALYSTE"}

DONNEES = {
    "nom_complet": "Dounia Khayar",
    "nom_utilisateur": "dkhayar",
    "mot_de_passe": "Reseau2026",
    "role": "ANALYSTE",
}


class FausseTable:
    """Joue le rôle de la table UTILISATEUR (avec ses empreintes, pour vérifier ce qui est stocké)."""

    def __init__(self):
        self.lignes = [
            {"id_utilisateur": 1, "nom_utilisateur": "admin", "nom_complet": "Administrateur",
             "mot_de_passe_hash": "$2b$12$x", "role": "ADMIN", "actif": 1,
             "date_creation": datetime(2026, 1, 1), "derniere_connexion": None}
        ]

    def public(self, ligne):
        return {k: v for k, v in ligne.items() if k != "mot_de_passe_hash"}

    def creer(self, connexion, nom_utilisateur, nom_complet, mot_de_passe_hash, code_role):
        if any(l["nom_utilisateur"].lower() == nom_utilisateur.lower() for l in self.lignes):
            raise depot.IdentifiantDejaUtilise(nom_utilisateur)
        ligne = {"id_utilisateur": len(self.lignes) + 1, "nom_utilisateur": nom_utilisateur,
                 "nom_complet": nom_complet, "mot_de_passe_hash": mot_de_passe_hash, "role": code_role,
                 "actif": 1, "date_creation": datetime(2026, 12, 14), "derniere_connexion": None}
        self.lignes.append(ligne)
        return self.public(ligne)

    def lister(self, connexion):
        return [self.public(l) for l in reversed(self.lignes)]


class FauxMoteur:
    @contextmanager
    def begin(self):
        yield None

    @contextmanager
    def connect(self):
        yield None


@pytest.fixture
def table(monkeypatch):
    table = FausseTable()
    monkeypatch.setattr(depot, "creer_utilisateur", table.creer)
    monkeypatch.setattr(depot, "lister_utilisateurs", table.lister)
    return table


@pytest.fixture
def client(table):
    app.dependency_overrides[get_moteur] = FauxMoteur
    app.dependency_overrides[utilisateur_courant] = lambda: ADMIN
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_creation_puis_compte_dans_la_liste(client, table):
    reponse = client.post("/utilisateurs", json=DONNEES)
    assert reponse.status_code == 201
    compte = reponse.json()
    assert compte["nom_utilisateur"] == "dkhayar"
    assert compte["role"] == "ANALYSTE"
    assert compte["actif"] is True

    liste = client.get("/utilisateurs").json()
    assert "dkhayar" in [c["nom_utilisateur"] for c in liste]


def test_mot_de_passe_stocke_hache_et_jamais_renvoye(client, table):
    reponse = client.post("/utilisateurs", json=DONNEES)
    stocke = table.lignes[-1]["mot_de_passe_hash"]
    assert stocke.startswith("$2b$") and stocke != DONNEES["mot_de_passe"]
    for texte in (reponse.text, client.get("/utilisateurs").text):
        assert "mot_de_passe" not in texte
        assert DONNEES["mot_de_passe"] not in texte


@pytest.mark.parametrize("identifiant", ["dkhayar", "DKhayar", "  dkhayar  "])
def test_identifiant_deja_utilise_refuse_avec_message_clair(client, table, identifiant):
    client.post("/utilisateurs", json=DONNEES)
    reponse = client.post("/utilisateurs", json={**DONNEES, "nom_utilisateur": identifiant})
    assert reponse.status_code == 409
    assert reponse.json()["detail"] == MESSAGE_IDENTIFIANT_PRIS
    assert len(table.lignes) == 2


@pytest.mark.parametrize("mot_de_passe", ["Ab1", "reseau2026", "RESEAU2026", "ReseauTelecom"])
def test_mot_de_passe_trop_faible_refuse(client, table, mot_de_passe):
    reponse = client.post("/utilisateurs", json={**DONNEES, "mot_de_passe": mot_de_passe})
    assert reponse.status_code == 422
    assert "Le mot de passe doit contenir" in reponse.text
    assert len(table.lignes) == 1


@pytest.mark.parametrize(
    "champ, valeur",
    [("role", "CHEF"), ("nom_utilisateur", "ab"), ("nom_utilisateur", "malak raguigue"),
     ("nom_complet", "   "), ("nom_utilisateur", "x" * 51)],
)
def test_donnees_invalides_refusees(client, table, champ, valeur):
    assert client.post("/utilisateurs", json={**DONNEES, champ: valeur}).status_code == 422
    assert len(table.lignes) == 1


def test_role_en_minuscules_accepte(client, table):
    reponse = client.post("/utilisateurs", json={**DONNEES, "role": "responsable"})
    assert reponse.status_code == 201
    assert reponse.json()["role"] == "RESPONSABLE"


def test_reserve_a_l_administrateur(client, table):
    app.dependency_overrides[utilisateur_courant] = lambda: ANALYSTE
    assert client.post("/utilisateurs", json=DONNEES).status_code == 403
    assert client.get("/utilisateurs").status_code == 403
    assert len(table.lignes) == 1


def test_sans_connexion_refuse(client, table, monkeypatch):
    monkeypatch.delenv("NETADVISOR_AUTH_DEV", raising=False)
    del app.dependency_overrides[utilisateur_courant]
    assert client.post("/utilisateurs", json=DONNEES).status_code == 401
    assert len(table.lignes) == 1


# ------------------------------------------- dépôt : traduction de l'erreur Oracle


class FausseConnexion:
    """Répond aux requêtes du dépôt ; l'INSERT échoue comme si un autre admin venait de créer le compte."""

    class Resultat:
        def __init__(self, valeur):
            self.valeur = valeur

        def scalar(self):
            return self.valeur

        def scalar_one(self):
            return self.valeur

    def __init__(self, message_oracle):
        self.message_oracle = message_oracle

    def execute(self, requete, parametres=None):
        sql = str(requete)
        if "FROM netadvisor_owner.role" in sql:
            return self.Resultat(1)
        if "COUNT(*)" in sql:
            return self.Resultat(0)
        raise IntegrityError(sql, parametres, Exception(self.message_oracle))


def test_contrainte_unique_oracle_traduite():
    connexion = FausseConnexion("ORA-00001: unique constraint (NETADVISOR_OWNER.UK_UTILISATEUR_NOM) violated")
    with pytest.raises(depot.IdentifiantDejaUtilise):
        depot.creer_utilisateur(connexion, "dkhayar", "Dounia", "$2b$12$x", "ANALYSTE")


def test_autre_erreur_oracle_non_masquee():
    connexion = FausseConnexion("ORA-01400: cannot insert NULL")
    with pytest.raises(IntegrityError):
        depot.creer_utilisateur(connexion, "dkhayar", "Dounia", "$2b$12$x", "ANALYSTE")
