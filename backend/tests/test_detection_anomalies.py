"""Tests de US-23 (détecter les dépassements de seuils), sans base.

Les seuils sont ceux de départ (04_donnees_depart.sql) ; les cas suivent les scénarios
11_anomalies_seuils.csv et 14_anomalies_valeurs_limites.csv (GUIDE_SCENARIOS.md).
"""

from contextlib import contextmanager
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.anomalies import depot, routes
from app.anomalies.detection import (
    anomalies_attendues,
    comparer,
    depasse,
    detecter_import,
    seuil_le_plus_grave,
)
from app.base_de_donnees import get_moteur
from app.imports import envoi
from app.main import app
from app.securite.dependances import utilisateur_courant

SEUILS = [
    {
        "id_seuil": 1,
        "indicateur": "TAUX_COUPURE",
        "operateur": ">",
        "valeur": 2.0,
        "gravite": "FAIBLE",
    },
    {
        "id_seuil": 2,
        "indicateur": "TAUX_COUPURE",
        "operateur": ">=",  # règles de gestion, section 4 : moyenne si ≥ 3 et ≤ 5
        "valeur": 3.0,
        "gravite": "MOYENNE",
    },
    {
        "id_seuil": 3,
        "indicateur": "TAUX_COUPURE",
        "operateur": ">",
        "valeur": 5.0,
        "gravite": "CRITIQUE",
    },
    {"id_seuil": 4, "indicateur": "DEBIT", "operateur": "<", "valeur": 10.0, "gravite": "MOYENNE"},
    {
        "id_seuil": 5,
        "indicateur": "LATENCE",
        "operateur": ">",
        "valeur": 100.0,
        "gravite": "MOYENNE",
    },
    {
        "id_seuil": 6,
        "indicateur": "DISPONIBILITE",
        "operateur": "<",
        "valeur": 99.0,
        "gravite": "MOYENNE",
    },
    {
        "id_seuil": 7,
        "indicateur": "DISPONIBILITE",
        "operateur": "<",
        "valeur": 95.0,
        "gravite": "CRITIQUE",
    },
]
COUPURE = [s for s in SEUILS if s["indicateur"] == "TAUX_COUPURE"]


def mesure(id_mesure, **valeurs):
    """Mesure normale (aucun dépassement), modifiée par les valeurs données."""
    normale = {
        "id_mesure": id_mesure,
        "trafic_go": 120.0,
        "taux_coupure_pct": 0.8,
        "debit_mbps": 30.0,
        "latence_ms": 45.0,
        "disponibilite_pct": 99.8,
    }
    return {**normale, **valeurs}


# --- règles, sans base ---


@pytest.mark.parametrize(
    ("valeur", "operateur", "seuil", "attendu"),
    [
        (2.01, ">", 2, True),
        (2.0, ">", 2, False),  # égal au seuil : pas d'anomalie avec « > »
        (2.0, ">=", 2, True),
        (9.9, "<", 10, True),
        (10.0, "<", 10, False),
        (10.0, "<=", 10, True),
        (None, ">", 2, False),  # valeur manquante : jamais une anomalie
    ],
)
def test_depasse(valeur, operateur, seuil, attendu):
    assert depasse(valeur, operateur, seuil) is attendu


@pytest.mark.parametrize(
    ("valeur", "gravite"),
    [
        (1.5, None),
        (2.0, None),
        (2.5, "FAIBLE"),
        (2.99, "FAIBLE"),
        (3.0, "MOYENNE"),  # 3,00 % pile : moyenne (seuil « >= 3 »)
        (4.0, "MOYENNE"),
        (5.0, "MOYENNE"),  # 5,00 % pile : encore moyenne (critique si > 5)
        (5.01, "CRITIQUE"),
        (8.2, "CRITIQUE"),
        (100.0, "CRITIQUE"),
    ],
)
def test_gravite_du_seuil_le_plus_grave(valeur, gravite):
    seuil = seuil_le_plus_grave(valeur, COUPURE)
    assert (seuil and seuil["gravite"]) == gravite


