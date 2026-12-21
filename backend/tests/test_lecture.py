from pathlib import Path

import pytest

from app.etl.lecture import COLONNES_OBLIGATOIRES, FormatFichierInvalide, lire_csv, normaliser_nom

ENTETE = ";".join(COLONNES_OBLIGATOIRES)
ENTETE_OFFICIEL = "date;cellule;site;region;trafic;taux_coupure;debit;latence;disponibilite"
LIGNE = "2026-12-01 08:00;C001;S001;Tanger;78.3;1.1;40.8;29.4;97.2"
SCENARIOS = Path(__file__).resolve().parents[2] / "data" / "NetAdvisor_scenarios_test"


def ecrire(chemin, contenu):
    chemin.write_text(contenu, encoding="utf-8")
    return chemin


def test_toutes_les_lignes_sont_lues_avec_les_accents(tmp_path):
    fichier = ecrire(
        tmp_path / "mesures.csv",
        ENTETE + "\n"
        "2026-12-01 08:00;C001;S001;Tanger-Tétouan-Al Hoceïma;78.3;1.1;40.8;29.4;97.2\n"
        "2026-12-01 12:00;C002;S001;Tanger-Tétouan-Al Hoceïma;85.8;0.5;32.9;24.9;96.6\n",
    )
    df, rapport = lire_csv(fichier)
    assert rapport["nb_lignes_lues"] == 2
    assert len(df) == 2
    assert df["nom_region"].iloc[0] == "Tanger-Tétouan-Al Hoceïma"
    assert list(df["numero_ligne"]) == [2, 3]


def test_ordre_different_et_colonne_en_plus(tmp_path):
    entete = "code_cellule;date_mesure;commentaire;" + ";".join(
        c for c in COLONNES_OBLIGATOIRES if c not in ("code_cellule", "date_mesure")
    )
    fichier = ecrire(
        tmp_path / "mesures.csv",
        entete + "\n"
        "C001;2026-12-01 08:00;ras;S001;Rabat-Salé-Kénitra;78.3;1.1;40.8;29.4;97.2\n",
    )
    df, rapport = lire_csv(fichier)
    assert rapport["colonnes_ignorees"] == ["commentaire"]
    assert "commentaire" not in df.columns
    assert df["code_cellule"].iloc[0] == "C001"
    assert df["date_mesure"].iloc[0] == "2026-12-01 08:00"


def test_colonne_obligatoire_absente(tmp_path):
    fichier = ecrire(tmp_path / "mesures.csv", "date_mesure;code_cellule\n2026-12-01;C001\n")
    with pytest.raises(FormatFichierInvalide) as erreur:
        lire_csv(fichier)
    # Le message liste les colonnes manquantes avec leur nom dans le fichier (US-07)
    assert "Colonnes manquantes : site, region, trafic, taux_coupure, debit, latence, disponibilite." in str(
        erreur.value
    )


def test_fichier_vide(tmp_path):
    with pytest.raises(FormatFichierInvalide):
        lire_csv(ecrire(tmp_path / "vide.csv", ""))


def refus(chemin) -> str:
    with pytest.raises(FormatFichierInvalide) as erreur:
        lire_csv(chemin)
    return str(erreur.value)


# ---------------------------------------------------------------- US-07 : scénarios de test (M2)
# Résultats attendus : data/NetAdvisor_scenarios_test/GUIDE_SCENARIOS.md


def test_CT_M2_02_colonne_manquante_nommee_dans_le_message():
    message = refus(SCENARIOS / "02_import_colonne_manquante.csv")
    assert message.startswith("Colonne manquante : latence.")
    assert "Format attendu" in message


def test_CT_M2_03_colonnes_dans_un_autre_ordre_et_colonne_en_trop():
    df, rapport = lire_csv(SCENARIOS / "03_import_colonnes_ordre_different.csv")
    assert rapport["nb_lignes_lues"] == 50
    assert rapport["colonnes_ignorees"] == ["commentaire"]
    assert list(df.columns) == ["numero_ligne", *COLONNES_OBLIGATOIRES]


def test_CT_M2_04_separateur_virgule_refuse():
    message = refus(SCENARIOS / "04_import_separateur_virgule.csv")
    assert message.startswith("Séparateur non reconnu : le fichier utilise la virgule (,)")
    assert "point-virgule (;)" in message


def test_CT_M2_05_fichier_vide():
    assert refus(SCENARIOS / "05_import_fichier_vide.csv") == "Le fichier est vide."


def test_CT_M2_06_entete_sans_donnees():
    assert refus(SCENARIOS / "06_import_entete_seulement.csv") == (
        "Le fichier ne contient aucune ligne de données (seulement l'en-tête)."
    )


def test_CT_M2_07_encodage_latin1_tolere():
    df, rapport = lire_csv(SCENARIOS / "07_import_encodage_latin1.csv")
    assert rapport["encodage"] == "Windows-1252"
    assert "Tétouan" in set(df["nom_region"])


def test_CT_M2_08_faux_csv_json():
    message = refus(SCENARIOS / "08_import_faux_csv.csv")
    assert message.startswith("Format non reconnu : le contenu ressemble à du JSON")


# ------------------------------------------------------------------- US-07 : autres cas


def test_fichier_utf8_avec_bom(tmp_path):
    fichier = tmp_path / "bom.csv"
    fichier.write_text(f"{ENTETE_OFFICIEL}\n{LIGNE}\n", encoding="utf-8-sig")
    df, rapport = lire_csv(fichier)
    assert rapport["encodage"] == "UTF-8"
    assert df["date_mesure"].iloc[0] == "2026-12-01 08:00"


def test_entete_avec_majuscules_accents_et_espaces(tmp_path):
    entete = "Date;CELLULE; Site ;Région;Trafic;Taux coupure;Débit;Latence;Disponibilité"
    df, rapport = lire_csv(ecrire(tmp_path / "entete.csv", f"{entete}\n{LIGNE}\n"))
    assert rapport["colonnes_ignorees"] == []
    assert df["nom_region"].iloc[0] == "Tanger"


def test_separateur_tabulation_refuse(tmp_path):
    contenu = ENTETE_OFFICIEL.replace(";", "\t") + "\n"
    assert "la tabulation" in refus(ecrire(tmp_path / "tab.csv", contenu))


def test_texte_sans_separateur_refuse(tmp_path):
    assert refus(ecrire(tmp_path / "texte.csv", "bonjour\n")).startswith("Format non reconnu")


def test_fichier_binaire_refuse(tmp_path):
    fichier = tmp_path / "image.csv"
    fichier.write_bytes(b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR")
    assert refus(fichier).startswith("Format non reconnu : le fichier n'est pas un fichier texte CSV")


def test_fichier_avec_seulement_des_espaces(tmp_path):
    assert refus(ecrire(tmp_path / "blanc.csv", "  \n\n")) == "Le fichier est vide."


@pytest.mark.parametrize(
    ("nom", "attendu"),
    [("Région", "region"), ("  DISPONIBILITÉ ", "disponibilite"), ("Taux coupure", "taux_coupure"),
     ("taux-coupure", "taux_coupure"), ("date_mesure", "date_mesure")],
)
def test_normaliser_nom(nom, attendu):
    assert normaliser_nom(nom) == attendu
