import pandas as pd

from app.etl.staging import preparer_lignes


def test_preparer_lignes_convertit_les_types():
    df = pd.DataFrame(
        {
            "numero_ligne": [2, 3],
            "date_mesure": ["2026-12-01 08:00", "2026-12-01 12:00"],
            "code_cellule": ["C001", "C002"],
            "code_site": ["S001", "S001"],
            "nom_region": ["Tanger-Tétouan-Al Hoceïma", "Tanger-Tétouan-Al Hoceïma"],
            "trafic_go": ["78.3", "85.8"],
            "taux_coupure_pct": ["1.1", None],
            "debit_mbps": ["40.8", "32.9"],
            "latence_ms": ["29.4", "24.9"],
            "disponibilite_pct": ["97.2", "96.6"],
        }
    )
    lignes = preparer_lignes(df, id_import=7)
    assert len(lignes) == 2
    assert lignes[0]["id_import"] == 7
    assert lignes[0]["date_mesure"].year == 2026
    assert lignes[0]["trafic_go"] == 78.3
    assert lignes[1]["taux_coupure_pct"] is None
    assert lignes[0]["nom_region"] == "Tanger-Tétouan-Al Hoceïma"
