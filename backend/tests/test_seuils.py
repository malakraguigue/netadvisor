"""Tests de US-22 (configurer les seuils d'alerte), sans base : Oracle est remplacé par une fausse
table remplie avec les seuils de départ (04_donnees_depart.sql)."""

from contextlib import contextmanager
from datetime import datetime

import pytest
from fastapi.testclient import TestClient

from app.base_de_donnees import get_moteur
from app.main import app
from app.securite.dependances import utilisateur_courant
from app.seuils import depot, routes
from app.seuils.regles import erreur_coherence, erreur_parametre, erreur_valeur

# --- règles, sans API ---


def s(operateur, valeur, gravite):
    return {"operateur": operateur, "valeur": valeur, "gravite": gravite}


def test_seuils_de_depart_coherents():
    coupure = [s(">", 2, "FAIBLE"), s(">=", 3, "MOYENNE"), s(">", 5, "CRITIQUE")]
    assert erreur_coherence(coupure) is None
    assert erreur_coherence([s("<", 99, "MOYENNE"), s("<", 95, "CRITIQUE")]) is None


@pytest.mark.parametrize(
    ("seuils", "morceau"),
    [
        ([s(">", 5, "MOYENNE"), s(">", 3, "CRITIQUE")], "plus loin"),
        ([s(">", 3, "MOYENNE"), s(">", 3, "CRITIQUE")], "plus loin"),
        ([s("<", 95, "MOYENNE"), s("<", 99, "CRITIQUE")], "plus loin"),
        ([s(">", 2, "FAIBLE"), s(">", 4, "FAIBLE")], "déjà un seuil actif de gravité faible"),
        ([s(">", 100, "MOYENNE"), s("<", 50, "CRITIQUE")], "même sens"),
    ],
)
def test_seuils_incoherents(seuils, morceau):
    assert morceau in erreur_coherence(seuils)


@pytest.mark.parametrize(
    ("indicateur", "operateur", "valeur", "morceau"),
    [
        ("TAUX_COUPURE", ">", 0, "supérieur à 0"),
        ("TAUX_COUPURE", ">", -1, "supérieur à 0"),
        ("TAUX_COUPURE", ">", 101, "100 %"),
        ("DISPONIBILITE", "<", 100.5, "100 %"),
        ("TAUX_COUPURE", "<", 2, "« > » ou « >= »"),
        ("DEBIT", ">=", 10, "« < » ou « <= »"),
        ("TAUX_COUPURE", ">", float("nan"), "supérieur à 0"),
    ],
)
def test_valeur_invalide(indicateur, operateur, valeur, morceau):
    assert morceau in erreur_valeur(indicateur, operateur, valeur)


def test_trafic_accepte_les_deux_sens():
    assert (
        erreur_valeur(
            "TRAFIC",
            ">",
            500,
        )
        is None
    )
    assert erreur_valeur("TRAFIC", "<", 1) is None


@pytest.mark.parametrize(
    ("code", "valeur", "valide"),
    [
        ("BAISSE_DEBIT_PCT", 40, True),
        ("BAISSE_DEBIT_PCT", 0, False),
        ("BAISSE_DEBIT_PCT", 100, False),
        ("MULT_TAUX_COUPURE", 2, True),
        ("MULT_TAUX_COUPURE", 1, False),
        ("NB_JOURS_HISTORIQUE", 7, True),
        ("NB_JOURS_HISTORIQUE", 7.5, False),
        ("NB_JOURS_HISTORIQUE", 0, False),
        ("NB_JOURS_HISTORIQUE", 91, False),
    ],
)
def test_parametres(code, valeur, valide):
    assert (erreur_parametre(code, valeur) is None) == valide


# --- API, avec une fausse table ---

DEPART = [
    ("TAUX_COUPURE", ">", 2, "FAIBLE"),
    ("TAUX_COUPURE", ">=", 3, "MOYENNE"),
    ("TAUX_COUPURE", ">", 5, "CRITIQUE"),
    ("DEBIT", "<", 10, "MOYENNE"),
    ("LATENCE", ">", 100, "MOYENNE"),
    ("DISPONIBILITE", "<", 99, "MOYENNE"),
    ("DISPONIBILITE", "<", 95, "CRITIQUE"),
]


