"""Tests de l'enchaînement de l'ETL, sans base : les appels à Oracle sont remplacés par des faux."""
from contextlib import contextmanager
from pathlib import Path

import pytest

from app.etl import pipeline
from app.etl.chargement import message_echec, statut_final

ECHANTILLON = Path(__file__).resolve().parents[2] / "data" / "echantillon_kpi.csv"


class FauxMoteur:
    """Note chaque transaction : ce qu'elle a fait, et si elle a été validée ou annulée."""

    def __init__(self):
        self.transactions = []

    @contextmanager
    def begin(self):
        actions = []
        try:
            yield actions
        except Exception:
            self.transactions.append(("ROLLBACK", actions))
            raise
        self.transactions.append(("COMMIT", actions))

    @contextmanager
    def connect(self):
        yield None

    def actions_validees(self):
        return [action for fin, actions in self.transactions if fin == "COMMIT" for action in actions]


@pytest.fixture
def moteur(monkeypatch):
    def enregistrer_rejets(connexion, id_import, rejets):
        connexion.append(("rejets", len(rejets)))

    def charger_staging(connexion, id_import, df):
        connexion.append(("staging", len(df)))
        return len(df)

    def fusionner_staging(connexion, id_import):
        connexion.append(("fusion", id_import))

    def mettre_a_jour_import(connexion, id_import, statut, **colonnes):
        connexion.append(("import", statut, colonnes))

    monkeypatch.setattr(pipeline, "sites_des_cellules", lambda connexion: {})
    monkeypatch.setattr(pipeline, "enregistrer_rejets", enregistrer_rejets)
    monkeypatch.setattr(pipeline, "charger_staging", charger_staging)
    monkeypatch.setattr(pipeline, "fusionner_staging", fusionner_staging)
    monkeypatch.setattr(pipeline, "mettre_a_jour_import", mettre_a_jour_import)
    return FauxMoteur()


def test_import_avec_rejets_est_partiel(moteur):
    rapport = pipeline.executer_etl(moteur, 5, ECHANTILLON)
    assert rapport["statut"] == "PARTIEL"
    assert rapport["nb_lignes_chargees"] == 30
    assert [fin for fin, _ in moteur.transactions] == ["COMMIT", "COMMIT"]
    rejets, chargement = moteur.transactions
    assert rejets[1] == [("rejets", 3)]
    assert chargement[1][:2] == [("staging", 30), ("fusion", 5)]
    _, statut, colonnes = chargement[1][2]
    assert statut == "PARTIEL"
    assert colonnes == {
        "nb_lignes_chargees": 30,
        "nb_lignes_lues": 35,
        "colonnes_ignorees": None,
        "nb_doublons": 2,
        "nb_valeurs_manquantes": 2,
        "nb_lignes_corrigees": 0,
        "nb_lignes_rejetees": 3,
    }


def test_erreur_pendant_la_fusion_annule_le_chargement_et_garde_les_rejets(moteur, monkeypatch):
    def fusion_en_erreur(connexion, id_import):
        raise RuntimeError("ORA-01438: valeur incohérente avec la précision indiquée")

    monkeypatch.setattr(pipeline, "fusionner_staging", fusion_en_erreur)
    rapport = pipeline.executer_etl(moteur, 5, ECHANTILLON)

    assert rapport["statut"] == "ECHEC"
    assert "ORA-01438" in rapport["message_erreur"]
    assert [fin for fin, _ in moteur.transactions] == ["COMMIT", "ROLLBACK", "COMMIT"]
    # Ce qui reste dans la base : les rejets, puis le statut ECHEC ; jamais le staging.
    validees = moteur.actions_validees()
    assert validees[0] == ("rejets", 3)
    assert validees[1][:2] == ("import", "ECHEC")
    assert validees[1][2]["nb_lignes_chargees"] == 0
    assert not any(action[0] in ("staging", "fusion") for action in validees)


def test_format_invalide_est_refuse_sans_chargement(moteur, tmp_path):
    fichier = tmp_path / "mauvais.csv"
    fichier.write_text("date_mesure;code_cellule\n2026-12-01;C001\n", encoding="utf-8")
    rapport = pipeline.executer_etl(moteur, 5, fichier)
    assert rapport["statut"] == "REFUSE"
    assert "Colonnes manquantes" in rapport["message_erreur"]
    assert moteur.actions_validees() == [("import", "REFUSE", {"message_erreur": rapport["message_erreur"]})]


def test_colonnes_ignorees_sont_enregistrees(moteur, tmp_path):
    entete, *lignes = ECHANTILLON.read_text(encoding="utf-8").splitlines()
    fichier = tmp_path / "avec_commentaire.csv"
    fichier.write_text("\n".join([entete + ";commentaire"] + [ligne + ";ras" for ligne in lignes]), encoding="utf-8")
    rapport = pipeline.executer_etl(moteur, 5, fichier)
    assert rapport["colonnes_ignorees"] == "commentaire"


def test_CT_M3_06_plus_de_50_pct_de_rejets_rien_n_est_charge(moteur):
    fichier = ECHANTILLON.parent / "NetAdvisor_scenarios_test" / "17_etl_plus_de_50_pct_rejets.csv"
    rapport = pipeline.executer_etl(moteur, 5, fichier)
    assert rapport["statut"] == "ECHEC"
    assert "12 lignes rejetées sur 20" in rapport["message_erreur"]
    rejets, mise_a_jour = moteur.actions_validees()
    assert rejets == ("rejets", 12)
    assert mise_a_jour[:2] == ("import", "ECHEC")
    assert mise_a_jour[2]["nb_lignes_chargees"] == 0


def test_statut_final():
    assert statut_final(0) == "REUSSI"
    assert statut_final(2) == "PARTIEL"


def test_message_echec_clair_et_limite_a_500_caracteres():
    message = message_echec(
        RuntimeError("ORA-01438: value 1000 greater than specified precision (5, 2) for column\n"
                     'ORA-06512: at "NETADVISOR_OWNER.FUSIONNER_STAGING", line 46\n'
                     "Help: https://docs.oracle.com/error-help/db/ora-01438/")
    )
    assert message.startswith("Échec du chargement")
    assert message.endswith("Détail : ORA-01438: value 1000 greater than specified precision (5, 2) for column")
    assert len(message_echec(RuntimeError("x" * 1000))) == 500
