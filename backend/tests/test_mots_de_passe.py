"""Tests de la règle de mot de passe et du hachage bcrypt."""
import pytest

from app.securite.mots_de_passe import hacher, regles_non_respectees, verifier


def test_mot_de_passe_valide():
    assert regles_non_respectees("Reseau2026") == []


@pytest.mark.parametrize(
    "mot_de_passe, regle",
    [
        ("Ab1", "au moins 8 caractères"),
        ("reseau2026", "une majuscule"),
        ("RESEAU2026", "une minuscule"),
        ("ReseauTelecom", "un chiffre"),
        ("Aa1" + "x" * 70, "au plus 72 caractères"),
    ],
)
def test_regle_manquante(mot_de_passe, regle):
    assert regle in regles_non_respectees(mot_de_passe)


def test_empreinte_bcrypt_sans_mot_de_passe_en_clair():
    empreinte = hacher("Reseau2026")
    assert empreinte.startswith("$2b$12$")
    assert "Reseau2026" not in empreinte
    assert len(empreinte) <= 100  # taille de la colonne MOT_DE_PASSE_HASH
    assert verifier("Reseau2026", empreinte)
    assert not verifier("Reseau2027", empreinte)


def test_deux_empreintes_differentes_pour_le_meme_mot_de_passe():
    assert hacher("Reseau2026") != hacher("Reseau2026")


def test_empreinte_du_compte_admin_de_depart():
    # Même méthode que le compte inséré par 04_donnees_depart.sql
    empreinte = "$2b$12$sVkkce78TvLIxygPMBplR.FT/1ZYFXyIs5GuBv2HYWqLWa.F2K/PW"
    assert verifier("ChangeMe!2026", empreinte)
