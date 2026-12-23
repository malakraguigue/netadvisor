"""Tests de l'import d'un fichier CSV (US-06), sans base : Oracle et l'ETL sont simulés."""

import time
from contextlib import contextmanager
from pathlib import Path

import pandas as pd
import pytest
from fastapi.testclient import TestClient

from app.base_de_donnees import get_moteur
from app.etl import pipeline
from app.etl.lecture import COLONNES_OBLIGATOIRES, lire_csv
from app.etl.nettoyage import nettoyer
from app.imports import depot, envoi, progression, routes_envoi
from app.main import app
from app.securite.dependances import utilisateur_courant

ENTETE = ";".join(COLONNES_OBLIGATOIRES)
LIGNE = "2026-12-01 08:00;C001;S001;Tanger;78.29;1.07;40.8;29.4;97.22"
CSV = f"{ENTETE}\n{LIGNE}\n".encode()


class FauxMoteur:
    @contextmanager
    def begin(self):
        yield None

    @contextmanager
    def connect(self):
        yield None


class Simulation:
    """Remplace la création de l'import et l'ETL, et garde la trace des appels."""

    def __init__(self):
        self.imports_crees = []
        self.etl = []
        self.statut = "EN_COURS"

    def creer_import(self, connexion, nom_fichier, id_utilisateur):
        self.imports_crees.append((nom_fichier, id_utilisateur))
        return 41 + len(self.imports_crees)

    def executer_etl(self, moteur, id_import, chemin, signaler=None):
        chemin = Path(chemin)
        self.etl.append({"id_import": id_import, "contenu": chemin.read_bytes(), "chemin": chemin})
        for etape in ("lecture", "nettoyage", "chargement"):
            signaler(etape)
        return {"id_import": id_import, "statut": "REUSSI"}

    def trouver_import(self, connexion, id_import):
        return {"id_import": id_import, "statut": self.statut}


@pytest.fixture
def sim(monkeypatch):
    simulation = Simulation()
    monkeypatch.setattr(routes_envoi, "creer_import", simulation.creer_import)
    monkeypatch.setattr(envoi, "executer_etl", simulation.executer_etl)
    monkeypatch.setattr(depot, "trouver_import", simulation.trouver_import)
    app.dependency_overrides[get_moteur] = FauxMoteur
    yield simulation
    app.dependency_overrides.clear()


def connecte(role):
    app.dependency_overrides[utilisateur_courant] = lambda: {
        "id_utilisateur": 7, "nom_utilisateur": "test", "role": role
    }


client = TestClient(app)


def envoyer(contenu=CSV, nom="kpi_reseau.csv"):
    return client.post("/imports", files={"fichier": (nom, contenu, "text/csv")})


@pytest.mark.parametrize("role", ["ANALYSTE", "ADMIN"])
def test_analyste_et_admin_peuvent_importer(sim, role):
    connecte(role)
    reponse = envoyer()
    assert reponse.status_code == 202
    assert reponse.json() == {"id_import": 42, "statut": "EN_COURS"}
    # Import enregistré au nom de l'utilisateur connecté, puis ETL lancé sur le fichier reçu
    assert sim.imports_crees == [("kpi_reseau.csv", 7)]
    assert sim.etl[0]["id_import"] == 42 and sim.etl[0]["contenu"] == CSV


def test_responsable_ne_peut_pas_importer(sim):
    connecte("RESPONSABLE")
    reponse = envoyer()
    assert reponse.status_code == 403
    assert sim.imports_crees == [] and sim.etl == []


def test_import_sans_connexion_refuse(sim):
    assert envoyer().status_code == 401


def test_fichier_temporaire_supprime_apres_etl(sim):
    connecte("ANALYSTE")
    envoyer()
    assert not sim.etl[0]["chemin"].exists()


def test_extension_autre_que_csv_refusee(sim):
    connecte("ANALYSTE")
    reponse = envoyer(nom="kpi.xlsx")
    assert reponse.status_code == 422
    assert "CSV" in reponse.json()["detail"]
    assert sim.imports_crees == []


