"""Tests de l'export des données traitées (US-09), sans base : la lecture des mesures est simulée."""
import csv
import io
from contextlib import contextmanager
from datetime import date, datetime
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient

from app.base_de_donnees import get_moteur
from app.etl.lecture import lire_csv
from app.exports import depot, routes
from app.exports.depot import Filtres
from app.exports.fichier import formater_date, formater_nombre, mesures_en_csv, nom_du_fichier
from app.main import app
from app.securite.dependances import utilisateur_courant

MESURES = [
    {
        "date_mesure": datetime(2026, 11, 1), "code_cellule": "CELL_001", "code_site": "Site_Tanger_01",
        "nom_region": "Tanger-Tétouan", "trafic_go": Decimal("229.5"), "taux_coupure_pct": Decimal("1.05"),
        "debit_mbps": Decimal("34.50"), "latence_ms": Decimal("57"), "disponibilite_pct": Decimal("99.85"),
    },
    {
        "date_mesure": datetime(2026, 11, 1, 14, 30), "code_cellule": "CELL_002", "code_site": "Site_Tanger_01",
        "nom_region": "Tanger-Tétouan", "trafic_go": 310.0, "taux_coupure_pct": None,
        "debit_mbps": 28.1, "latence_ms": 61, "disponibilite_pct": 100,
    },
]


# ------------------------------------------------------------------ fichier (RG-EXP-01, 06)


def lignes_du_csv(contenu: bytes) -> list[list[str]]:
    return list(csv.reader(io.StringIO(contenu.decode("utf-8-sig")), delimiter=";"))


def test_csv_avec_bom_point_virgule_et_entete():
    contenu = mesures_en_csv(MESURES)
    assert contenu.startswith(b"\xef\xbb\xbf")  # BOM : Excel lit les accents
    lignes = lignes_du_csv(contenu)
    assert lignes[0] == ["date", "cellule", "site", "region", "trafic", "taux_coupure", "debit", "latence", "disponibilite"]
    assert lignes[1] == ["2026-11-01", "CELL_001", "Site_Tanger_01", "Tanger-Tétouan", "229,5", "1,05", "34,5", "57", "99,85"]
    # Valeur manquante : case vide ; heure gardée quand elle n'est pas minuit
    assert lignes[2] == ["2026-11-01 14:30", "CELL_002", "Site_Tanger_01", "Tanger-Tétouan", "310", "", "28,1", "61", "100"]
    assert contenu.count(b"\r\n") == 3


@pytest.mark.parametrize(
    ("valeur", "attendu"),
    [(Decimal("34.50"), "34,5"), (0.00001, "0,00001"), (100, "100"), (Decimal("1E+2"), "100"), (None, ""), (0, "0")],
)
def test_formater_nombre(valeur, attendu):
    assert formater_nombre(valeur) == attendu


def test_formater_date():
    assert formater_date(datetime(2026, 11, 1)) == "2026-11-01"
    assert formater_date(datetime(2026, 11, 1, 8, 0)) == "2026-11-01 08:00"
    assert formater_date(datetime(2026, 11, 1, 8, 0, 15)) == "2026-11-01 08:00:15"


def test_nom_du_fichier():
    assert nom_du_fichier(datetime(2026, 12, 20, 9, 5)) == "netadvisor_donnees_20261220-0905.csv"


def test_un_fichier_exporte_peut_etre_reimporte(tmp_path):
    fichier = tmp_path / "export.csv"
    fichier.write_bytes(mesures_en_csv(MESURES))
    df, rapport = lire_csv(fichier)
    assert rapport["nb_lignes_lues"] == 2
    assert list(df["code_cellule"]) == ["CELL_001", "CELL_002"]


# ---------------------------------------------------------------------- filtres (RG-EXP-02)


def test_sans_filtre_aucune_condition():
    assert Filtres().clause() == ("", {})


def test_filtres_combines():
    where, parametres = Filtres(date(2026, 11, 1), date(2026, 11, 7), "Tanger", "S1", "C1").clause()
    assert where == (
        " WHERE m.date_mesure >= :date_debut AND m.date_mesure < :lendemain_fin"
        " AND r.nom = :region AND s.code_site = :site AND c.code_cellule = :cellule"
    )
    # La date de fin est incluse : toute la journée du 7, jusqu'au 8 à 0 h exclu
    assert parametres == {
        "date_debut": date(2026, 11, 1), "lendemain_fin": date(2026, 11, 8),
        "region": "Tanger", "site": "S1", "cellule": "C1",
    }


# ------------------------------------------------------------------------------ routes


class FauxMoteur:
    @contextmanager
    def connect(self):
        yield None


@pytest.fixture
def client(monkeypatch):
    appels = []

    def lister_mesures(connexion, filtres, limite):
        appels.append((filtres, limite))
        return lister_mesures.resultat

    lister_mesures.resultat = MESURES
    monkeypatch.setattr(depot, "lister_mesures", lister_mesures)
    monkeypatch.setattr(depot, "lister_filtres", lambda connexion: {
        "regions": ["Tanger-Tétouan"],
        "sites": [{"code": "Site_Tanger_01", "region": "Tanger-Tétouan"}],
        "cellules": [{"code": "CELL_001", "site": "Site_Tanger_01"}],
    })
    app.dependency_overrides[get_moteur] = FauxMoteur
    app.dependency_overrides[utilisateur_courant] = lambda: {"id_utilisateur": 2, "role": "ANALYSTE"}
    client = TestClient(app)
    client.appels = appels
    client.lister_mesures = lister_mesures
    yield client
    app.dependency_overrides.clear()


def test_export_telecharge_un_fichier_nomme(client):
    reponse = client.get("/exports/donnees.csv")
    assert reponse.status_code == 200
    assert reponse.headers["content-type"] == "text/csv; charset=utf-8"
    assert reponse.headers["content-disposition"].startswith('attachment; filename="netadvisor_donnees_')
    assert lignes_du_csv(reponse.content)[1][1] == "CELL_001"


def test_export_transmet_les_filtres(client):
    client.get(
        "/exports/donnees.csv",
        params={"date_debut": "2026-11-01", "date_fin": "2026-11-07", "region": " Tanger ", "site": "", "cellule": "C1"},
    )
    filtres, limite = client.appels[-1]
    assert filtres == Filtres(date(2026, 11, 1), date(2026, 11, 7), "Tanger", None, "C1")
    assert limite == routes.LIGNES_MAX + 1


def test_resultat_vide_aucun_fichier(client):
    client.lister_mesures.resultat = []
    reponse = client.get("/exports/donnees.csv", params={"cellule": "INCONNUE"})
    assert reponse.status_code == 404
    assert reponse.json()["detail"] == "Aucune donnée ne correspond aux filtres : il n'y a rien à exporter."


def test_plus_de_100000_lignes_refuse(client, monkeypatch):
    monkeypatch.setattr(routes, "LIGNES_MAX", 1)
    reponse = client.get("/exports/donnees.csv")
    assert reponse.status_code == 422
    assert "dépasse 100 000 lignes" in reponse.json()["detail"]


def test_periode_inversee_refusee(client):
    reponse = client.get("/exports/donnees.csv", params={"date_debut": "2026-11-07", "date_fin": "2026-11-01"})
    assert reponse.status_code == 422
    assert client.appels == []


def test_valeurs_des_filtres(client):
    reponse = client.get("/exports/filtres")
    assert reponse.status_code == 200
    assert reponse.json()["sites"] == [{"code": "Site_Tanger_01", "region": "Tanger-Tétouan"}]