def test_scenario_11_six_anomalies():
    mesures = [
        mesure(37, taux_coupure_pct=2.5),
        mesure(38, taux_coupure_pct=4.0),
        mesure(39, taux_coupure_pct=8.2),
        mesure(45, latence_ms=140.0),
        mesure(46, disponibilite_pct=93.5),
        mesure(51, debit_mbps=6.0),
        *(mesure(i) for i in range(100, 144)),  # 44 mesures normales
    ]
    attendues = anomalies_attendues(mesures, SEUILS)
    assert {cle: a["gravite"] for cle, a in attendues.items()} == {
        (37, "TAUX_COUPURE"): "FAIBLE",
        (38, "TAUX_COUPURE"): "MOYENNE",
        (39, "TAUX_COUPURE"): "CRITIQUE",
        (45, "LATENCE"): "MOYENNE",
        (46, "DISPONIBILITE"): "CRITIQUE",
        (51, "DEBIT"): "MOYENNE",
    }
    assert attendues[(39, "TAUX_COUPURE")] == {
        "id_seuil": 3,
        "valeur_observee": 8.2,
        "valeur_reference": 5.0,
        "gravite": "CRITIQUE",
    }


def test_scenario_14_valeurs_limites():
    mesures = [
        mesure(2, taux_coupure_pct=2.0),
        mesure(3, taux_coupure_pct=2.01),
        mesure(4, debit_mbps=10.0),
        mesure(5, debit_mbps=9.9),
        mesure(6, latence_ms=100.0),
        mesure(7, latence_ms=101.0),
        mesure(8, disponibilite_pct=99.0),
        mesure(9, disponibilite_pct=98.99),
        mesure(10, taux_coupure_pct=0.0, disponibilite_pct=100.0),
        mesure(11, taux_coupure_pct=100.0),
        mesure(12, disponibilite_pct=0.0),
    ]
    attendues = anomalies_attendues(mesures, SEUILS)
    assert sorted(attendues) == [
        (3, "TAUX_COUPURE"),
        (5, "DEBIT"),
        (7, "LATENCE"),
        (9, "DISPONIBILITE"),
        (11, "TAUX_COUPURE"),
        (12, "DISPONIBILITE"),
    ]
    assert attendues[(11, "TAUX_COUPURE")]["gravite"] == "CRITIQUE"
    assert attendues[(12, "DISPONIBILITE")]["gravite"] == "CRITIQUE"


def test_plusieurs_indicateurs_sur_une_mesure():
    attendues = anomalies_attendues([mesure(1, debit_mbps=6.0, latence_ms=130.0)], SEUILS)
    assert sorted(attendues) == [(1, "DEBIT"), (1, "LATENCE")]


def test_valeur_manquante_et_indicateur_sans_seuil():
    attendues = anomalies_attendues([mesure(1, taux_coupure_pct=None, trafic_go=1e6)], SEUILS)
    assert attendues == {}  # pas de seuil actif sur le trafic


def test_sans_seuil_actif_aucune_anomalie():
    assert anomalies_attendues([mesure(1, taux_coupure_pct=50.0)], []) == {}


def existante(id_anomalie, statut="ACTIVE", **champs):
    return {
        "id_anomalie": id_anomalie,
        "statut": statut,
        "id_seuil": 2,
        "valeur_observee": 4.0,
        "valeur_reference": 3.0,
        "gravite": "MOYENNE",
        **champs,
    }


def test_comparer():
    moyenne = {"id_seuil": 2, "valeur_observee": 4.0, "valeur_reference": 3.0, "gravite": "MOYENNE"}
    critique = {
        "id_seuil": 3,
        "valeur_observee": 8.0,
        "valeur_reference": 5.0,
        "gravite": "CRITIQUE",
    }
    existantes = {
        (1, "TAUX_COUPURE"): existante(10),  # inchangée
        (2, "TAUX_COUPURE"): existante(20),  # la valeur passe à 8 % : critique
        (3, "TAUX_COUPURE"): existante(30),  # la valeur redevient normale : résolue
        (4, "TAUX_COUPURE"): existante(40, statut="RESOLUE"),  # de nouveau en anomalie
        (5, "TAUX_COUPURE"): existante(50, statut="RESOLUE"),  # reste résolue
    }
    attendues = {
        (1, "TAUX_COUPURE"): moyenne,
        (2, "TAUX_COUPURE"): critique,
        (4, "TAUX_COUPURE"): moyenne,
        (6, "LATENCE"): moyenne,  # nouvelle
    }
    a_creer, a_modifier, a_resoudre = comparer(existantes, attendues)
    assert a_creer == [{"id_mesure": 6, "indicateur": "LATENCE", **moyenne}]
    assert a_modifier == [{"id_anomalie": 20, **critique}, {"id_anomalie": 40, **moyenne}]
    assert a_resoudre == [30]