class FausseTable:
    def __init__(self):
        self.seuils = {
            i: {
                "id_seuil": i,
                "indicateur": ind,
                "operateur": op,
                "valeur": float(v),
                "gravite": g,
                "actif": True,
            }
            for i, (ind, op, v, g) in enumerate(DEPART, start=1)
        }
        self.parametres = {
            "BAISSE_DEBIT_PCT": 40.0,
            "MULT_TAUX_COUPURE": 2.0,
            "NB_JOURS_HISTORIQUE": 7.0,
        }
        self.journal = []

    def lister_seuils(self, connexion):
        return [dict(x) for x in self.seuils.values()]

    def seuils_de_l_indicateur(self, connexion, indicateur):
        return [dict(x) for x in self.seuils.values() if x["indicateur"] == indicateur]

    def trouver_seuil(self, connexion, id_seuil):
        trouve = self.seuils.get(id_seuil)
        return dict(trouve) if trouve else None

    def creer_seuil(self, connexion, seuil):
        id_seuil = max(self.seuils) + 1
        self.seuils[id_seuil] = {"id_seuil": id_seuil, **seuil, "actif": True}
        return id_seuil

    def mettre_a_jour_seuil(self, connexion, id_seuil, seuil):
        self.seuils[id_seuil].update(
            {k: seuil[k] for k in ("operateur", "valeur", "gravite", "actif")}
        )

    def _parametre(self, code):
        return {
            "code": code,
            "libelle": code.lower(),
            "valeur": self.parametres[code],
            "date_maj": datetime(2026, 12, 1),
        }

    def lister_parametres(self, connexion):
        return [self._parametre(code) for code in self.parametres]

    def trouver_parametre(self, connexion, code):
        return self._parametre(code) if code in self.parametres else None

    def mettre_a_jour_parametre(self, connexion, code, valeur):
        self.parametres[code] = valeur

    def journaliser(self, connexion, id_auteur, action, table, id_ligne, avant, apres):
        self.journal.append((id_auteur, action, table, id_ligne, avant, apres))


class FauxMoteur:
    @contextmanager
    def begin(self):
        yield None

    @contextmanager
    def connect(self):
        yield None


@pytest.fixture
def table(monkeypatch):
    fausse = FausseTable()
    for nom in (
        "lister_seuils",
        "seuils_de_l_indicateur",
        "trouver_seuil",
        "creer_seuil",
        "mettre_a_jour_seuil",
        "lister_parametres",
        "trouver_parametre",
        "mettre_a_jour_parametre",
        "journaliser",
    ):
        monkeypatch.setattr(depot, nom, getattr(fausse, nom))
    app.dependency_overrides[get_moteur] = FauxMoteur
    app.dependency_overrides[utilisateur_courant] = lambda: {"id_utilisateur": 1, "role": "ADMIN"}
    yield fausse
    app.dependency_overrides.clear()


client = TestClient(app)


def test_lister_les_seuils(table):
    reponse = client.get("/seuils")
    assert reponse.status_code == 200
    assert len(reponse.json()) == 7
    assert reponse.json()[0] == {
        "id_seuil": 1,
        "indicateur": "TAUX_COUPURE",
        "operateur": ">",
        "valeur": 2.0,
        "gravite": "FAIBLE",
        "actif": True,
    }


def test_modifier_la_valeur_d_un_seuil(table):
    reponse = client.patch("/seuils/1", json={"valeur": 2.5})
    assert reponse.status_code == 200 and reponse.json()["valeur"] == 2.5
    assert table.journal == [
        (
            1,
            "SEUIL_MODIFIE",
            "SEUIL",
            1,
            {
                "indicateur": "TAUX_COUPURE",
                "operateur": ">",
                "valeur": 2.0,
                "gravite": "FAIBLE",
                "actif": True,
            },
            {
                "indicateur": "TAUX_COUPURE",
                "operateur": ">",
                "valeur": 2.5,
                "gravite": "FAIBLE",
                "actif": True,
            },
        )
    ]


def test_valeur_arrondie_a_deux_decimales(table):
    assert client.patch("/seuils/4", json={"valeur": 12.3456}).json()["valeur"] == 12.35


def test_seuil_qui_croise_une_autre_gravite_refuse(table):
    # Le seuil faible du taux de coupure (2) ne peut pas passer au-dessus du moyen (3)
    reponse = client.patch("/seuils/1", json={"valeur": 4})
    assert reponse.status_code == 409
    assert "plus loin" in reponse.json()["detail"]
    assert table.seuils[1]["valeur"] == 2.0 and table.journal == []


def test_sens_contraire_a_l_indicateur_refuse(table):
    reponse = client.patch("/seuils/4", json={"operateur": ">"})
    assert reponse.status_code == 422
    assert "« < » ou « <= »" in reponse.json()["detail"]


