"""Tests du rejet des lignes invalides (US-14 / SCRUM-35), sans base.

Les scénarios et leurs résultats attendus viennent de data/NetAdvisor_scenarios_test/.
"""
import csv
import json
import time
from datetime import date
from pathlib import Path

import pandas as pd
import pytest

from app.etl.indicateurs import score_qos, variation
from app.etl.lecture import COLONNES_OBLIGATOIRES, lire_csv
from app.etl.pipeline import transformer
from app.etl.staging import preparer_lignes
from app.etl.validation import trop_de_rejets, valider

SCENARIOS = Path(__file__).resolve().parents[2] / "data" / "NetAdvisor_scenarios_test"
ATTENDUS = json.loads((SCENARIOS / "resultats_attendus.json").read_text(encoding="utf-8"))
AUJOURDHUI = date(2026, 12, 15)


def etl(fichier, sites_connus=None):
    df, lecture = lire_csv(SCENARIOS / fichier)
    propres, rejets, rapport = transformer(df, sites_connus or {})
    assert lecture["nb_lignes_lues"] == len(propres) + len(rejets) + rapport["nb_doublons"]
    return propres, rejets, rapport


def codes(rejets):
    return {rejet["numero_ligne"]: rejet["motif"].split(" : ")[0] for rejet in rejets}


def valider_ligne(**valeurs):
    ligne = {
        "date_mesure": "2026-12-01 08:00", "code_cellule": "C001", "code_site": "S001",
        "nom_region": "Rabat", "trafic_go": "78.3", "taux_coupure_pct": "1.1",
        "debit_mbps": "40.8", "latence_ms": "29.4", "disponibilite_pct": "97.2",
    } | valeurs
    df = pd.DataFrame([ligne], columns=COLONNES_OBLIGATOIRES, dtype="str")
    df.insert(0, "numero_ligne", [2])
    return valider(df, aujourdhui=AUJOURDHUI)


# -------------------------------------------------------------- scénarios


def test_CT_M2_01_fichier_nominal():
    propres, rejets, rapport = etl("01_import_nominal.csv")
    assert len(propres) == ATTENDUS["01_import_nominal.csv"]["chargees"]
    assert rejets == []
    assert rapport["nb_lignes_corrigees"] == 0


def test_CT_M3_01_rapport_qualite():
    attendu = ATTENDUS["09_etl_erreurs_qualite.csv"]
    propres, rejets, rapport = etl("09_etl_erreurs_qualite.csv")
    assert len(propres) == attendu["chargees"]
    assert rapport == {
        "nb_doublons": attendu["doublons_supprimes"],
        "nb_valeurs_manquantes": attendu["valeurs_manquantes"],
        "nb_lignes_corrigees": attendu["corrigees"],
        "nb_lignes_rejetees": attendu["rejetees"],
    }


def test_CT_M3_02_motif_de_chaque_rejet():
    _, rejets, _ = etl("09_etl_erreurs_qualite.csv")
    assert codes(rejets) == {
        8: "DATE_INVALIDE", 17: "VALEUR_INVALIDE", 32: "DATE_INVALIDE",
        33: "VALEUR_INVALIDE", 46: "VALEUR_INVALIDE", 50: "MANQUANT_CLE",
    }


@pytest.mark.parametrize("fichier", ["10_etl_tout_invalide.csv", "17_etl_plus_de_50_pct_rejets.csv"])
def test_CT_M3_03_et_06_import_echoue(fichier):
    _, rejets, _ = etl(fichier)
    assert len(rejets) == ATTENDUS[fichier]["rejetees"]
    assert trop_de_rejets(len(rejets), ATTENDUS[fichier]["lignes"])


def test_CT_M3_07_dates_cles_et_kpi_vides():
    attendu = ATTENDUS["18_etl_dates_et_cles.csv"]
    propres, rejets, rapport = etl("18_etl_dates_et_cles.csv")
    assert len(propres) == attendu["chargees"]
    assert rapport["nb_doublons"] == attendu["doublons_supprimes"]
    assert rapport["nb_lignes_corrigees"] == attendu["corrigees"]
    assert codes(rejets) == {
        8: "DATE_INVALIDE", 9: "TROP_DE_VIDES", 11: "MANQUANT_CLE", 12: "MANQUANT_CLE", 13: "DATE_INVALIDE",
    }
    # Doublon CELL_001 du 2 novembre (lignes 5 et 7) : la dernière est gardée (RG-ETL-02, 03)
    doublon = propres[(propres["code_cellule"] == "CELL_001") & (propres["numero_ligne"].isin([5, 7]))]
    assert list(doublon["numero_ligne"]) == [7]
    assert float(doublon["taux_coupure_pct"].iloc[0]) == 1.1
    # Les trois écritures de l'heure arrivent bien jusqu'à la base
    dates = [str(ligne["date_mesure"]) for ligne in preparer_lignes(propres, 1)[:3]]
    assert dates == ["2026-11-01 08:00:00", "2026-11-01 14:30:00", "2026-11-01 20:00:00"]