# --- détection d'un import, avec un faux dépôt ---


class FausseBase:
    """Imports, mesures et anomalies en mémoire, à la place d'Oracle."""

    def __init__(self):
        self.imports = {1}
        self.seuils = [{**s, "actif": True} for s in SEUILS]
        self.mesures = {1: [mesure(1, taux_coupure_pct=4.0), mesure(2), mesure(3, debit_mbps=6)]}
        self.anomalies = {}  # (id_mesure, indicateur) → anomalie

    def installer(self, monkeypatch):
        monkeypatch.setattr(depot, "verrouiller_import", lambda c, i: i in self.imports)
        monkeypatch.setattr(
            depot, "seuils_actifs", lambda c: [s for s in self.seuils if s["actif"]]
        )
        monkeypatch.setattr(depot, "mesures_de_l_import", lambda c, i: self.mesures.get(i, []))
        monkeypatch.setattr(depot, "anomalies_de_l_import", lambda c, i, t: dict(self.anomalies))
        monkeypatch.setattr(depot, "creer_anomalies", self.creer)
        monkeypatch.setattr(depot, "modifier_anomalies", self.modifier)
        monkeypatch.setattr(depot, "resoudre_anomalies", self.resoudre)

    def creer(self, connexion, anomalies, type_detection):
        assert type_detection == "SEUIL"
        for anomalie in anomalies:
            cle = (anomalie["id_mesure"], anomalie["indicateur"])
            assert cle not in self.anomalies, "anomalie créée deux fois"
            self.anomalies[cle] = {
                **anomalie,
                "id_anomalie": len(self.anomalies) + 1,
                "statut": "ACTIVE",
            }

    def par_id(self, id_anomalie):
        return next(a for a in self.anomalies.values() if a["id_anomalie"] == id_anomalie)

    def modifier(self, connexion, anomalies):
        for anomalie in anomalies:
            self.par_id(anomalie["id_anomalie"]).update(anomalie, statut="ACTIVE")

    def resoudre(self, connexion, ids):
        for ident in ids:
            self.par_id(ident)["statut"] = "RESOLUE"

    def etat(self):
        return {cle: (a["gravite"], a["statut"]) for cle, a in self.anomalies.items()}


@pytest.fixture
def base(monkeypatch):
    fausse = FausseBase()
    fausse.installer(monkeypatch)
    return fausse


def test_detection_d_un_import(base):
    assert detecter_import(None, 1) == {
        "id_import": 1,
        "nb_creees": 2,
        "nb_modifiees": 0,
        "nb_resolues": 0,
    }
    assert base.etat() == {
        (1, "TAUX_COUPURE"): ("MOYENNE", "ACTIVE"),
        (3, "DEBIT"): ("MOYENNE", "ACTIVE"),
    }


def test_relancer_ne_cree_pas_de_doublon(base):
    detecter_import(None, 1)
    assert detecter_import(None, 1) == {
        "id_import": 1,
        "nb_creees": 0,
        "nb_modifiees": 0,
        "nb_resolues": 0,
    }
    assert len(base.anomalies) == 2


def test_mesure_remplacee_par_un_nouvel_import(base):
    detecter_import(None, 1)
    # Le fichier corrigé remplace les mesures : coupure à 6 %, débit redevenu normal
    base.mesures[1] = [mesure(1, taux_coupure_pct=6.0), mesure(2), mesure(3)]
    assert detecter_import(None, 1) == {
        "id_import": 1,
        "nb_creees": 0,
        "nb_modifiees": 1,
        "nb_resolues": 1,
    }
    assert base.etat() == {
        (1, "TAUX_COUPURE"): ("CRITIQUE", "ACTIVE"),
        (3, "DEBIT"): ("MOYENNE", "RESOLUE"),
    }
    assert base.anomalies[(1, "TAUX_COUPURE")]["valeur_observee"] == 6.0


