"""Tests de US-13 (uniformiser_formats). Lancer avec : pytest test_normalisation.py"""
import time

import numpy as np
import pandas as pd
import pytest

from backend.etl.normalisation import uniformiser_formats


def ligne(**valeurs):
    base = {
        "date": "01/12/2026",
        "cellule": "C001",
        "site": "S01",
        "region": "Nord",
        "trafic": "10",
        "taux_coupure": "1",
        "debit": "20",
        "latence": "30",
        "disponibilite": "99",
    }
    base.update(valeurs)
    return base


def normaliser(**valeurs):
    return uniformiser_formats(pd.DataFrame([ligne(**valeurs)])).iloc[0]


# --- Dates -----------------------------------------------------------------

def test_les_deux_formats_de_date_donnent_la_meme_valeur():
    a = normaliser(date="08/12/2026")
    b = normaliser(date="2026-12-08")
    assert a["date"] == b["date"] == pd.Timestamp("2026-12-08")


def test_date_avec_heure():
    assert normaliser(date="08/12/2026 14:30")["date"] == pd.Timestamp("2026-12-08 14:30")
    assert normaliser(date="2026-12-08 14:30:15")["date"] == pd.Timestamp("2026-12-08 14:30:15")


def test_le_jour_vient_avant_le_mois():
    assert normaliser(date="05/03/2026")["date"] == pd.Timestamp("2026-03-05")


@pytest.mark.parametrize("valeur", ["31/02/2026", "abc", "2026/12/08", "12-08-2026"])
def test_date_impossible_a_convertir_est_invalide(valeur):
    r = normaliser(date=valeur)
    assert pd.isna(r["date"])
    assert r["invalide"]
    assert r["motif_rejet"] == "DATE_INVALIDE"
    assert r["colonnes_invalides"] == "date"


def test_date_vide_n_est_pas_marquee_invalide():
    r = normaliser(date="")
    assert pd.isna(r["date"])
    assert not r["invalide"]  # les valeurs manquantes relèvent de US-12


# --- Débit -----------------------------------------------------------------

def test_debit_kbit_converti_en_mbit():
    assert normaliser(debit="2500 kbit/s")["debit"] == pytest.approx(2.5)
    assert normaliser(debit="2500kbps")["debit"] == pytest.approx(2.5)


def test_debit_mbit_gbit_et_sans_unite():
    assert normaliser(debit="12,5 Mbit/s")["debit"] == pytest.approx(12.5)
    assert normaliser(debit="1 Gbit/s")["debit"] == pytest.approx(1000)
    assert normaliser(debit="20")["debit"] == pytest.approx(20)


def test_debit_unite_inconnue_est_invalide():
    r = normaliser(debit="12 bit")
    assert pd.isna(r["debit"])
    assert r["invalide"]
    assert r["motif_rejet"] == "VALEUR_INVALIDE"
    assert r["colonnes_invalides"] == "debit"


# --- Taux ------------------------------------------------------------------

@pytest.mark.parametrize("valeur", ["2,5 %", "2.5%", "2,5", 2.5])
def test_taux_exprime_en_pourcentage(valeur):
    assert normaliser(taux_coupure=valeur)["taux_coupure"] == pytest.approx(2.5)


def test_taux_non_numerique_est_invalide():
    r = normaliser(disponibilite="beaucoup")
    assert pd.isna(r["disponibilite"])
    assert r["invalide"]
    assert r["colonnes_invalides"] == "disponibilite"


# --- Latence et trafic (RG-ETL-07) ------------------------------------------

def test_latence_en_secondes_convertie_en_ms():
    assert normaliser(latence="0,2 s")["latence"] == pytest.approx(200)


def test_trafic_converti_en_go():
    assert normaliser(trafic="512 Mo")["trafic"] == pytest.approx(0.5)
    assert normaliser(trafic="2 To")["trafic"] == pytest.approx(2048)


# --- Comportement général ---------------------------------------------------

def test_plusieurs_invalides_sur_la_meme_ligne():
    r = normaliser(date="abc", debit="x", latence="y")
    assert r["motif_rejet"] == "DATE_INVALIDE;VALEUR_INVALIDE"
    assert r["colonnes_invalides"] == "date;debit;latence"


def test_ligne_valide_n_est_pas_marquee():
    r = normaliser()
    assert not r["invalide"]
    assert r["motif_rejet"] == ""
    assert r["colonnes_invalides"] == ""


def test_entree_non_modifiee_et_index_conserve():
    df = pd.DataFrame([ligne(), ligne(debit="3000 kbit/s")], index=[7, 12])
    copie = df.copy(deep=True)
    resultat = uniformiser_formats(df)
    pd.testing.assert_frame_equal(df, copie)
    assert list(resultat.index) == [7, 12]


def test_valeurs_deja_numeriques():
    df = pd.DataFrame([ligne(trafic=10, debit=20.5, latence=np.nan)])
    r = uniformiser_formats(df).iloc[0]
    assert r["debit"] == pytest.approx(20.5)
    assert pd.isna(r["latence"])
    assert not r["invalide"]


def test_colonne_manquante():
    df = pd.DataFrame([ligne()]).drop(columns=["debit"])
    with pytest.raises(ValueError, match="debit"):
        uniformiser_formats(df)


def test_relancer_la_fonction_donne_le_meme_resultat():
    une_fois = uniformiser_formats(pd.DataFrame([ligne(debit="2500 kbit/s")]))
    deux_fois = uniformiser_formats(une_fois)
    pd.testing.assert_frame_equal(une_fois, deux_fois)


def test_50000_lignes_en_moins_de_10_secondes():
    df = pd.DataFrame([ligne(date="2026-12-08 10:00", debit="2500 kbit/s", taux_coupure="2,5 %")] * 50_000)
    debut = time.perf_counter()
    resultat = uniformiser_formats(df)
    assert time.perf_counter() - debut < 10  # large : la durée dépend de la machine
    assert len(resultat) == 50_000
    assert not resultat["invalide"].any()