def test_fichier_vide_refuse(sim):
    connecte("ANALYSTE")
    reponse = envoyer(contenu=b"")
    assert reponse.status_code == 422
    assert reponse.json()["detail"] == "Le fichier est vide."
    assert sim.imports_crees == []


def test_fichier_trop_gros_refuse(sim, monkeypatch):
    connecte("ANALYSTE")
    monkeypatch.setattr(envoi.enregistrer_temporaire, "__defaults__", (10,))
    reponse = envoyer()
    assert reponse.status_code == 413
    assert sim.imports_crees == []


def test_nom_de_fichier_sans_chemin(sim):
    connecte("ANALYSTE")
    envoyer(nom="../../secret/kpi.csv")
    assert sim.imports_crees == [("kpi.csv", 7)]


def test_progression_refusee_au_responsable(sim):
    connecte("RESPONSABLE")
    assert client.get("/imports/42/progression").status_code == 403


def test_progression_pendant_le_traitement(sim):
    connecte("ANALYSTE")
    progression.signaler(42, "nettoyage")
    try:
        reponse = client.get("/imports/42/progression")
        assert reponse.json() == {"id_import": 42, "statut": "EN_COURS", "etape": "nettoyage"}
    finally:
        progression.terminer(42)


def test_etape_effacee_apres_etl(sim):
    connecte("ANALYSTE")
    envoyer()
    assert progression.etape(42) is None


def test_progression_sans_connexion_refusee(sim):
    assert client.get("/imports/42/progression").status_code == 401


def test_progression_apres_le_traitement(sim):
    connecte("ANALYSTE")
    sim.statut = "PARTIEL"
    reponse = client.get("/imports/42/progression")
    assert reponse.json() == {"id_import": 42, "statut": "PARTIEL", "etape": None}


def test_erreur_inattendue_passe_l_import_en_echec(monkeypatch, tmp_path):
    statuts = []

    def etl_en_panne(*args, **kwargs):
        raise ConnectionError("base injoignable")

    monkeypatch.setattr(envoi, "executer_etl", etl_en_panne)
    def noter_statut(connexion, id_import, statut, **colonnes):
        statuts.append(statut)

    monkeypatch.setattr(envoi, "mettre_a_jour_import", noter_statut)
    chemin = tmp_path / "import.csv"
    chemin.write_bytes(CSV)
    envoi.traiter_import(FauxMoteur(), 5, chemin)
    assert statuts == ["ECHEC"]
    assert not chemin.exists()


def test_pipeline_signale_les_etapes(monkeypatch, tmp_path):
    etapes = []
    fichier = tmp_path / "mauvais.csv"
    fichier.write_text("pas;les;bonnes;colonnes\n", encoding="utf-8")
    monkeypatch.setattr(pipeline, "mettre_a_jour_import", lambda *a, **k: None)
    resultat = pipeline.executer_etl(FauxMoteur(), 1, fichier, signaler=etapes.append)
    assert resultat["statut"] == "REFUSE"
    assert etapes == ["lecture"]  # fichier refusé dès la lecture


def test_lecture_et_nettoyage_de_50000_lignes_en_moins_d_une_minute(tmp_path):
    # Critère US-06 : 50 000 lignes en moins d'une minute. Ici, les étapes sans Oracle ;
    # le chargement réel se mesure avec scripts/essai_chargement.py.
    lignes = [
        f"2026-12-01 {h % 24:02d}:00;C{i:05d};S{i % 500:03d};Tanger;78.29;1.07;40.8;29.4;97.22"
        for i, h in zip(range(50_000), range(50_000), strict=True)
    ]
    fichier = tmp_path / "gros.csv"
    fichier.write_text(ENTETE + "\n" + "\n".join(lignes) + "\n", encoding="utf-8")
    debut = time.perf_counter()
    df, rapport = lire_csv(fichier)
    propres, rejets, _ = nettoyer(df)
    duree = time.perf_counter() - debut
    assert rapport["nb_lignes_lues"] == 50_000
    assert isinstance(propres, pd.DataFrame) and len(propres) + len(rejets) <= 50_000
    assert duree < 60
