"""ETL, étape EXTRACT : lecture du fichier CSV importé."""
from pathlib import Path

import pandas as pd

# Colonnes attendues, reconnues par leur nom (l'ordre dans le fichier n'a pas d'importance)
COLONNES_OBLIGATOIRES = [
    "date_mesure",
    "code_cellule",
    "code_site",
    "nom_region",
    "trafic_go",
    "taux_coupure_pct",
    "debit_mbps",
    "latence_ms",
    "disponibilite_pct",
]

# Noms de l'en-tête officiel (RG-IMP-02) -> noms utilisés par l'ETL et la base.
# Les deux écritures sont acceptées dans un fichier.
NOMS_FICHIER = {
    "date": "date_mesure",
    "cellule": "code_cellule",
    "site": "code_site",
    "region": "nom_region",
    "trafic": "trafic_go",
    "taux_coupure": "taux_coupure_pct",
    "debit": "debit_mbps",
    "latence": "latence_ms",
    "disponibilite": "disponibilite_pct",
}


class FormatFichierInvalide(Exception):
    """Le fichier ne peut pas être lu comme un CSV de mesures (import refusé)."""


def lire_csv(chemin: str | Path) -> tuple[pd.DataFrame, dict]:
    """Lit un CSV (séparateur point-virgule, UTF-8) et renvoie (DataFrame, rapport).

    - Toutes les colonnes sont lues en texte : le nettoyage et la conversion viennent après.
    - Les colonnes sont reconnues par leur nom ; une colonne en plus est ignorée et signalée.
    - La colonne numero_ligne donne la ligne d'origine dans le fichier (l'en-tête est la ligne 1).
    - Le rapport contient nb_lignes_lues et colonnes_ignorees.
    """
    try:
        # Seule une case vide est manquante : « N/A » doit rester un texte, rejeté ensuite (RG-ETL-08)
        df = pd.read_csv(
            chemin, sep=";", encoding="utf-8-sig", dtype=str, keep_default_na=False, na_values=[""]
        )
    except UnicodeDecodeError as erreur:
        raise FormatFichierInvalide("Le fichier n'est pas encodé en UTF-8.") from erreur
    except pd.errors.EmptyDataError as erreur:
        raise FormatFichierInvalide("Le fichier est vide.") from erreur

    df.columns = [str(nom).strip().lower() for nom in df.columns]

    df = df.rename(columns={
        officiel: interne for officiel, interne in NOMS_FICHIER.items() if interne not in df.columns
    })

    absentes = [nom for nom in COLONNES_OBLIGATOIRES if nom not in df.columns]
    if absentes:
        raise FormatFichierInvalide("Colonnes manquantes : " + ", ".join(absentes))

    colonnes_ignorees = [nom for nom in df.columns if nom not in COLONNES_OBLIGATOIRES]
    df = df[COLONNES_OBLIGATOIRES].copy()
    df.insert(0, "numero_ligne", range(2, len(df) + 2))

    return df, {"nb_lignes_lues": len(df), "colonnes_ignorees": colonnes_ignorees}