def test_seuil_desactive_ignore(base):
    for seuil in base.seuils:
        seuil["actif"] = seuil["indicateur"] != "DEBIT"
    detecter_import(None, 1)
    assert list(base.etat()) == [(1, "TAUX_COUPURE")]


def test_import_inconnu(base):
    assert detecter_import(None, 99) is None
    assert base.anomalies == {}


# --- lancement automatique après l'import ---


class FauxMoteur:
    @contextmanager
    def begin(self):
        yield "connexion"

    @contextmanager
    def connect(self):
        yield "connexion"


def lancer_import(monkeypatch, tmp_path, statut, detecter, generer):
    monkeypatch.setattr(envoi, "executer_etl", lambda *a, **k: {"statut": statut})
    monkeypatch.setattr(envoi, "detecter_import", detecter)
    monkeypatch.setattr(envoi, "generer_recommandations", generer)
    statuts = []
    monkeypatch.setattr(envoi, "mettre_a_jour_import", lambda c, i, s, **k: statuts.append(s))
    chemin = tmp_path / "import.csv"
    chemin.write_bytes(b"x")
    envoi.traiter_import(FauxMoteur(), 7, Path(chemin))
    assert not chemin.exists()
    return statuts


def en_panne(*args):
    raise RuntimeError("ORA-00001")


@pytest.mark.parametrize(
    ("statut", "lancees"),
    [
        ("REUSSI", True),
        ("PARTIEL", True),
        ("ECHEC", False),
        ("REFUSE", False),
    ],
)
def test_detection_puis_recommandations_apres_import(monkeypatch, tmp_path, statut, lancees):
    appels = []
    lancer_import(
        monkeypatch,
        tmp_path,
        statut,
        lambda c, i: appels.append(("detection", c, i)),
        lambda c: appels.append(("recommandations", c)),
    )
    attendus = [("detection", "connexion", 7), ("recommandations", "connexion")]
    assert appels == (attendus if lancees else [])


def test_detection_en_panne_ne_change_pas_le_statut_de_l_import(monkeypatch, tmp_path):
    generees = []
    statuts = lancer_import(monkeypatch, tmp_path, "REUSSI", en_panne, generees.append)
    assert statuts == []  # aucun passage en ECHEC : les mesures sont bien chargées
    assert generees == ["connexion"]  # les recommandations sont tout de même tentées


def test_recommandations_en_panne_gardent_les_anomalies(monkeypatch, tmp_path, caplog):
    detectees = []
    statuts = lancer_import(
        monkeypatch, tmp_path, "REUSSI", lambda c, i: detectees.append(i), en_panne
    )
    assert detectees == [7]
    assert statuts == []  # l'import n'est pas mis en échec
    assert "Génération des recommandations échouée après l'import 7" in caplog.text


# --- API ---


@pytest.fixture
def client(base):
    app.dependency_overrides[get_moteur] = FauxMoteur
    app.dependency_overrides[utilisateur_courant] = lambda: {
        "id_utilisateur": 1,
        "nom_utilisateur": "analyste",
        "role": "ANALYSTE",
    }
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_route_relancer_detection(client, base):
    reponse = client.post("/anomalies/detection/1")
    assert reponse.status_code == 200
    assert reponse.json() == {"id_import": 1, "nb_creees": 2, "nb_modifiees": 0, "nb_resolues": 0}


def test_route_import_introuvable(client):
    reponse = client.post("/anomalies/detection/99")
    assert reponse.status_code == 404
    assert reponse.json()["detail"] == routes.MESSAGE_IMPORT_INTROUVABLE


def test_route_refusee_au_responsable(client):
    app.dependency_overrides[utilisateur_courant] = lambda: {
        "id_utilisateur": 2,
        "nom_utilisateur": "resp",
        "role": "RESPONSABLE",
    }
    assert client.post("/anomalies/detection/1").status_code == 403
