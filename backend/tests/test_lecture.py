import pytest

from app.etl.lecture import COLONNES_OBLIGATOIRES, FormatFichierInvalide, lire_csv

ENTETE = ";".join(COLONNES_OBLIGATOIRES)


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
    assert "debit_mbps" in str(erreur.value)


def test_fichier_vide(tmp_path):
    with pytest.raises(FormatFichierInvalide):
        lire_csv(ecrire(tmp_path / "vide.csv", ""))