def test_CT_M3_08_unites_et_bornes():
    attendu = ATTENDUS["19_etl_unites_et_bornes.csv"]
    propres, rejets, rapport = etl("19_etl_unites_et_bornes.csv")
    assert len(propres) == attendu["chargees"]
    assert rapport["nb_lignes_corrigees"] == attendu["corrigees"]
    assert codes(rejets) == dict.fromkeys((9, 11, 12), "VALEUR_INVALIDE")
    lignes = {ligne["numero_ligne"]: ligne for ligne in preparer_lignes(propres, 1)}
    assert lignes[2]["debit_mbps"] == pytest.approx(5.2)
    assert lignes[3]["debit_mbps"] == pytest.approx(30)
    assert lignes[4]["latence_ms"] == pytest.approx(45)
    assert lignes[5]["trafic_go"] == pytest.approx(300)
    assert lignes[6]["trafic_go"] == pytest.approx(307.2)
    assert lignes[7]["disponibilite_pct"] == pytest.approx(99.9)


def test_CT_M3_09_site_incoherent():
    reference, _, _ = etl("01_import_nominal.csv")
    sites = dict(zip(reference["code_cellule"], reference["code_site"], strict=True))
    propres, rejets, _ = etl("20_etl_site_incoherent.csv", sites)
    assert codes(rejets) == {2: "SITE_INCOHERENT"}
    assert list(propres["code_cellule"]) == ["CELL_002", "CELL_006"]


def test_CT_M3_11_score_de_qualite_de_service():
    propres, _, _ = etl("01_import_nominal.csv")
    with open(SCENARIOS / "01_import_nominal_scores_attendus.csv", encoding="utf-8") as fichier:
        attendus = {
            (ligne["date"], ligne["cellule"]): float(ligne["score_qos_attendu"])
            for ligne in csv.DictReader(fichier, delimiter=";")
        }
    for cellule, jour, score in zip(
        propres["code_cellule"], propres["date_mesure"], score_qos(propres), strict=True
    ):
        assert score == pytest.approx(attendus[(jour[:10], cellule)], abs=0.011)


def test_CT_M5_04_valeurs_sur_les_bornes_acceptees():
    propres, rejets, _ = etl("14_anomalies_valeurs_limites.csv")
    assert len(propres) == 11
    assert rejets == []


# ----------------------------------------------------------------- règles


@pytest.mark.parametrize("valeurs", [
    {"taux_coupure_pct": "-0.1"}, {"taux_coupure_pct": "100.1"}, {"disponibilite_pct": "101"},
    {"trafic_go": "-1"}, {"debit_mbps": "-1"}, {"latence_ms": "-1"},
    {"latence_ms": "5001"}, {"debit_mbps": "10001"}, {"debit_mbps": "rapide"}, {"trafic_go": "N/A"},
])
def test_valeur_invalide(valeurs):
    valides, rejets, _ = valider_ligne(**valeurs)
    assert valides.empty
    assert codes(rejets) == {2: "VALEUR_INVALIDE"}


def test_motif_detaille_et_contenu_d_origine():
    _, rejets, _ = valider_ligne(disponibilite_pct="150")
    assert rejets[0]["motif"] == "VALEUR_INVALIDE : disponibilite = 150 (attendu : de 0 à 100 %)"
    assert rejets[0]["contenu_brut"] == "2026-12-01 08:00;C001;S001;Rabat;78.3;1.1;40.8;29.4;150"


def test_date_future_rejetee_mais_pas_celle_du_jour():
    assert len(valider_ligne(date_mesure="2026-12-15 23:00")[0]) == 1
    assert codes(valider_ligne(date_mesure="2026-12-16")[1]) == {2: "DATE_INVALIDE"}


def test_deux_indicateurs_vides_acceptes_trois_refuses():
    deux = {"trafic_go": "", "debit_mbps": ""}
    assert len(valider_ligne(**deux)[0]) == 1
    assert codes(valider_ligne(**deux, latence_ms="")[1]) == {2: "TROP_DE_VIDES"}


def test_meme_jour_dans_deux_formats_est_un_doublon():
    df = pd.DataFrame(
        [["2026-12-01", "C001", "S001", "Rabat", "1", "1", "20", "30", "99"],
         ["01/12/2026", "C001", "S001", "Rabat", "1", "1", "20", "30", "99"]],
        columns=COLONNES_OBLIGATOIRES, dtype="str",
    )
    df.insert(0, "numero_ligne", [2, 3])
    propres, _, rapport = transformer(df, {})
    assert len(propres) == 1
    assert rapport["nb_doublons"] == 1


def test_50000_lignes_rejetees_traitees_rapidement():
    """RG-ETL-16 : moins d'une minute, même quand toutes les lignes sont rejetées."""
    df, _ = lire_csv(SCENARIOS / "16_performance_50000_lignes.csv")
    df["latence_ms"] = "-1"
    debut = time.perf_counter()
    _, rejets, _ = valider(df)
    assert time.perf_counter() - debut < 30
    assert len(rejets) == 50_000


def test_limite_de_50_pct():
    assert not trop_de_rejets(10, 20)
    assert trop_de_rejets(11, 20)


def test_variation_par_cellule():
    mesures = pd.DataFrame({
        "code_cellule": ["A", "B", "A", "A"],
        "date_mesure": ["2026-12-02", "2026-12-01", "2026-12-01", "2026-12-03"],
        "debit_mbps": [30, 5, 20, 15],
    })
    resultat = variation(mesures, "debit_mbps")
    assert resultat[0] == pytest.approx(50)
    assert resultat[3] == pytest.approx(-50)
    assert resultat[[1, 2]].isna().all()