def test_desactiver_puis_reactiver(table):
    assert client.patch("/seuils/3", json={"actif": False}).json()["actif"] is False
    assert client.patch("/seuils/3", json={"actif": True}).json()["actif"] is True
    assert [a for _, a, *_ in table.journal] == ["SEUIL_DESACTIVE", "SEUIL_REACTIVE"]


def test_seuil_desactive_n_entre_pas_dans_la_coherence(table):
    # Une fois le seuil moyen désactivé, le seuil faible peut monter à 4 (le critique reste 5)
    client.patch("/seuils/2", json={"actif": False})
    assert client.patch("/seuils/1", json={"valeur": 4}).status_code == 200
    # ... mais le seuil moyen (3) ne peut plus être réactivé tel quel : il serait sous le faible
    reponse = client.patch("/seuils/2", json={"actif": True})
    assert reponse.status_code == 409


def test_rien_a_changer_ne_trace_rien(table):
    assert client.patch("/seuils/1", json={"valeur": 2}).status_code == 200
    assert table.journal == []


def test_creer_un_seuil(table):
    reponse = client.post(
        "/seuils",
        json={"indicateur": "latence", "operateur": ">=", "valeur": 200, "gravite": "critique"},
    )
    assert reponse.status_code == 201
    assert reponse.json() == {
        "id_seuil": 8,
        "indicateur": "LATENCE",
        "operateur": ">=",
        "valeur": 200.0,
        "gravite": "CRITIQUE",
        "actif": True,
    }
    assert table.journal[0][1:4] == ("SEUIL_CREE", "SEUIL", 8)


def test_creer_un_doublon_de_gravite_refuse(table):
    reponse = client.post(
        "/seuils",
        json={"indicateur": "DEBIT", "operateur": "<", "valeur": 5, "gravite": "MOYENNE"},
    )
    assert reponse.status_code == 409
    assert "déjà un seuil actif de gravité moyenne" in reponse.json()["detail"]
    assert len(table.seuils) == 7


@pytest.mark.parametrize(
    "corps",
    [
        {},
        {"valeur": "beaucoup"},
        {"gravite": "URGENTE"},
        {"operateur": "=="},
        {"indicateur": "DEBIT"},  # l'indicateur d'un seuil ne change pas : champ ignoré, donc vide
    ],
)
def test_modification_invalide(table, corps):
    assert client.patch("/seuils/1", json=corps).status_code == 422
    assert table.journal == []


def test_seuil_inconnu(table):
    reponse = client.patch("/seuils/99", json={"valeur": 1})
    assert reponse.status_code == 404
    assert reponse.json()["detail"] == routes.MESSAGE_SEUIL_INTROUVABLE


def test_lister_et_modifier_un_parametre(table):
    assert [p["code"] for p in client.get("/parametres-detection").json()] == [
        "BAISSE_DEBIT_PCT",
        "MULT_TAUX_COUPURE",
        "NB_JOURS_HISTORIQUE",
    ]
    reponse = client.patch("/parametres-detection/nb_jours_historique", json={"valeur": 14})
    assert reponse.status_code == 200 and reponse.json()["valeur"] == 14
    assert table.journal == [
        (
            1,
            "PARAMETRE_MODIFIE",
            "PARAMETRE_DETECTION",
            None,
            {"code": "NB_JOURS_HISTORIQUE", "valeur": 7.0},
            {"code": "NB_JOURS_HISTORIQUE", "valeur": 14},
        )
    ]


def test_parametre_hors_bornes_ou_inconnu(table):
    reponse = client.patch("/parametres-detection/NB_JOURS_HISTORIQUE", json={"valeur": 2.5})
    assert reponse.status_code == 422 and "entier" in reponse.json()["detail"]
    assert client.patch("/parametres-detection/INCONNU", json={"valeur": 1}).status_code == 404
    assert table.parametres["NB_JOURS_HISTORIQUE"] == 7.0


@pytest.mark.parametrize("role", ["ANALYSTE", "RESPONSABLE"])
def test_reserve_a_l_administrateur(table, role):
    app.dependency_overrides[utilisateur_courant] = lambda: {"id_utilisateur": 2, "role": role}
    assert client.get("/seuils").status_code == 403
    assert client.patch("/seuils/1", json={"valeur": 9}).status_code == 403
    assert (
        client.patch("/parametres-detection/NB_JOURS_HISTORIQUE", json={"valeur": 3}).status_code
        == 403
    )
    assert table.seuils[1]["valeur"] == 2.0
