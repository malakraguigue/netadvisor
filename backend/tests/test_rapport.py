"""Tests du rapport de qualité (US-16), sans base."""
import csv
import io
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.base_de_donnees import get_moteur
from app.etl.lecture import lire_csv
from app.etl.nettoyage import nettoyer
from app.imports import depot
from app.imports.rapport import construire_rapport, rapport_en_csv
from app.main import app
from app.securite.dependances import utilisateur_courant

ECHANTILLON = Path(__file__).resolve().parents[2] / "data" / "echantillon_kpi.csv"


def ligne_import(**valeurs):
    ligne = {
        "id_import": 7, "nom_fichier": "kpi_decembre.csv", "date_import": datetime(2026, 12, 14, 9, 30),
        "statut": "PARTIEL", "importe_par": "Dounia Khayar", "nb_lignes_lues": 100,
        "nb_lignes_chargees": 90, "nb_lignes_rejetees": 6, "nb_lignes_corrigees": 0, "nb_doublons": 4,
        "nb_valeurs_manquantes": 12, "colonnes_ignorees": "commentaire", "message_erreur": None,
    }
    ligne.update(valeurs)
    return ligne


# --------------------------------------------------------------- contrôle


def test_controle_coherent():
    controle = construire_rapport(ligne_import())["controle"]
    assert controle == {"applicable": True, "lignes_lues": 100, "chargees_rejetees_doublons": 100,
                        "coherent": True, "nb_lignes_non_chargees": 0}


def test_controle_incoherent_signale():
    assert construire_rapport(ligne_import(nb_lignes_chargees=80))["controle"]["coherent"] is False


def test_echec_lignes_non_chargees():
    rapport = construire_rapport(ligne_import(statut="ECHEC", nb_lignes_chargees=0))
    assert rapport["controle"]["applicable"] is False
    assert rapport["controle"]["coherent"] is None
    assert rapport["controle"]["nb_lignes_non_chargees"] == 90
    assert rapport["libelle_statut"] == "Échec du chargement"


def test_import_refuse_sans_ligne():
    rapport = construire_rapport(ligne_import(statut="REFUSE", nb_lignes_lues=0, nb_lignes_chargees=0,
                                              nb_lignes_rejetees=0, nb_doublons=0, nb_valeurs_manquantes=0))
    assert rapport["controle"]["coherent"] is True


def test_etl_respecte_le_controle_sur_l_echantillon():
    """Ce que l'ETL enregistre vérifie bien : lues = chargées + rejetées + doublons."""
    df, lecture = lire_csv(ECHANTILLON)
    propres, rejets, nettoyage = nettoyer(df)
    assert lecture["nb_lignes_lues"] == len(propres) + len(rejets) + nettoyage["nb_doublons"]


# ------------------------------------------------------------------- CSV


def lire_rapport_csv(texte):
    assert texte.startswith("﻿")
    return {ligne[0]: ligne[1] for ligne in csv.reader(io.StringIO(texte[1:]), delimiter=";")}


def test_export_csv_contient_tous_les_compteurs():
    valeurs = lire_rapport_csv(rapport_en_csv(construire_rapport(ligne_import())))
    assert valeurs["Fichier"] == "kpi_decembre.csv"
    assert valeurs["Date de l'import"] == "14/12/2026 09:30"
    assert valeurs["Statut"] == "Partiel (lignes rejetées)"
    assert valeurs["Lignes lues"] == "100"
    assert valeurs["Lignes chargées"] == "90"
    assert valeurs["Lignes rejetées"] == "6"
    assert valeurs["Lignes corrigées"] == "0"
    assert valeurs["Doublons supprimés"] == "4"
    assert valeurs["Valeurs manquantes traitées"] == "12"
    assert valeurs["Contrôle : lues = chargées + rejetées + doublons"] == "100 = 100 (OK)"
    assert valeurs["Colonnes ignorées"] == "commentaire"


def test_export_csv_echec():
    rapport = construire_rapport(ligne_import(statut="ECHEC", nb_lignes_chargees=0, message_erreur="Échec ; ORA-1"))
    valeurs = lire_rapport_csv(rapport_en_csv(rapport))
    assert valeurs["Lignes non chargées à cause de l'échec"] == "90"
    assert valeurs["Message"] == "Échec ; ORA-1"  # le « ; » du message ne casse pas le CSV


# ----------------------------------------------------------------- routes


class FauxMoteur:
    @contextmanager
    def connect(self):
        yield None


@pytest.fixture
def client(monkeypatch):
    imports = {7: ligne_import(), 8: ligne_import(id_import=8, statut="REUSSI", nb_lignes_rejetees=0,
                                                  nb_lignes_chargees=96)}
    monkeypatch.setattr(depot, "lister_imports", lambda cx: [imports[8], imports[7]])
    monkeypatch.setattr(depot, "trouver_import", lambda cx, id_import: imports.get(id_import))
    monkeypatch.setattr(depot, "lister_rejets", lambda cx, id_import, debut, taille: [
        {"numero_ligne": 2 + i, "motif": "VALEUR_INVALIDE : debit = -1", "contenu_brut": "a;b"}
        for i in range(6)
    ][debut:debut + taille])
    app.dependency_overrides[get_moteur] = FauxMoteur
    app.dependency_overrides[utilisateur_courant] = lambda: {"id_utilisateur": 2, "role": "ANALYSTE"}
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_historique(client):
    reponse = client.get("/imports")
    assert reponse.status_code == 200
    assert [i["id_import"] for i in reponse.json()] == [8, 7]
    assert reponse.json()[1]["controle"]["coherent"] is True


def test_rapport_depuis_l_historique(client):
    rapport = client.get("/imports/7/rapport").json()
    assert rapport["nb_lignes_lues"] == 100
    assert rapport["importe_par"] == "Dounia Khayar"


def test_rapport_introuvable(client):
    reponse = client.get("/imports/999/rapport")
    assert reponse.status_code == 404
    assert reponse.json()["detail"] == "Import introuvable."


def test_lignes_rejetees_avec_leur_motif(client):
    reponse = client.get("/imports/7/rejets", params={"debut": 4, "taille": 4})
    assert reponse.status_code == 200
    assert [r["numero_ligne"] for r in reponse.json()] == [6, 7]
    assert reponse.json()[0]["motif"] == "VALEUR_INVALIDE : debit = -1"
    assert client.get("/imports/999/rejets").status_code == 404
    assert client.get("/imports/7/rejets", params={"taille": 5000}).status_code == 422


def test_telechargement_csv(client):
    reponse = client.get("/imports/7/rapport.csv")
    assert reponse.status_code == 200
    assert reponse.headers["content-type"].startswith("text/csv")
    assert reponse.headers["content-disposition"] == 'attachment; filename="rapport_import_7.csv"'
    assert lire_rapport_csv(reponse.content.decode("utf-8"))["Lignes lues"] == "100"


def test_reserve_aux_utilisateurs_connectes(client, monkeypatch):
    monkeypatch.delenv("NETADVISOR_AUTH_DEV", raising=False)
    del app.dependency_overrides[utilisateur_courant]
    assert client.get("/imports").status_code == 401
    assert client.get("/imports/7/rapport.csv").status_code == 401
    assert client.get("/imports/7/rejets").status_code == 401
