import time
from pathlib import Path

import pandas as pd

from app.etl.lecture import COLONNES_OBLIGATOIRES, lire_csv
from app.etl.nettoyage import nettoyer

ECHANTILLON = Path(__file__).resolve().parents[2] / "data" / "echantillon_kpi.csv"


def ligne(**valeurs):
    base = {
        "date_mesure": "2026-12-01 08:00",
        "code_cellule": "C001",
        "code_site": "S001",
        "nom_region": "Tanger-Tétouan-Al Hoceïma",
        "trafic_go": "78.3",
        "taux_coupure_pct": "1.1",
        "debit_mbps": "40.8",
        "latence_ms": "29.4",
        "disponibilite_pct": "97.2",
    }
    base.update(valeurs)
    return base


def tableau(*lignes):
    """Construit un DataFrame comme celui de lire_csv (texte, numero_ligne à partir de 2)."""
    df = pd.DataFrame(list(lignes), columns=COLONNES_OBLIGATOIRES, dtype="str")
    df.insert(0, "numero_ligne", range(2, len(df) + 2))
    return df


def test_fichier_echantillon():
    df, _ = lire_csv(ECHANTILLON)
    propres, rejets, rapport = nettoyer(df)
    assert rapport == {
        "nb_doublons": 2,
        "nb_valeurs_manquantes": 2,
        "nb_lignes_corrigees": 0,
        "nb_lignes_rejetees": 3,
    }
    assert len(propres) == 35 - 2 - 3
    assert [r["numero_ligne"] for r in rejets] == [34, 35, 36]
    assert not propres.duplicated(subset=["code_cellule", "date_mesure"]).any()


def test_doublon_meme_cellule_meme_date_garde_la_premiere_ligne():
    propres, rejets, rapport = nettoyer(tableau(ligne(trafic_go="10"), ligne(trafic_go="20")))
    assert len(propres) == 1
    assert propres["numero_ligne"].iloc[0] == 2
    assert propres["trafic_go"].iloc[0] == "10"
    assert rapport["nb_doublons"] == 1
    assert rejets == []


def test_meme_date_autre_cellule_ou_meme_cellule_autre_date_ne_sont_pas_des_doublons():
    propres, _, rapport = nettoyer(
        tableau(ligne(), ligne(code_cellule="C002"), ligne(date_mesure="2026-12-01 12:00"))
    )
    assert len(propres) == 3
    assert rapport["nb_doublons"] == 0


def test_espaces_autour_de_la_cle_ne_cachent_pas_un_doublon():
    propres, _, rapport = nettoyer(tableau(ligne(), ligne(code_cellule=" C001 ")))
    assert len(propres) == 1
    assert rapport["nb_doublons"] == 1


def test_cellule_date_site_ou_region_absent_entraine_le_rejet():
    propres, rejets, rapport = nettoyer(
        tableau(
            ligne(code_cellule=None),
            ligne(date_mesure=""),
            ligne(code_site="   "),
            ligne(nom_region=None),
        )
    )
    assert propres.empty
    assert rapport["nb_lignes_rejetees"] == 4
    assert [r["motif"] for r in rejets] == [
        "Champ obligatoire absent : cellule",
        "Champ obligatoire absent : date",
        "Champ obligatoire absent : site",
        "Champ obligatoire absent : région",
    ]


def test_plusieurs_champs_absents_dans_le_meme_motif():
    _, rejets, _ = nettoyer(tableau(ligne(date_mesure=None, code_site=None)))
    assert rejets[0]["motif"] == "Champs obligatoires absents : date, site"


def test_contenu_brut_reprend_la_ligne_du_fichier():
    _, rejets, _ = nettoyer(tableau(ligne(), ligne(code_cellule=None)))
    assert rejets == [
        {
            "numero_ligne": 3,
            "contenu_brut": "2026-12-01 08:00;;S001;Tanger-Tétouan-Al Hoceïma;78.3;1.1;40.8;29.4;97.2",
            "motif": "Champ obligatoire absent : cellule",
        }
    ]


def test_lignes_rejetees_ne_comptent_pas_comme_doublons():
    _, _, rapport = nettoyer(tableau(ligne(code_site=None), ligne(code_site=None)))
    assert rapport["nb_lignes_rejetees"] == 2
    assert rapport["nb_doublons"] == 0


def test_indicateur_vide_garde_vide_et_compte():
    propres, rejets, rapport = nettoyer(
        tableau(ligne(taux_coupure_pct=None), ligne(code_cellule="C002", debit_mbps="", latence_ms=None))
    )
    assert len(propres) == 2
    assert rejets == []
    assert rapport["nb_valeurs_manquantes"] == 3
    assert pd.isna(propres["taux_coupure_pct"].iloc[0])


def test_valeur_manquante_d_un_doublon_supprime_n_est_pas_comptee():
    _, _, rapport = nettoyer(tableau(ligne(), ligne(debit_mbps=None)))
    assert rapport["nb_doublons"] == 1
    assert rapport["nb_valeurs_manquantes"] == 0


def test_entree_non_modifiee():
    df = tableau(ligne(code_cellule=" C001 "), ligne(code_site=None))
    copie = df.copy(deep=True)
    nettoyer(df)
    pd.testing.assert_frame_equal(df, copie)


def test_fichier_sans_ligne():
    propres, rejets, rapport = nettoyer(tableau())
    assert propres.empty
    assert rejets == []
    assert rapport == {
        "nb_doublons": 0,
        "nb_valeurs_manquantes": 0,
        "nb_lignes_corrigees": 0,
        "nb_lignes_rejetees": 0,
    }


def test_50000_lignes_en_moins_d_une_seconde():
    lignes = [ligne(code_cellule=f"C{i:05d}") for i in range(50_000)]
    lignes[10] = ligne(code_site=None)
    df = tableau(*lignes)
    debut = time.perf_counter()
    propres, rejets, _ = nettoyer(df)
    assert time.perf_counter() - debut < 1
    assert len(propres) == 49_999
    assert len(rejets) == 1
